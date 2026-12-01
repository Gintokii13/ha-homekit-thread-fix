"""Runtime patch for aiohomekit's CoAP (HomeKit over Thread) pairing.

Problem
-------
Right after a successful pair-setup, Home Assistant reads the accessory
database over CoAP. At the same moment the accessory re-announces itself via
mDNS (its status flag changes from "unpaired" to "paired"). aiohomekit hands
that announcement to the brand-new pairing object, whose ``description`` is
still ``None``. ``ZeroconfPairing._async_description_update`` treats this as
"device rediscovered" and calls ``_async_endpoint_changed``, which for CoAP
calls ``reconnect_soon()`` and shuts down the CoAP context. The in-flight read
then fails with ``aiocoap.error.LibraryShutdown``, the config flow aborts, and
the accessory is left paired to a controller that Home Assistant never saved
("This accessory is already paired with another device").

Fix
---
Only reconnect when the endpoint really changed: if the address the
connection is already using is still among the addresses the accessory
announces (and the port is unchanged), keep the session.
"""

from __future__ import annotations

import logging
from typing import Any

_LOGGER = logging.getLogger(__name__)

_ORIGINAL: Any = None
_PATCHED_ATTR = "_homekit_thread_fix_patched"


def _split_address(address: str) -> tuple[str, int]:
    """Split '[host]:port' into ('host', port)."""
    host, _, port = address.rpartition(":")
    return host.strip("[]"), int(port)


def apply() -> bool:
    """Patch CoAPPairing._async_endpoint_changed. Returns True if active."""
    global _ORIGINAL  # noqa: PLW0603

    try:
        from aiohomekit.controller.coap.pairing import CoAPPairing
    except ImportError:  # pragma: no cover - aiohomekit layout changed
        _LOGGER.error("aiohomekit CoAP pairing module not found; fix not applied")
        return False

    if getattr(CoAPPairing, _PATCHED_ATTR, False):
        return True

    original = getattr(CoAPPairing, "_async_endpoint_changed", None)
    if original is None:
        _LOGGER.error("CoAPPairing._async_endpoint_changed not found; fix not applied")
        return False

    def _async_endpoint_changed(self) -> None:
        description = self.description
        if description is None:
            return
        try:
            host, port = _split_address(self.connection.address)
        except (AttributeError, ValueError):
            original(self)
            return

        announced = set(getattr(description, "addresses", None) or [])
        announced.add(description.address)
        if port == description.port and host in announced:
            _LOGGER.debug(
                "%s: endpoint unchanged (%s); keeping CoAP session",
                getattr(self, "id", "?"),
                self.connection.address,
            )
            return

        _LOGGER.debug(
            "%s: endpoint changed from %s to [%s]:%s; reconnecting",
            getattr(self, "id", "?"),
            self.connection.address,
            description.address,
            description.port,
        )
        original(self)

    _ORIGINAL = original
    CoAPPairing._async_endpoint_changed = _async_endpoint_changed
    setattr(CoAPPairing, _PATCHED_ATTR, True)
    _LOGGER.info("HomeKit-over-Thread pairing fix applied")
    return True


def remove() -> None:
    """Restore the original method."""
    global _ORIGINAL  # noqa: PLW0603

    if _ORIGINAL is None:
        return
    from aiohomekit.controller.coap.pairing import CoAPPairing

    CoAPPairing._async_endpoint_changed = _ORIGINAL
    setattr(CoAPPairing, _PATCHED_ATTR, False)
    _ORIGINAL = None
    _LOGGER.info("HomeKit-over-Thread pairing fix removed")
