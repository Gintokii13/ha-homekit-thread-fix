"""HomeKit Thread Pairing Fix.

Works around a race in aiohomekit that makes pairing HomeKit accessories over
Thread (CoAP) fail with ``aiocoap.error.LibraryShutdown`` and leaves the
accessory stuck as "already paired". See ``patch.py`` for details.
"""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from . import patch

DOMAIN = "homekit_thread_fix"

# Apply as early as possible: importing this package is enough.
patch.apply()


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up the fix from a config entry."""
    return patch.apply()


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload the fix and restore aiohomekit's original behaviour."""
    patch.remove()
    return True
