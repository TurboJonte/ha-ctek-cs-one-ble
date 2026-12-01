"""Minimal BlueZ pairing agent used while exploring the CS ONE pairing procedure.

Home Assistant's BlueZ setup has no pairing agent, so any pairing that needs a
confirmation or passkey is rejected. This agent registers itself as the default
agent, accepts confirmation requests and logs which pairing method the peer uses.
"""
import logging

from dbus_fast import BusType
from dbus_fast.aio import MessageBus
from dbus_fast.service import ServiceInterface, method

_LOGGER = logging.getLogger(__name__)

AGENT_PATH = "/se/ctek/csone/agent"


class _Agent(ServiceInterface):
    def __init__(self) -> None:
        super().__init__("org.bluez.Agent1")

    @method()
    def Release(self) -> None:  # noqa: N802
        _LOGGER.debug("AGENT Release")

    @method()
    def RequestPinCode(self, device: "o") -> "s":  # noqa: F821,N802
        _LOGGER.debug("AGENT RequestPinCode %s", device)
        return "000000"

    @method()
    def DisplayPinCode(self, device: "o", pincode: "s") -> None:  # noqa: F821,N802
        _LOGGER.debug("AGENT DisplayPinCode %s %s", device, pincode)

    @method()
    def RequestPasskey(self, device: "o") -> "u":  # noqa: F821,N802
        _LOGGER.debug("AGENT RequestPasskey %s (we do not know it, answering 0)", device)
        return 0

    @method()
    def DisplayPasskey(self, device: "o", passkey: "u", entered: "q") -> None:  # noqa: F821,N802
        _LOGGER.debug("AGENT DisplayPasskey %s %06d entered=%s", device, passkey, entered)

    @method()
    def RequestConfirmation(self, device: "o", passkey: "u") -> None:  # noqa: F821,N802
        _LOGGER.debug("AGENT RequestConfirmation %s %06d -> accepting", device, passkey)

    @method()
    def RequestAuthorization(self, device: "o") -> None:  # noqa: F821,N802
        _LOGGER.debug("AGENT RequestAuthorization %s -> accepting", device)

    @method()
    def AuthorizeService(self, device: "o", uuid: "s") -> None:  # noqa: F821,N802
        _LOGGER.debug("AGENT AuthorizeService %s %s", device, uuid)

    @method()
    def Cancel(self) -> None:  # noqa: N802
        _LOGGER.debug("AGENT Cancel")


class PairingAgent:
    """Context manager that registers the agent for the duration of a pairing."""

    def __init__(self, capability: str = "KeyboardDisplay") -> None:
        self._capability = capability
        self._bus: MessageBus | None = None
        self._manager = None

    async def __aenter__(self) -> "PairingAgent":
        self._bus = await MessageBus(bus_type=BusType.SYSTEM).connect()
        self._bus.export(AGENT_PATH, _Agent())
        introspection = await self._bus.introspect("org.bluez", "/org/bluez")
        obj = self._bus.get_proxy_object("org.bluez", "/org/bluez", introspection)
        self._manager = obj.get_interface("org.bluez.AgentManager1")
        await self._manager.call_register_agent(AGENT_PATH, self._capability)
        await self._manager.call_request_default_agent(AGENT_PATH)
        _LOGGER.debug("AGENT registered with capability %s", self._capability)
        return self

    async def __aexit__(self, *exc) -> None:
        try:
            if self._manager is not None:
                await self._manager.call_unregister_agent(AGENT_PATH)
                _LOGGER.debug("AGENT unregistered")
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("AGENT unregister failed: %r", err)
        finally:
            if self._bus is not None:
                self._bus.disconnect()
