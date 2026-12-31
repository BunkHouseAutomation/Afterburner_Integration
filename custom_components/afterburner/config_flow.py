"""Config flow for the Afterburner Diesel Heater Controller custom integration."""

from __future__ import annotations

import re
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from .const import CONF_DEVICE_ID, DEFAULT_DEVICE_ID, DOMAIN

_DEVICE_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{3,64}$")


class AfterburnerConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Afterburner Diesel Heater Controller."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step where the user provides the device ID."""
        errors: dict[str, str] = {}

        if user_input is not None:
            device_id = user_input[CONF_DEVICE_ID].strip()

            if not _DEVICE_ID_PATTERN.match(device_id):
                errors[CONF_DEVICE_ID] = "invalid_device_id"
            else:
                await self.async_set_unique_id(device_id.lower())
                self._abort_if_unique_id_configured()

                return self.async_create_entry(
                    title=f"Afterburner ({device_id})",
                    data={CONF_DEVICE_ID: device_id},
                )

        default_id = (
            user_input[CONF_DEVICE_ID]
            if user_input is not None and CONF_DEVICE_ID in user_input
            else DEFAULT_DEVICE_ID
        )

        data_schema = vol.Schema(
            {
                vol.Required(CONF_DEVICE_ID, default=default_id): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.TEXT)
                )
            }
        )

        return self.async_show_form(
            step_id="user",
            data_schema=data_schema,
            errors=errors,
        )
