"""Bluetooth connection and polling for the CTEK CS ONE."""
from __future__ import annotations

import asyncio
import logging
from datetime import timedelta
from typing import Any

from bleak import BleakClient
from bleak.backends.characteristic import BleakGATTCharacteristic
from bleak.exc import BleakError
from bleak_retry_connector import establish_connection
from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .agent import PairingAgent
from .const import (
    CHAR_AMBIENT_TEMPERATURE,
    CHAR_BATTERY_VOLTAGE,
    CHAR_CHARGE_STATE,
    CHAR_CHARGE_STEP,
    CHAR_CHARGE_TIME,
    CHAR_CURRENT_OUTPUT,
    CHAR_DETECTED_BATTERY_TYPE,
    CHAR_ENERGY_CHARGED,
    CHAR_ERROR_CODE,
    CHAR_ESTIMATED_CAPACITY,
    CHAR_FIRMWARE_REVISION,
    CHAR_HARDWARE_REVISION,
    CHAR_INTERNAL_TEMPERATURE,
    CHAR_LED_INTENSITY,
    CHAR_MODEL_NUMBER,
    CHAR_PROGRAM_ID,
    CHAR_REMAINING_TIME,
    CHAR_SERIAL_NUMBER,
    CHAR_STATE_OF_CHARGE,
    CHAR_STORED_PROGRAMS,
    CHAR_TOTAL_CHARGE_TIME,
    CHAR_TOTAL_CHARGED,
    CHAR_WAKEUP_BUTTON,
    CHARGE_STATES,
    CONNECT_TIMEOUT,
    DOMAIN,
    READ_TIMEOUT,
    SERVICE_CONTROL,
    SERVICE_DATA,
    UPDATE_INTERVAL_SECONDS,
)

_LOGGER = logging.getLogger(__name__)

CharKey = tuple[str, str]


def _uint(data: bytes) -> int:
    return int.from_bytes(data, "little", signed=False)


def _sint8(data: bytes) -> int:
    return int.from_bytes(data[:1], "little", signed=True)


def _text(data: bytes) -> str:
    return data.split(b"\x00", 1)[0].decode("utf-8", errors="replace").strip()


class NotPairedError(Exception):
    """Raised when the charger refuses access because the link is not bonded."""


class CsOneCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Keeps a bonded GATT connection to the charger and polls its values."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, address: str) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {address}",
            update_interval=timedelta(seconds=UPDATE_INTERVAL_SECONDS),
        )
        self.address = address
        self.device_info: dict[str, str] = {}
        self.programs: dict[int, str] = {}
        self._client: BleakClient | None = None
        self._chars: dict[CharKey, BleakGATTCharacteristic] = {}
        self._lock = asyncio.Lock()
        self.raw_notifications: dict[str, list[str]] = {}

    # ------------------------------------------------------------------ connection

    @callback
    def _on_disconnect(self, _client: BleakClient) -> None:
        _LOGGER.debug("%s: disconnected", self.address)
        self._client = None
        self._chars = {}

    async def _connect(self) -> BleakClient:
        if self._client is not None and self._client.is_connected:
            return self._client
        device = bluetooth.async_ble_device_from_address(self.hass, self.address, connectable=True)
        if device is None:
            raise UpdateFailed("CS ONE is not in Bluetooth range of a connectable adapter")
        client = await establish_connection(
            BleakClient,
            device,
            self.address,
            disconnected_callback=self._on_disconnect,
            timeout=CONNECT_TIMEOUT,
            use_services_cache=False,
        )
        self._client = client
        self._chars = {
            (service.uuid, char.uuid): char
            for service in client.services
            for char in service.characteristics
        }
        try:
            await self._read(CHAR_PROGRAM_ID)
        except (TimeoutError, BleakError) as err:
            # Not bonded: the CTEK characteristics are only readable over an
            # encrypted link. Try to pair; this only succeeds while the charger
            # is in its pairing window (2 min after power-on, no battery).
            _LOGGER.debug("%s: protected read failed (%r), trying to pair", self.address, err)
            try:
                async with PairingAgent():
                    await asyncio.wait_for(client.pair(), timeout=30)
            except Exception as pair_err:  # noqa: BLE001
                await self._disconnect()
                raise NotPairedError(str(pair_err)) from pair_err
            await self._disconnect()
            raise UpdateFailed("Paired with the CS ONE, values follow on the next update")
        await self._read_static()
        await self._subscribe()
        _LOGGER.debug("%s: connected", self.address)
        return client

    async def _disconnect(self) -> None:
        client, self._client = self._client, None
        self._chars = {}
        if client is not None:
            try:
                await client.disconnect()
            except BleakError:
                pass

    async def async_shutdown(self) -> None:
        await super().async_shutdown()
        await self._disconnect()

    # ------------------------------------------------------------------ GATT helpers

    def _char(self, key: CharKey) -> BleakGATTCharacteristic:
        char = self._chars.get(key)
        if char is None:
            raise UpdateFailed(f"Characteristic {key[1]} not found on the charger")
        return char

    async def _read(self, key: CharKey) -> bytes:
        assert self._client is not None
        return bytes(
            await asyncio.wait_for(self._client.read_gatt_char(self._char(key)), READ_TIMEOUT)
        )

    async def _read_optional(self, key: CharKey) -> bytes | None:
        if key not in self._chars:
            return None
        try:
            return await self._read(key)
        except BleakError as err:
            _LOGGER.debug("%s: reading %s failed: %r", self.address, key[1], err)
            return None

    async def _read_static(self) -> None:
        for name, key in (
            ("model", CHAR_MODEL_NUMBER),
            ("serial", CHAR_SERIAL_NUMBER),
            ("sw_version", CHAR_FIRMWARE_REVISION),
            ("hw_version", CHAR_HARDWARE_REVISION),
        ):
            if (raw := await self._read_optional(key)) is not None:
                self.device_info[name] = _text(raw)
        if (raw := await self._read_optional(CHAR_STORED_PROGRAMS)) is not None:
            self._parse_program_entry(raw)

    def _parse_program_entry(self, raw: bytes) -> None:
        # Entry: uint16 program id followed by a zero-padded name, e.g. 06 00 "APTO".
        if len(raw) >= 3:
            self.programs[_uint(raw[:2])] = _text(raw[2:])

    async def _subscribe(self) -> None:
        assert self._client is not None

        def handler(key: CharKey):
            def _handle(_char: BleakGATTCharacteristic, payload: bytearray) -> None:
                self._handle_notification(key, bytes(payload))
            return _handle

        keys = [
            key
            for key, char in self._chars.items()
            if key[0] in (SERVICE_DATA, SERVICE_CONTROL)
            and ("notify" in char.properties or "indicate" in char.properties)
        ]
        for key in keys:
            if key in self._chars:
                try:
                    await self._client.start_notify(self._char(key), handler(key))
                except BleakError as err:
                    _LOGGER.debug("%s: subscribing to %s failed: %r", self.address, key[1], err)

    @callback
    def _handle_notification(self, key: CharKey, payload: bytes) -> None:
        _LOGGER.debug("%s: notification %s %s", self.address, key[1], payload.hex())
        history = self.raw_notifications.setdefault(f"{key[0][-5:]}/{key[1][4:8]}", [])
        history.append(payload.hex())
        del history[:-20]
        if key == CHAR_STORED_PROGRAMS:
            self._parse_program_entry(payload)
            return
        if self.data is None:
            return
        data = dict(self.data)
        self._decode(key, payload, data)
        self.async_set_updated_data(data)

    # ------------------------------------------------------------------ decoding

    def _decode(self, key: CharKey, raw: bytes, data: dict[str, Any]) -> None:
        if not raw:
            return
        if key == CHAR_BATTERY_VOLTAGE:
            data["battery_voltage"] = _uint(raw[:2]) / 1000
        elif key == CHAR_CURRENT_OUTPUT:
            data["charging_current"] = _uint(raw[:2]) / 1000
        elif key == CHAR_STATE_OF_CHARGE:
            data["state_of_charge"] = raw[0]
        elif key == CHAR_CHARGE_STATE:
            data["charge_state_raw"] = raw[0]
            data["charge_state"] = CHARGE_STATES.get(raw[0])
        elif key == CHAR_PROGRAM_ID:
            program_id = _uint(raw[:2])
            data["program_id"] = program_id
            data["program"] = self.programs.get(program_id, str(program_id))
        elif key == CHAR_REMAINING_TIME:
            data["remaining_time"] = None if raw[0] == 0xFF else raw[0]
        elif key == CHAR_INTERNAL_TEMPERATURE:
            data["internal_temperature"] = _sint8(raw)
        elif key == CHAR_AMBIENT_TEMPERATURE:
            data["ambient_temperature"] = _sint8(raw)
        elif key == CHAR_DETECTED_BATTERY_TYPE:
            data["detected_battery_type"] = raw[0]
        elif key == CHAR_ESTIMATED_CAPACITY:
            data["estimated_capacity"] = _uint(raw)
        elif key == CHAR_CHARGE_TIME:
            data["charge_time"] = _uint(raw)
        elif key == CHAR_ENERGY_CHARGED:
            data["energy_charged"] = _uint(raw)
        elif key == CHAR_TOTAL_CHARGE_TIME:
            data["total_charge_time"] = _uint(raw[:4])
        elif key == CHAR_TOTAL_CHARGED:
            data["total_charged"] = _uint(raw[:4])
        elif key == CHAR_CHARGE_STEP:
            data["charge_step"] = _uint(raw[:2])
        elif key == CHAR_ERROR_CODE:
            data["error_code"] = _uint(raw[:4])
        elif key == CHAR_LED_INTENSITY:
            data["led_intensity"] = raw[0]

    async def _async_update_data(self) -> dict[str, Any]:
        async with self._lock:
            try:
                await self._connect()
                data: dict[str, Any] = dict(self.data or {})
                for key in (
                    CHAR_BATTERY_VOLTAGE,
                    CHAR_CURRENT_OUTPUT,
                    CHAR_STATE_OF_CHARGE,
                    CHAR_CHARGE_STATE,
                    CHAR_PROGRAM_ID,
                    CHAR_REMAINING_TIME,
                    CHAR_INTERNAL_TEMPERATURE,
                    CHAR_AMBIENT_TEMPERATURE,
                    CHAR_DETECTED_BATTERY_TYPE,
                    CHAR_ESTIMATED_CAPACITY,
                    CHAR_CHARGE_TIME,
                    CHAR_ENERGY_CHARGED,
                    CHAR_TOTAL_CHARGE_TIME,
                    CHAR_TOTAL_CHARGED,
                    CHAR_CHARGE_STEP,
                    CHAR_ERROR_CODE,
                    CHAR_LED_INTENSITY,
                ):
                    if (raw := await self._read_optional(key)) is not None:
                        self._decode(key, raw, data)
                voltage = data.get("battery_voltage")
                current = data.get("charging_current")
                data["charging_power"] = (
                    round(voltage * current, 1) if voltage is not None and current is not None else None
                )
                return data
            except NotPairedError as err:
                raise UpdateFailed(
                    "The CS ONE is not paired with Home Assistant. Disconnect the battery, "
                    "power-cycle the charger and wait for the next update "
                    f"({err})"
                ) from err
            except (TimeoutError, BleakError) as err:
                await self._disconnect()
                raise UpdateFailed(f"Communication with the CS ONE failed: {err!r}") from err

    async def async_dump_raw(self) -> dict[str, str]:
        """Read every readable characteristic and return the raw hex values."""
        out: dict[str, str] = {}
        async with self._lock:
            await self._connect()
            for (service, uuid), char in sorted(self._chars.items(), key=lambda i: i[1].handle):
                if "read" not in char.properties:
                    continue
                name = f"{service[-5:]}/{uuid[4:8]} h{char.handle}"
                try:
                    out[name] = (await self._read((service, uuid))).hex()
                except (TimeoutError, BleakError) as err:
                    out[name] = f"error: {err!r}"
        return out

    # ------------------------------------------------------------------ commands

    async def async_wake_up(self) -> None:
        """Press the app's WAKE UP button (for deeply discharged batteries)."""
        async with self._lock:
            client = await self._connect()
            await client.write_gatt_char(self._char(CHAR_WAKEUP_BUTTON), b"\x01", response=True)
        await self.async_request_refresh()
