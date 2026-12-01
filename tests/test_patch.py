"""Tests for the CoAP endpoint patch (no Home Assistant needed)."""

import asyncio
import importlib.util
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest
from aiohomekit.controller.coap.pairing import CoAPPairing
from aiohomekit.model.categories import Categories
from aiohomekit.model.feature_flags import FeatureFlags
from aiohomekit.model.status_flags import StatusFlags
from aiohomekit.zeroconf import HomeKitService

_PATCH_FILE = (
    Path(__file__).parents[1] / "custom_components" / "homekit_thread_fix" / "patch.py"
)
_spec = importlib.util.spec_from_file_location("homekit_thread_fix_patch", _PATCH_FILE)
patch = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(patch)

PAIRED = "fd00::1"
OTHER = "fd00::2"
PORT = 5683


def _description(address, addresses=None, port=PORT):
    return HomeKitService(
        name="Thread Accessory",
        id="00:11:22:33:44:55",
        model="Model",
        feature_flags=FeatureFlags(0),
        status_flags=StatusFlags(0),
        config_num=2,
        state_num=1,
        category=Categories.AIR_PURIFIER,
        protocol_version="1.1",
        type="_hap._udp.local.",
        address=address,
        addresses=addresses or [address],
        port=port,
    )


def _pairing():
    controller = MagicMock()
    controller._char_cache.get_map.return_value = None
    pairing = CoAPPairing(
        controller,
        {
            "AccessoryPairingID": "00:11:22:33:44:55",
            "AccessoryIP": PAIRED,
            "AccessoryPort": PORT,
            "Connection": "CoAP",
        },
    )
    pairing.connection.reconnect_soon = AsyncMock()
    pairing._process_config_changed = AsyncMock()
    return pairing


async def _reconnects(description):
    pairing = _pairing()
    pairing._async_description_update(description)
    await asyncio.sleep(0)
    return pairing.connection.reconnect_soon.await_count


@pytest.fixture
def patched():
    assert patch.apply()
    yield
    patch.remove()


async def test_unpatched_reproduces_the_bug():
    """Without the fix the first announcement after pairing drops the session."""
    assert await _reconnects(_description(PAIRED)) == 1


@pytest.mark.usefixtures("patched")
async def test_first_announcement_keeps_session():
    assert await _reconnects(_description(PAIRED)) == 0


@pytest.mark.usefixtures("patched")
async def test_session_address_still_announced_keeps_session():
    assert await _reconnects(_description(OTHER, [OTHER, PAIRED])) == 0


@pytest.mark.usefixtures("patched")
async def test_real_address_change_reconnects():
    assert await _reconnects(_description(OTHER)) == 1


@pytest.mark.usefixtures("patched")
async def test_port_change_reconnects():
    assert await _reconnects(_description(PAIRED, port=PORT + 1)) == 1


async def test_remove_restores_original():
    assert patch.apply()
    patch.remove()
    assert await _reconnects(_description(PAIRED)) == 1
