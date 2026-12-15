"""Sensor entities for Revera Media Hub."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import ReveraCoordinator


@dataclass(frozen=True, kw_only=True)
class ReveraSensorDescription(SensorEntityDescription):
    value_fn: Callable[[dict[str, Any]], Any]


SENSORS: tuple[ReveraSensorDescription, ...] = (
    ReveraSensorDescription(
        key="connection_state",
        name="Connection State",
        icon="mdi:lan-connect",
        value_fn=lambda d: "connected" if d.get("status") else "disconnected",
    ),
    ReveraSensorDescription(
        key="loaded_extensions",
        name="Loaded Extensions",
        icon="mdi:puzzle",
        value_fn=lambda d: len((d.get("extensions") or {}).get("extensions") or []),
    ),
    ReveraSensorDescription(
        key="spotify_cdp_capability",
        name="Private CDP Bridge",
        icon="mdi:shield-key",
        value_fn=lambda d: ((d.get("status") or {}).get("capabilities") or {}).get(
            "spotify_cdp", "unavailable"
        ),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: ReveraCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([ReveraSensor(coordinator, entry, desc) for desc in SENSORS])


class ReveraSensor(CoordinatorEntity[ReveraCoordinator], SensorEntity):  # type: ignore[misc]
    """Diagnostic status sensor for Revera Media Hub."""

    entity_description: ReveraSensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: ReveraCoordinator,
        entry: ConfigEntry,
        description: ReveraSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name=entry.title
        )

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.coordinator.data or {})
