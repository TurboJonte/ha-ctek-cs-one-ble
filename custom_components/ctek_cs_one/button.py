"""Buttons for the CTEK CS ONE."""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import CsOneConfigEntry
from .entity import CsOneEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: CsOneConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([CsOneWakeUpButton(entry.runtime_data)])


class CsOneWakeUpButton(CsOneEntity, ButtonEntity):
    """Same as the app's WAKE UP button, for reviving deeply discharged batteries."""

    _attr_translation_key = "wake_up"
    _attr_entity_registry_enabled_default = False

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "wake_up")

    async def async_press(self) -> None:
        await self.coordinator.async_wake_up()
