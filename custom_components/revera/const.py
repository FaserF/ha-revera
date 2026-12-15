"""Constants for the Revera Media Hub integration."""

from __future__ import annotations

from homeassistant.const import Platform

DOMAIN = "revera"
DEFAULT_PORT = 8098
DEFAULT_SCAN_INTERVAL = 30

CONF_HOST = "host"
CONF_PORT = "port"
CONF_API_KEY = "api_key"
CONF_MODE = "mode"
CONF_WEBHOOK_ID = "webhook_id"
CONF_POLLING_INTERVAL = "polling_interval"
CONF_AUDIO_FORMAT = "audio_format"

MODE_ADDON = "addon"
MODE_COMPANION = "companion"

ADDON_SLUG_LOCAL = "local_media-hub"
ADDON_SERVICE = "media_hub"

PLATFORMS: list[Platform] = [
    Platform.MEDIA_PLAYER,
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.SWITCH,
]
