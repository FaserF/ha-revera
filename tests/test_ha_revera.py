"""Unit tests for FaserF/ha-revera integration, media_source, companion webhook, and extension packaging."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant.components.media_player import MediaPlayerState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.revera.const import (
    CONF_HOST,
    CONF_MODE,
    CONF_PORT,
    CONF_WEBHOOK_ID,
    DOMAIN,
    MODE_ADDON,
    MODE_COMPANION,
)
from custom_components.revera.coordinator import ReveraCoordinator
from custom_components.revera.media_player import ReveraMediaPlayer
from custom_components.revera.media_source import async_get_media_source
from scripts.package_extensions import build_packages


async def test_config_flow_addon_and_companion(hass: HomeAssistant, socket_enabled: None) -> None:
    """Test both Media Hub Add-on and Official Revera Companion ConfigFlow paths."""
    with (
        patch(
            "custom_components.revera.config_flow.ReveraApiClient.get_status",
            new=AsyncMock(return_value={"service": "media-hub"}),
        ),
        patch(
            "custom_components.revera.async_setup_entry",
            new=AsyncMock(return_value=True),
        ),
    ):
        res = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
        assert res["type"] == FlowResultType.FORM
        res2 = await hass.config_entries.flow.async_configure(
            res["flow_id"], {CONF_MODE: MODE_ADDON}
        )
        assert res2["type"] == FlowResultType.FORM
        res3 = await hass.config_entries.flow.async_configure(
            res2["flow_id"], {CONF_HOST: "127.0.0.1", CONF_PORT: 8198}
        )
        if res3.get("step_id") == "privacy":
            res3 = await hass.config_entries.flow.async_configure(
                res3["flow_id"], {"privacy_accepted": True}
            )
        assert res3["type"] == FlowResultType.CREATE_ENTRY
        assert res3["data"][CONF_HOST] == "127.0.0.1"

    with patch(
        "custom_components.revera.async_setup_entry",
        new=AsyncMock(return_value=True),
    ):
        res_c = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
        res_c2 = await hass.config_entries.flow.async_configure(
            res_c["flow_id"], {CONF_MODE: MODE_COMPANION}
        )
        assert res_c2["type"] == FlowResultType.FORM
        res_c3 = await hass.config_entries.flow.async_configure(
            res_c2["flow_id"], {CONF_WEBHOOK_ID: "wid_123"}
        )
        if res_c3.get("step_id") == "privacy":
            res_c3 = await hass.config_entries.flow.async_configure(
                res_c3["flow_id"], {"privacy_accepted": True}
            )
        assert res_c3["type"] == FlowResultType.CREATE_ENTRY
        assert res_c3["data"][CONF_WEBHOOK_ID] == "wid_123"


async def test_companion_webhook_and_media_player_entity(hass: HomeAssistant) -> None:
    """Test ReveraCoordinator companion webhook state & ReveraMediaPlayer properties."""
    entry = MagicMock()
    entry.entry_id = "entry_1"
    entry.title = "Revera App Companion"
    entry.data = {CONF_MODE: MODE_COMPANION, CONF_WEBHOOK_ID: "wid_123"}
    entry.options = {}

    coord = ReveraCoordinator(hass, None, entry)
    coord.queue_companion_command("pause")
    reply = coord.handle_companion_webhook(
        {
            "playback": {
                "state": "playing",
                "track": {
                    "name": "Starlight",
                    "artists": [{"name": "Muse"}],
                    "uri": "spotify:track:1",
                },
                "volume": 0.75,
                "is_muted": False,
                "devices": [{"id": "dev1", "name": "Living Room"}],
            }
        }
    )
    assert reply["commands"] == [{"action": "pause"}]

    player = ReveraMediaPlayer(coord, entry)
    assert player.state == MediaPlayerState.PLAYING
    assert player.media_title == "Starlight"
    assert player.media_artist == "Muse"
    assert player.volume_level == 0.75
    assert "Living Room" in player.source_list


async def test_media_source_browse_and_resolve(hass: HomeAssistant) -> None:
    """Test native HA MediaSource browsing and live stream resolution."""
    entry = MagicMock()
    entry.entry_id = "entry_addon"
    entry.title = "Revera Media Hub"
    entry.data = {CONF_MODE: MODE_ADDON, CONF_HOST: "127.0.0.1", CONF_PORT: 8198}
    entry.options = {"audio_format": "flac"}

    fake_client = MagicMock()
    fake_client.stream_url.return_value = "http://127.0.0.1:8198/api/v1/audio/stream?fmt=flac"
    coord = ReveraCoordinator(hass, fake_client, entry)
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coord

    src = await async_get_media_source(hass)
    from homeassistant.components.media_source import MediaSourceItem

    root = await src.async_browse_media(MediaSourceItem(hass, DOMAIN, "", None))
    assert any(c.identifier == "live_stream" for c in root.children)
    resolved = await src.async_resolve_media(MediaSourceItem(hass, DOMAIN, "live_stream", None))
    assert resolved.mime_type == "audio/flac"
    assert "audio/stream" in resolved.url


def test_package_extensions_builds_integration_and_extension_zips(tmp_path: Path) -> None:
    """Verify scripts/package_extensions.py packages revera.zip and all 4 companion extensions."""
    built = build_packages(tmp_path)
    names = {p.name for p in built}
    assert "revera.zip" in names
    assert "io.github.faserf.ha_revera_companion.zip" in names
    assert "io.github.faserf.group_sessions_sync.zip" in names
    assert "io.github.faserf.ytmusic_cli_bridge.zip" in names
    assert "io.github.faserf.soundcloud_cli_bridge.zip" in names
    assert "index.json" in names

    idx = json.loads((tmp_path / "index.json").read_text(encoding="utf-8"))
    assert all("sha256" in e for e in idx["extensions"])
    with zipfile.ZipFile(tmp_path / "revera.zip", "r") as zf:
        assert "manifest.json" in zf.namelist()
