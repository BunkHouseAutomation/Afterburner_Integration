"""Config flow for the Afterburner Diesel Heater Controller custom integration."""

from __future__ import annotations

import re
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from .const import CONF_DEVICE_ID, DEFAULT_DEVICE_ID, DOMAIN

_DEVICE_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{3,64}$")


class AfterburnerConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Afterburner Diesel Heater Controller."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Create the options flow for this config entry."""
        return AfterburnerOptionsFlowHandler()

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


class AfterburnerOptionsFlowHandler(OptionsFlow):
    """Handle options for Afterburner Diesel Heater Controller."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the options where the user can update device_id."""
        errors: dict[str, str] = {}

        current_device_id: str = self.config_entry.options.get(
            CONF_DEVICE_ID,
            self.config_entry.data[CONF_DEVICE_ID],
        )

        if user_input is not None:
            device_id = user_input[CONF_DEVICE_ID].strip()

            if not _DEVICE_ID_PATTERN.match(device_id):
                errors[CONF_DEVICE_ID] = "invalid_device_id"
            else:
                candidate = device_id.lower()
                # A device ID may be present in both entry data and options. Options
                # are the effective value after a change, so inspect options first
                # and fall back to the original data only for entries not yet changed.
                duplicate = any(
                    str(
                        entry.options.get(
                            CONF_DEVICE_ID,
                            entry.data.get(CONF_DEVICE_ID, ""),
                        )
                    )
                    .strip()
                    .lower()
                    == candidate
                    for entry in self.hass.config_entries.async_entries(DOMAIN)
                )
                if duplicate:
                    errors[CONF_DEVICE_ID] = "already_configured"
                else:
                    self.hass.config_entries.async_update_entry(
                        self.config_entry,
                        title=f"Afterburner ({device_id})",
                        data={**self.config_entry.data, CONF_DEVICE_ID: device_id},
                    )
                    return self.async_create_entry(
                        title="",
                        data={CONF_DEVICE_ID: device_id},
                    )

        default_id = (
            user_input[CONF_DEVICE_ID]
            if user_input is not None and CONF_DEVICE_ID in user_input
            else current_device_id
        )

        data_schema = vol.Schema(
            {
                vol.Required(CONF_DEVICE_ID, default=default_id): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.TEXT)
                )
            }
        )

        return self.async_show_form(
            step_id="init",
            data_schema=data_schema,
            errors=errors,
        )