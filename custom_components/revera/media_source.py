"""Native Home Assistant MediaSource exposing playlists, liked tracks, and live audio stream."""

from __future__ import annotations

from typing import Any

from homeassistant.components.media_player import MediaClass, MediaType
from homeassistant.components.media_source import (
    BrowseMediaSource,
    MediaSource,
    MediaSourceItem,
    PlayMedia,
    Unresolvable,
)
from homeassistant.core import HomeAssistant

from .const import CONF_AUDIO_FORMAT, DOMAIN
from .coordinator import ReveraCoordinator


async def async_get_media_source(hass: HomeAssistant) -> MediaSource:
    """Set up Revera Media Source."""
    return ReveraMediaSource(hass)


class ReveraMediaSource(MediaSource):  # type: ignore[misc]
    """Provides Revera library categories and audio streams inside HA Media Browser."""

    name = "Revera Media Hub"

    def __init__(self, hass: HomeAssistant) -> None:
        super().__init__(DOMAIN)
        self.hass = hass

    def _first_coordinator(self) -> ReveraCoordinator | None:
        entries = self.hass.data.get(DOMAIN) or {}
        for val in entries.values():
            if isinstance(val, ReveraCoordinator):
                return val
        return None

    async def async_resolve_media(self, item: MediaSourceItem) -> PlayMedia:
        coord = self._first_coordinator()
        if coord is None or coord.client is None:
            raise Unresolvable("No active Revera Media Hub instance")
        ident = item.identifier or ""
        fmt = str(coord.entry.options.get(CONF_AUDIO_FORMAT, "flac"))
        if ident == "live_stream":
            mime = (
                "audio/flac" if fmt == "flac" else ("audio/mpeg" if fmt == "mp3" else "audio/wav")
            )
            return PlayMedia(coord.client.stream_url(fmt), mime)

        # Resolve track via extension audio-source first, else fallback to live stream
        res = await coord.client._request(  # noqa: SLF001
            "POST",
            "/api/v1/resolve/audio",
            json_body={"id": ident, "uri": ident},
        )
        src = (res.get("source") or {}).get("result") or {}
        if isinstance(src, dict) and src.get("url"):
            return PlayMedia(str(src["url"]), str(src.get("mimeType") or "audio/mpeg"))

        await coord.client.send_command("play", uri=ident)
        return PlayMedia(coord.client.stream_url(fmt), "audio/flac")

    async def async_browse_media(self, item: MediaSourceItem) -> BrowseMediaSource:
        coord = self._first_coordinator()
        ident = item.identifier or ""
        if not ident:
            return BrowseMediaSource(
                domain=DOMAIN,
                identifier="",
                media_class=MediaClass.DIRECTORY,
                media_content_type=MediaType.MUSIC,
                title="Revera Media Hub",
                can_play=False,
                can_expand=True,
                children=[
                    BrowseMediaSource(
                        domain=DOMAIN,
                        identifier="live_stream",
                        media_class=MediaClass.MUSIC,
                        media_content_type=MediaType.MUSIC,
                        title="Live Hub Audio Stream",
                        can_play=True,
                        can_expand=False,
                    ),
                    BrowseMediaSource(
                        domain=DOMAIN,
                        identifier="playlists",
                        media_class=MediaClass.DIRECTORY,
                        media_content_type=MediaType.PLAYLIST,
                        title="Playlists",
                        can_play=False,
                        can_expand=True,
                    ),
                    BrowseMediaSource(
                        domain=DOMAIN,
                        identifier="liked",
                        media_class=MediaClass.DIRECTORY,
                        media_content_type=MediaType.MUSIC,
                        title="Liked Tracks",
                        can_play=False,
                        can_expand=True,
                    ),
                ],
            )

        children: list[BrowseMediaSource] = []
        if coord and coord.client:
            data = await coord.client.get_library(ident)
            bridge = data.get("bridge") or {}
            items: list[dict[str, Any]] = list(bridge.get("items") or [])
            for raw in items:
                entry = raw.get("track") if isinstance(raw.get("track"), dict) else raw
                uri = str(entry.get("uri") or entry.get("id") or "")
                title = str(entry.get("name") or entry.get("title") or uri)
                if not uri:
                    continue
                children.append(
                    BrowseMediaSource(
                        domain=DOMAIN,
                        identifier=uri,
                        media_class=MediaClass.TRACK if ident == "liked" else MediaClass.PLAYLIST,
                        media_content_type=MediaType.MUSIC,
                        title=title,
                        can_play=True,
                        can_expand=False,
                    )
                )

        return BrowseMediaSource(
            domain=DOMAIN,
            identifier=ident,
            media_class=MediaClass.DIRECTORY,
            media_content_type=MediaType.MUSIC,
            title=ident.title(),
            can_play=False,
            can_expand=True,
            children=children,
        )
