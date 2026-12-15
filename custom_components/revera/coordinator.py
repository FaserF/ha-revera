"""WebSocket + polling coordinator with exponential backoff and companion webhook support."""

from __future__ import annotations

import asyncio
import logging
from datetime import timedelta
from typing import Any

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

try:
    from homeassistant.helpers.update_coordinator import UpdateFailedUnreachable
except ImportError:
    UpdateFailedUnreachable = UpdateFailed  # type: ignore[misc, assignment]

from .api import ReveraApiClient, ReveraAuthError, ReveraCannotConnect
from .const import CONF_MODE, CONF_POLLING_INTERVAL, DEFAULT_SCAN_INTERVAL, DOMAIN, MODE_COMPANION

_LOGGER = logging.getLogger(__name__)


class ReveraCoordinator(DataUpdateCoordinator[dict[str, Any]]):  # type: ignore[misc]
    """Coordinates Media Hub state via WebSocket push, polling fallback, or official Revera webhook."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: ReveraApiClient | None,
        entry: ConfigEntry,
    ) -> None:
        self.client = client
        self.entry = entry
        self.mode = str(entry.data.get(CONF_MODE) or "addon")
        self._unreachable_count = 0
        self._normal_interval = timedelta(
            seconds=int(entry.options.get(CONF_POLLING_INTERVAL, DEFAULT_SCAN_INTERVAL))
        )
        self._ws_task: asyncio.Task[None] | None = None
        self._pending_companion_commands: list[dict[str, Any]] = []
        self._companion_state: dict[str, Any] = {
            "status": {"service": "revera-companion", "capabilities": {"spotify_cdp": "companion"}},
            "playback": {"state": "idle", "track": None, "volume": 1.0, "is_muted": False},
            "extensions": {"extensions": []},
            "cast_devices": [],
        }

        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=self._normal_interval,
        )

    def start_ws_listener(self) -> None:
        """Start background WebSocket listener when connected to Media Hub add-on."""
        if self.mode == MODE_COMPANION or self.client is None:
            return
        if self._ws_task is None or self._ws_task.done():
            self._ws_task = self.hass.async_create_background_task(
                self._ws_loop(), name=f"{DOMAIN}_ws_{self.entry.entry_id}"
            )

    async def stop_ws_listener(self) -> None:
        if self._ws_task and not self._ws_task.done():
            self._ws_task.cancel()

    async def _ws_loop(self) -> None:
        assert self.client is not None
        ws_url = self.client.base_url.replace("http://", "ws://", 1) + "/ws"
        backoff = 2
        while True:
            try:
                async with self.client._session.ws_connect(ws_url, heartbeat=25) as ws:  # noqa: SLF001
                    backoff = 2
                    async for msg in ws:
                        if msg.type == aiohttp.WSMsgType.TEXT:
                            payload = msg.json()
                            ev_type = payload.get("type")
                            ev_data = payload.get("data") or {}
                            if self.data is not None:
                                next_data = dict(self.data)
                                if ev_type == "playback_state":
                                    next_data["playback"] = ev_data
                                    self.async_set_updated_data(next_data)
                                elif ev_type in ("extensions_updated", "pass_received"):
                                    next_data["status"] = ev_data
                                    self.async_set_updated_data(next_data)
            except asyncio.CancelledError:
                return
            except Exception as exc:  # noqa: BLE001
                _LOGGER.debug("Revera WS reconnecting in %ss: %s", backoff, exc)
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, 60)

    def handle_companion_webhook(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Process state updates pushed by ha-revera-companion inside official Revera app."""
        if isinstance(payload.get("playback"), dict):
            self._companion_state["playback"] = payload["playback"]
        if isinstance(payload.get("track"), dict):
            self._companion_state["playback"]["track"] = payload["track"]
        if "state" in payload:
            self._companion_state["playback"]["state"] = payload["state"]
        self.async_set_updated_data(dict(self._companion_state))
        cmds = list(self._pending_companion_commands)
        self._pending_companion_commands.clear()
        return {"ok": True, "commands": cmds}

    def queue_companion_command(self, action: str, **kwargs: Any) -> None:
        self._pending_companion_commands.append({"action": action, **kwargs})

    async def _async_update_data(self) -> dict[str, Any]:
        if self.mode == MODE_COMPANION or self.client is None:
            return dict(self._companion_state)
        try:
            status, playback, extensions = await asyncio.gather(
                self.client.get_status(),
                self.client.get_playback_state(),
                self.client.list_extensions(),
            )
            cast_devices: list[dict[str, Any]] = []
            try:
                cast_devices = await self.client.get_cast_devices()
            except ReveraCannotConnect:
                pass
            if self._unreachable_count > 0:
                self._unreachable_count = 0
                self.update_interval = self._normal_interval
            return {
                "status": status,
                "playback": playback,
                "extensions": extensions,
                "cast_devices": cast_devices,
            }
        except ReveraAuthError as exc:
            raise ConfigEntryAuthFailed(str(exc)) from exc
        except ReveraCannotConnect as exc:
            self._unreachable_count += 1
            backoff = min(5 * (2 ** min(self._unreachable_count - 1, 6)), 300)
            self.update_interval = timedelta(seconds=backoff)
            raise UpdateFailedUnreachable(f"Media Hub unreachable: {exc}") from exc
