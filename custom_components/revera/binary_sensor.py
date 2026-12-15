"""Binary sensor entities for Revera Media Hub."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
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
    async_add_entities([ReveraAdMuteBinarySensor(coordinator, entry)])


class ReveraAdMuteBinarySensor(CoordinatorEntity[ReveraCoordinator], BinarySensorEntity):  # type: ignore[misc]
    """Indicates whether server-side ad muting is currently active."""

    _attr_has_entity_name = True
    _attr_name = "Ad Mute Active"
    _attr_icon = "mdi:volume-off"

    def __init__(self, coordinator: ReveraCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_ad_mute_active"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name=entry.title
        )

    @property
    def is_on(self) -> bool:
        pb = (self.coordinator.data or {}).get("playback") or {}
        return bool(pb.get("ad_muted", False))
