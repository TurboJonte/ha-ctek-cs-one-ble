"""Constants for the CTEK CS ONE integration.

The GATT layout and value encodings were taken from the official CTEK app.
All integers are little-endian.
"""
from __future__ import annotations

DOMAIN = "ctek_cs_one"
MANUFACTURER = "CTEK"

UPDATE_INTERVAL_SECONDS = 30
READ_TIMEOUT = 10
CONNECT_TIMEOUT = 30

# Services
SERVICE_DATA = "c6110001-756e-425d-9ab4-76e46e4adc17"
SERVICE_CONTROL = "c6110001-756e-425d-9ab4-76e46e4adcb1"
SERVICE_SETTINGS = "a77d0001-baf5-4349-967e-c617093fa66f"
SERVICE_DEVICE_INFO = "0000180a-0000-1000-8000-00805f9b34fb"


def _uuid16(short: int) -> str:
    return f"{short:08x}-0000-1000-8000-00805f9b34fb"


# Characteristics as (service uuid, characteristic uuid)
CHAR_STORED_PROGRAMS = (SERVICE_DATA, _uuid16(0x02))
CHAR_BATTERY_VOLTAGE = (SERVICE_DATA, _uuid16(0x03))  # uint16, mV
CHAR_CURRENT_OUTPUT = (SERVICE_DATA, _uuid16(0x04))  # uint16, mA
CHAR_STATE_OF_CHARGE = (SERVICE_DATA, _uuid16(0x05))  # uint8
CHAR_CHARGE_STATE = (SERVICE_DATA, _uuid16(0x07))  # uint8, see CHARGE_STATES
CHAR_DETECTED_BATTERY_TYPE = (SERVICE_DATA, _uuid16(0x08))  # uint8
CHAR_ESTIMATED_CAPACITY = (SERVICE_DATA, _uuid16(0x09))
CHAR_AMBIENT_TEMPERATURE = (SERVICE_DATA, _uuid16(0x0A))
CHAR_REMAINING_TIME = (SERVICE_DATA, _uuid16(0x0B))  # uint8, 255 = unknown
CHAR_CHARGE_TIME = (SERVICE_DATA, _uuid16(0x0C))  # uint16, whole hours this session
CHAR_ENERGY_CHARGED = (SERVICE_DATA, _uuid16(0x0D))  # uint16, whole Ah this session
CHAR_ERROR_CODE = (SERVICE_DATA, _uuid16(0x0E))  # uint32
CHAR_TOTAL_CHARGE_TIME = (SERVICE_DATA, _uuid16(0x0F))  # uint32, lifetime hours
CHAR_TOTAL_CHARGED = (SERVICE_DATA, _uuid16(0x10))  # uint32, lifetime Ah
CHAR_INTERNAL_TEMPERATURE = (SERVICE_DATA, _uuid16(0x11))  # sint8, degC
CHAR_CHARGE_STEP = (SERVICE_DATA, _uuid16(0x12))  # uint16, internal step of the charge curve

CHAR_PROGRAM_ID = (SERVICE_CONTROL, _uuid16(0x02))  # uint16, read/write/notify
CHAR_WAKEUP_BUTTON = (SERVICE_CONTROL, _uuid16(0x06))  # write uint8 1

CHAR_LED_INTENSITY = (SERVICE_SETTINGS, "a77d0002-baf5-4349-967e-c617093fa66f")  # uint8, %

CHAR_MODEL_NUMBER = (SERVICE_DEVICE_INFO, _uuid16(0x2A24))
CHAR_SERIAL_NUMBER = (SERVICE_DEVICE_INFO, _uuid16(0x2A25))
CHAR_FIRMWARE_REVISION = (SERVICE_DEVICE_INFO, _uuid16(0x2A26))
CHAR_HARDWARE_REVISION = (SERVICE_DEVICE_INFO, _uuid16(0x2A27))

# Charge states as defined by the CTEK app (ChargerState enum).
CHARGE_STATES: dict[int, str] = {
    0: "error",
    1: "idle",
    2: "waiting",
    3: "start",
    4: "check",
    5: "charge",
    6: "care",
    7: "bulk",
    8: "absorption",
    9: "float",
    10: "pulse",
    11: "analyze",
    12: "wake_up",
    13: "supply",
    14: "stopped",
}

# States in which the charger is actively delivering charge.
CHARGING_STATES = {"start", "charge", "bulk", "absorption", "float", "pulse", "care", "supply", "wake_up"}
