"""Config flow for HomeKit Thread Pairing Fix."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from . import DOMAIN


class HomeKitThreadFixConfigFlow(ConfigFlow, domain=DOMAIN):
    """Single-step flow: nothing to configure."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title="HomeKit Thread Pairing Fix", data={})
        return self.async_show_form(step_id="user")
