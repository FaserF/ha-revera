"""Diagnostics support for Revera Media Hub (with 2026.12+ ISSUE_KEYS_TO_REDACT)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN

TO_REDACT = {"api_key", "token", "webhook_id", "host", "url", "cookie", "sp_dc"}
ISSUE_KEYS_TO_REDACT = {"error", "host", "ip", "token"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return redacted diagnostics for a Revera config entry."""
    coordinator = hass.data[DOMAIN][entry.entry_id]
    return {
        "entry": async_redact_data(entry.as_dict(), TO_REDACT),
        "data": async_redact_data(coordinator.data or {}, TO_REDACT),
    }
