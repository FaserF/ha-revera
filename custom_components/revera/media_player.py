"""MediaPlayer entity for Revera Media Hub and Official Revera Companion."""

from __future__ import annotations

from typing import Any

from homeassistant.components.media_player import (
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
    MediaType,
    RepeatMode,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_AUDIO_FORMAT, DOMAIN, MODE_COMPANION
from .coordinator import ReveraCoordinator

SUPPORT_REVERA = (
    MediaPlayerEntityFeature.PLAY
    | MediaPlayerEntityFeature.PAUSE
    | MediaPlayerEntityFeature.STOP
    | MediaPlayerEntityFeature.NEXT_TRACK
    | MediaPlayerEntityFeature.PREVIOUS_TRACK
    | MediaPlayerEntityFeature.SEEK
    | MediaPlayerEntityFeature.VOLUME_SET
    | MediaPlayerEntityFeature.VOLUME_MUTE
    | MediaPlayerEntityFeature.SHUFFLE_SET
    | MediaPlayerEntityFeature.REPEAT_SET
    | MediaPlayerEntityFeature.SELECT_SOURCE
    | MediaPlayerEntityFeature.PLAY_MEDIA
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: ReveraCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([ReveraMediaPlayer(coordinator, entry)])


class ReveraMediaPlayer(CoordinatorEntity[ReveraCoordinator], MediaPlayerEntity):  # type: ignore[misc]
    """Media player entity exposing Revera Media Hub or Companion playback."""

    _attr_has_entity_name = True
    _attr_name = "Player"
    _attr_supported_features = SUPPORT_REVERA
    _attr_media_content_type = MediaType.MUSIC

    def __init__(self, coordinator: ReveraCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_player"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Revera / FaserF",
            model="Revera Media Hub",
        )

    def _pb(self) -> dict[str, Any]:
        return dict((self.coordinator.data or {}).get("playback") or {})

    @property
    def state(self) -> MediaPlayerState:
        raw = str(self._pb().get("state") or "idle").lower()
        if raw == "playing":
            return MediaPlayerState.PLAYING
        if raw == "paused":
            return MediaPlayerState.PAUSED
        if raw in ("idle", "standby"):
            return MediaPlayerState.IDLE
        return MediaPlayerState.OFF

    @property
    def media_title(self) -> str | None:
        trk = self._pb().get("track") or {}
        return trk.get("name") or trk.get("title")

    @property
    def media_artist(self) -> str | None:
        trk = self._pb().get("track") or {}
        artists = trk.get("artists") or []
        if isinstance(artists, list) and artists:
            return ", ".join(str(a.get("name") or "") for a in artists if a.get("name"))
        return trk.get("artist")

    @property
    def media_album_name(self) -> str | None:
        trk = self._pb().get("track") or {}
        alb = trk.get("album")
        return alb.get("name") if isinstance(alb, dict) else alb

    @property
    def media_image_url(self) -> str | None:
        trk = self._pb().get("track") or {}
        return trk.get("image")

    @property
    def media_duration(self) -> int | None:
        ms = self._pb().get("duration_ms")
        return int(ms / 1000) if isinstance(ms, (int, float)) and ms > 0 else None

    @property
    def media_position(self) -> int | None:
        ms = self._pb().get("position_ms")
        return int(ms / 1000) if isinstance(ms, (int, float)) else None

    @property
    def volume_level(self) -> float | None:
        vol = self._pb().get("volume")
        return float(vol) if isinstance(vol, (int, float)) else None

    @property
    def is_volume_muted(self) -> bool | None:
        return bool(self._pb().get("is_muted", False))

    @property
    def shuffle(self) -> bool | None:
        return bool(self._pb().get("shuffle", False))

    @property
    def repeat(self) -> RepeatMode | None:
        rep = str(self._pb().get("repeat") or "off").lower()
        if rep == "one":
            return RepeatMode.ONE
        if rep == "all":
            return RepeatMode.ALL
        return RepeatMode.OFF

    @property
    def source_list(self) -> list[str]:
        devices = list(self._pb().get("devices") or [])
        casts = list((self.coordinator.data or {}).get("cast_devices") or [])
        names = [str(d.get("name")) for d in devices if d.get("name")]
        names.extend(f"Cast: {c.get('name')}" for c in casts if c.get("name"))
        return names

    async def _send(self, action: str, **kwargs: Any) -> None:
        if self.coordinator.mode == MODE_COMPANION or self.coordinator.client is None:
            self.coordinator.queue_companion_command(action, **kwargs)
            return
        await self.coordinator.client.send_command(action, **kwargs)
        await self.coordinator.async_request_refresh()

    async def async_media_play(self) -> None:
        await self._send("play")

    async def async_media_pause(self) -> None:
        await self._send("pause")

    async def async_media_stop(self) -> None:
        await self._send("pause")

    async def async_media_next_track(self) -> None:
        await self._send("next")

    async def async_media_previous_track(self) -> None:
        await self._send("previous")

    async def async_media_seek(self, position: float) -> None:
        await self._send("seek", position_ms=int(position * 1000))

    async def async_set_volume_level(self, volume: float) -> None:
        await self._send("volume", volume=volume)

    async def async_mute_volume(self, mute: bool) -> None:
        await self._send("mute" if mute else "unmute")

    async def async_set_shuffle(self, shuffle: bool) -> None:
        await self._send("shuffle", shuffle=shuffle)

    async def async_set_repeat(self, repeat: RepeatMode) -> None:
        rep = "one" if repeat == RepeatMode.ONE else ("all" if repeat == RepeatMode.ALL else "off")
        await self._send("repeat", repeat=rep)

    async def async_select_source(self, source: str) -> None:
        if source.startswith("Cast: ") and self.coordinator.client is not None:
            target = source.removeprefix("Cast: ")
            casts = list((self.coordinator.data or {}).get("cast_devices") or [])
            match = next((c for c in casts if c.get("name") == target), None)
            if match:
                fmt = str(self._entry.options.get(CONF_AUDIO_FORMAT, "flac"))
                await self.coordinator.client._request(  # noqa: SLF001
                    "POST",
                    "/api/v1/cast/play",
                    json_body={"device_id": match["id"], "title": f"Revera ({fmt})"},
                )
            return
        devices = list(self._pb().get("devices") or [])
        match = next((d for d in devices if d.get("name") == source), None)
        if match:
            await self._send("transfer", device_id=match["id"])

    async def async_play_media(
        self, media_type: MediaType | str, media_id: str, **kwargs: Any
    ) -> None:
        await self._send("play", uri=media_id)
