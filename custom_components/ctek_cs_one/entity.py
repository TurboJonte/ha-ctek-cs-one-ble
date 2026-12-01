"""Shared entity base for the CTEK CS ONE."""
from __future__ import annotations

from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER
from .coordinator import CsOneCoordinator


class CsOneEntity(CoordinatorEntity[CsOneCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: CsOneCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.address}_{key}"
        info = coordinator.device_info
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.address)},
            connections={(CONNECTION_BLUETOOTH, coordinator.address)},
            manufacturer=MANUFACTURER,
            name="CTEK CS ONE",
            model="CS ONE",
            model_id=info.get("model"),
            serial_number=info.get("serial"),
            sw_version=info.get("sw_version"),
            hw_version=info.get("hw_version"),
        )
