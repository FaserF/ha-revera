"""ConfigFlow and OptionsFlow for Revera Media Hub (Supervisor, Zeroconf, QR & Companion Webhook)."""

from __future__ import annotations

import asyncio
import os
import secrets
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.config_entries import ConfigFlowResult
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo

from .api import ReveraApiClient, ReveraAuthError, ReveraCannotConnect
from .config_flow_base import BaseConfigFlow, BaseOptionsFlow
from .const import (
    CONF_API_KEY,
    CONF_AUDIO_FORMAT,
    CONF_HOST,
    CONF_MODE,
    CONF_POLLING_INTERVAL,
    CONF_PORT,
    CONF_WEBHOOK_ID,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MODE_ADDON,
    MODE_COMPANION,
)


async def _probe_hosts(candidates: list[str], port: int) -> str | None:
    for host in candidates:
        try:
            _, writer = await asyncio.wait_for(asyncio.open_connection(host, port), timeout=0.3)
            writer.close()
            await writer.wait_closed()
            return host
        except Exception:  # noqa: BLE001
            continue
    return None


def _read_local_token() -> str:
    data_dir = "/data" if os.name != "nt" else os.path.abspath("data")
    tok_file = os.path.join(data_dir, ".api_token")
    if os.path.isfile(tok_file):
        try:
            with open(tok_file, encoding="utf-8") as handle:
                return handle.read().strip()
        except OSError:
            return ""
    return ""


class ReveraConfigFlow(BaseConfigFlow, domain=DOMAIN):  # type: ignore[call-arg, misc]
    """Handle config flow for Revera Media Hub and Official Revera App Companion."""

    VERSION = 1

    def __init__(self) -> None:
        self._discovered: dict[str, Any] = {}

    async def async_step_hassio(self, discovery_info: Any) -> ConfigFlowResult:
        """Handle Supervisor auto-discovery from media-hub add-on."""
        cfg = getattr(discovery_info, "config", None)
        if cfg is None and isinstance(discovery_info, dict):
            cfg = discovery_info.get("config", discovery_info)
        cfg = cfg if isinstance(cfg, dict) else {}
        host = str(cfg.get("host") or "local-media-hub")
        port = int(cfg.get("port") or DEFAULT_PORT)
        await self.async_set_unique_id(f"media_hub_{host}_{port}")
        self._abort_if_unique_id_configured()
        self._discovered = {CONF_HOST: host, CONF_PORT: port, CONF_API_KEY: _read_local_token()}
        return await self.async_step_addon()

    async def async_step_zeroconf(self, discovery_info: ZeroconfServiceInfo) -> ConfigFlowResult:
        """Handle Zeroconf _revera-hub._tcp.local. discovery."""
        host = str(discovery_info.host)
        port = int(discovery_info.port or DEFAULT_PORT)
        await self.async_set_unique_id(f"media_hub_{host}_{port}")
        self._abort_if_unique_id_configured()
        self._discovered = {CONF_HOST: host, CONF_PORT: port, CONF_API_KEY: ""}
        return await self.async_step_addon()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Let user choose between Media Hub Add-on or Official Revera App Companion mode."""
        if user_input is not None:
            if user_input[CONF_MODE] == MODE_COMPANION:
                return await self.async_step_companion()
            return await self.async_step_addon()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_MODE, default=MODE_ADDON): vol.In(
                        {
                            MODE_ADDON: "Revera Media Hub Add-on (Local / Supervisor)",
                            MODE_COMPANION: "Official Revera Android/TV App (Companion Webhook)",
                        }
                    )
                }
            ),
        )

    async def async_step_addon(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is None:
            suggested_host = (
                self._discovered.get(CONF_HOST)
                or await _probe_hosts(
                    ["local-media-hub", "media-hub", "localhost", "127.0.0.1"], DEFAULT_PORT
                )
                or "local-media-hub"
            )
            suggested_port = int(self._discovered.get(CONF_PORT) or DEFAULT_PORT)
            suggested_key = str(self._discovered.get(CONF_API_KEY) or _read_local_token())
            return self.async_show_form(
                step_id="addon",
                data_schema=vol.Schema(
                    {
                        vol.Required(CONF_HOST, default=suggested_host): str,
                        vol.Required(CONF_PORT, default=suggested_port): int,
                        vol.Optional(CONF_API_KEY, default=suggested_key): str,
                    }
                ),
            )

        host = str(user_input[CONF_HOST]).strip()
        port = int(user_input[CONF_PORT])
        api_key = str(user_input.get(CONF_API_KEY) or "").strip()
        client = ReveraApiClient(host, port, async_get_clientsession(self.hass), api_key=api_key)
        try:
            await client.get_status()
        except ReveraAuthError:
            errors["base"] = "invalid_auth"
        except ReveraCannotConnect:
            errors["base"] = "cannot_connect"

        if errors:
            return self.async_show_form(
                step_id="addon",
                data_schema=vol.Schema(
                    {
                        vol.Required(CONF_HOST, default=host): str,
                        vol.Required(CONF_PORT, default=port): int,
                        vol.Optional(CONF_API_KEY, default=api_key): str,
                    }
                ),
                errors=errors,
            )

        await self.async_set_unique_id(f"media_hub_{host}_{port}")
        self._abort_if_unique_id_configured()
        return await self.async_finish_with_privacy(
            title=f"Revera Media Hub ({host})",
            data={CONF_MODE: MODE_ADDON, CONF_HOST: host, CONF_PORT: port, CONF_API_KEY: api_key},
        )

    async def async_step_companion(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Configure webhook endpoint for the ha-revera-companion extension in official Revera."""
        if user_input is None:
            webhook_id = secrets.token_urlsafe(24)
            return self.async_show_form(
                step_id="companion",
                data_schema=vol.Schema({vol.Required(CONF_WEBHOOK_ID, default=webhook_id): str}),
                description_placeholders={"webhook_id": webhook_id},
            )

        wid = str(user_input[CONF_WEBHOOK_ID]).strip()
        await self.async_set_unique_id(f"revera_companion_{wid}")
        self._abort_if_unique_id_configured()
        return await self.async_finish_with_privacy(
            title="Revera App Companion",
            data={CONF_MODE: MODE_COMPANION, CONF_WEBHOOK_ID: wid},
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> config_entries.OptionsFlow:
        return ReveraOptionsFlow(config_entry)


class ReveraOptionsFlow(BaseOptionsFlow):
    """Options flow for Revera Media Hub."""

    def __init__(self, entry: config_entries.ConfigEntry) -> None:
        self._entry = entry

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Optional(
                        CONF_POLLING_INTERVAL,
                        default=self._entry.options.get(
                            CONF_POLLING_INTERVAL, DEFAULT_SCAN_INTERVAL
                        ),
                    ): int,
                    vol.Optional(
                        CONF_AUDIO_FORMAT,
                        default=self._entry.options.get(CONF_AUDIO_FORMAT, "flac"),
                    ): vol.In(["flac", "mp3", "pcm"]),
                }
            ),
        )
