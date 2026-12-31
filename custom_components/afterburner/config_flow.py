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
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .const import (
    CONF_DEVICE_ID,
    CONF_UNIT_SYSTEM,
    DEFAULT_DEVICE_ID,
    DEFAULT_UNIT_SYSTEM,
    DOMAIN,
    UNIT_SYSTEM_IMPERIAL,
    UNIT_SYSTEM_METRIC,
)

_DEVICE_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{3,64}$")


def _unit_selector() -> SelectSelector:
    """Build the metric/imperial selector for config and options forms."""
    return SelectSelector(
        SelectSelectorConfig(
            options=[
                SelectOptionDict(value=UNIT_SYSTEM_METRIC, label="metric"),
                SelectOptionDict(value=UNIT_SYSTEM_IMPERIAL, label="imperial"),
            ],
            mode=SelectSelectorMode.DROPDOWN,
            translation_key=CONF_UNIT_SYSTEM,
        )
    )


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
            unit_system = user_input.get(CONF_UNIT_SYSTEM, DEFAULT_UNIT_SYSTEM)

            if not _DEVICE_ID_PATTERN.match(device_id):
                errors[CONF_DEVICE_ID] = "invalid_device_id"
            else:
                await self.async_set_unique_id(device_id.lower())
                self._abort_if_unique_id_configured()

                return self.async_create_entry(
                    title=f"Afterburner ({device_id})",
                    data={
                        CONF_DEVICE_ID: device_id,
                        CONF_UNIT_SYSTEM: unit_system,
                    },
                )

        default_id = (
            user_input[CONF_DEVICE_ID]
            if user_input is not None and CONF_DEVICE_ID in user_input
            else DEFAULT_DEVICE_ID
        )
        default_units = (
            user_input.get(CONF_UNIT_SYSTEM, DEFAULT_UNIT_SYSTEM)
            if user_input is not None
            else DEFAULT_UNIT_SYSTEM
        )

        data_schema = vol.Schema(
            {
                vol.Required(CONF_DEVICE_ID, default=default_id): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.TEXT)
                ),
                vol.Required(CONF_UNIT_SYSTEM, default=default_units): _unit_selector(),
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
        """Manage the options where the user can update device_id and units."""
        errors: dict[str, str] = {}

        current_device_id: str = self.config_entry.options.get(
            CONF_DEVICE_ID,
            self.config_entry.data[CONF_DEVICE_ID],
        )
        current_unit_system: str = self.config_entry.options.get(
            CONF_UNIT_SYSTEM,
            self.config_entry.data.get(CONF_UNIT_SYSTEM, DEFAULT_UNIT_SYSTEM),
        )

        if user_input is not None:
            device_id = user_input[CONF_DEVICE_ID].strip()
            unit_system = user_input.get(CONF_UNIT_SYSTEM, current_unit_system)

            if not _DEVICE_ID_PATTERN.match(device_id):
                errors[CONF_DEVICE_ID] = "invalid_device_id"
            else:
                candidate = device_id.lower()
                current_candidate = current_device_id.strip().lower()
                duplicate = any(
                    entry.entry_id != self.config_entry.entry_id
                    and str(
                        entry.options.get(
                            CONF_DEVICE_ID,
                            entry.data.get(CONF_DEVICE_ID, ""),
                        )
                    )
                    .strip()
                    .lower()
                    == candidate
                    for entry in self.hass.config_entries.async_entries(DOMAIN)
                ) or (
                    candidate != current_candidate
                    and any(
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
                )
                if duplicate:
                    errors[CONF_DEVICE_ID] = "already_configured"
                else:
                    return self.async_create_entry(
                        title="",
                        data={
                            CONF_DEVICE_ID: device_id,
                            CONF_UNIT_SYSTEM: unit_system,
                        },
                    )

        default_id = (
            user_input[CONF_DEVICE_ID]
            if user_input is not None and CONF_DEVICE_ID in user_input
            else current_device_id
        )
        default_units = (
            user_input.get(CONF_UNIT_SYSTEM, current_unit_system)
            if user_input is not None
            else current_unit_system
        )

        data_schema = vol.Schema(
            {
                vol.Required(CONF_DEVICE_ID, default=default_id): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.TEXT)
                ),
                vol.Required(CONF_UNIT_SYSTEM, default=default_units): _unit_selector(),
            }
        )

        return self.async_show_form(
            step_id="init",
            data_schema=data_schema,
            errors=errors,
        )
