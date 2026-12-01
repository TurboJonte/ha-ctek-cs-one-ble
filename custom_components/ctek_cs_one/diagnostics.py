"""Diagnostics for the CTEK CS ONE: raw dump of every readable characteristic."""
from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from . import CsOneConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: CsOneConfigEntry
) -> dict[str, Any]:
    coordinator = entry.runtime_data
    return {
        "decoded": coordinator.data,
        "device_info": coordinator.device_info,
        "programs": coordinator.programs,
        "raw": await coordinator.async_dump_raw(),
        "notifications": coordinator.raw_notifications,
    }
