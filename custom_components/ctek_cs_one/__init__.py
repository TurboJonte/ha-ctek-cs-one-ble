"""CTEK CS ONE battery charger over Bluetooth LE."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS, Platform
from homeassistant.core import HomeAssistant

from .coordinator import CsOneCoordinator

PLATFORMS = [Platform.SENSOR, Platform.BUTTON]

type CsOneConfigEntry = ConfigEntry[CsOneCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: CsOneConfigEntry) -> bool:
    coordinator = CsOneCoordinator(hass, entry, entry.data[CONF_ADDRESS])
    # Do not block setup if the charger is out of range or busy; entities become
    # available on the first successful update.
    await coordinator.async_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: CsOneConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.async_shutdown()
    return unloaded
