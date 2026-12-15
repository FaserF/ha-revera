"""Switch entity for Revera Media Hub audio mute control."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import ReveraCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: ReveraCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([ReveraMuteSwitch(coordinator, entry)])


class ReveraMuteSwitch(CoordinatorEntity[ReveraCoordinator], SwitchEntity):  # type: ignore[misc]
    """Manual mute switch for the Media Hub virtual audio sink."""

    _attr_has_entity_name = True
    _attr_name = "Sink Mute"
    _attr_icon = "mdi:volume-mute"

    def __init__(self, coordinator: ReveraCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_sink_mute"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name=entry.title
        )

    @property
    def is_on(self) -> bool:
        pb = (self.coordinator.data or {}).get("playback") or {}
        return bool(pb.get("is_muted", False))

    async def async_turn_on(self, **kwargs: Any) -> None:
        if self.coordinator.client:
            await self.coordinator.client.send_command("mute")
            await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        if self.coordinator.client:
            await self.coordinator.client.send_command("unmute")
            await self.coordinator.async_request_refresh()
