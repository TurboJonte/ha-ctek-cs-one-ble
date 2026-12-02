"""Sensors for the CTEK CS ONE."""
from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfPower,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import CsOneConfigEntry
from .const import CHARGE_STATES
from .entity import CsOneEntity


@dataclass(frozen=True, kw_only=True)
class CsOneSensorDescription(SensorEntityDescription):
    """Sensor description; `key` is also the coordinator data key."""


SENSORS: tuple[CsOneSensorDescription, ...] = (
    CsOneSensorDescription(
        key="battery_voltage",
        translation_key="battery_voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        suggested_display_precision=2,
    ),
    CsOneSensorDescription(
        key="charging_current",
        translation_key="charging_current",
        device_class=SensorDeviceClass.CURRENT,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        suggested_display_precision=2,
    ),
    CsOneSensorDescription(
        key="charging_power",
        translation_key="charging_power",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        suggested_display_precision=1,
    ),
    CsOneSensorDescription(
        key="charge_state",
        translation_key="charge_state",
        device_class=SensorDeviceClass.ENUM,
        options=list(CHARGE_STATES.values()),
    ),
    CsOneSensorDescription(
        key="program",
        translation_key="program",
    ),
    CsOneSensorDescription(
        key="state_of_charge",
        translation_key="state_of_charge",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
    ),
    CsOneSensorDescription(
        key="internal_temperature",
        translation_key="internal_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    CsOneSensorDescription(
        key="led_intensity",
        translation_key="led_intensity",
        native_unit_of_measurement=PERCENTAGE,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    # The meaning/units of the following values are not documented in the app;
    # they are exposed raw and disabled by default until verified.
    CsOneSensorDescription(
        key="remaining_time",
        translation_key="remaining_time",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
    ),
    CsOneSensorDescription(
        key="ambient_temperature",
        translation_key="ambient_temperature",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    CsOneSensorDescription(
        key="detected_battery_type",
        translation_key="detected_battery_type",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    CsOneSensorDescription(
        key="estimated_capacity",
        translation_key="estimated_capacity",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    # Session counters (reset when a new charge starts); whole units only.
    CsOneSensorDescription(
        key="charge_time",
        translation_key="charge_time",
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTime.HOURS,
    ),
    CsOneSensorDescription(
        key="energy_charged",
        translation_key="energy_charged",
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement="Ah",
    ),
    # Lifetime counters of the charger.
    CsOneSensorDescription(
        key="total_charge_time",
        translation_key="total_charge_time",
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfTime.HOURS,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    CsOneSensorDescription(
        key="total_charged",
        translation_key="total_charged",
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement="Ah",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    CsOneSensorDescription(
        key="charge_step",
        translation_key="charge_step",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    CsOneSensorDescription(
        key="error_code",
        translation_key="error_code",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: CsOneConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(CsOneSensor(coordinator, description) for description in SENSORS)


class CsOneSensor(CsOneEntity, SensorEntity):
    entity_description: CsOneSensorDescription

    def __init__(self, coordinator, description: CsOneSensorDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self):
        if not self.coordinator.data:
            return None
        return self.coordinator.data.get(self.entity_description.key)

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data or {}
        if self.entity_description.key == "charge_state":
            return {"code": data.get("charge_state_raw")}
        if self.entity_description.key == "program":
            return {"program_id": data.get("program_id")}
        return None
