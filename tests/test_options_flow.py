"""Tests for AfterburnerOptionsFlowHandler."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.afterburner.const import CONF_DEVICE_ID, DOMAIN


@pytest.mark.parametrize(
    "invalid_id",
    [
        "",
        "   ",
        "ab",
        "Afterburner 62497C",
        "Afterburner/62497C",
        "Afterburner#1",
        "a" * 65,
    ],
)
async def test_options_flow_rejects_invalid_device_id(
    hass: HomeAssistant, invalid_id: str
) -> None:
    """Invalid device_id values should re-display the form with an error."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Afterburner (Afterburner62497C)",
        data={CONF_DEVICE_ID: "Afterburner62497C"},
        unique_id="afterburner62497c",
    )
    entry.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "init"

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        user_input={CONF_DEVICE_ID: invalid_id},
    )

    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "init"
    assert result["errors"] == {CONF_DEVICE_ID: "invalid_device_id"}
    assert entry.data[CONF_DEVICE_ID] == "Afterburner62497C"


async def test_options_flow_rejects_duplicate_device_id_case_insensitive(
    hass: HomeAssistant,
) -> None:
    """Another entry using the same device_id (even different case) is rejected."""
    first_entry = MockConfigEntry(
        domain=DOMAIN,
        title="Afterburner (Afterburner62497C)",
        data={CONF_DEVICE_ID: "Afterburner62497C"},
        unique_id="afterburner62497c",
    )
    second_entry = MockConfigEntry(
        domain=DOMAIN,
        title="Afterburner (BunkhouseHeater01)",
        data={CONF_DEVICE_ID: "BunkhouseHeater01"},
        unique_id="bunkhouseheater01",
    )
    first_entry.add_to_hass(hass)
    second_entry.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(second_entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        user_input={CONF_DEVICE_ID: "  afterburner62497c  "},
    )

    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "init"
    assert result["errors"] == {CONF_DEVICE_ID: "already_configured"}


async def test_options_flow_rejects_duplicate_against_other_entry_options(
    hass: HomeAssistant,
) -> None:
    """Duplicate detection should respect options overrides on other entries."""
    first_entry = MockConfigEntry(
        domain=DOMAIN,
        title="Afterburner (ShopHeater99)",
        data={CONF_DEVICE_ID: "InitialID01"},
        options={CONF_DEVICE_ID: "ShopHeater99"},
        unique_id="initialid01",
    )
    second_entry = MockConfigEntry(
        domain=DOMAIN,
        title="Afterburner (BunkhouseHeater01)",
        data={CONF_DEVICE_ID: "BunkhouseHeater01"},
        unique_id="bunkhouseheater01",
    )
    first_entry.add_to_hass(hass)
    second_entry.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(second_entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        user_input={CONF_DEVICE_ID: "SHOPHEATER99"},
    )

    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {CONF_DEVICE_ID: "already_configured"}


async def test_options_flow_updates_entry_and_triggers_reload(
    hass: HomeAssistant,
) -> None:
    """Updating device_id trims input, syncs title/data/options, and reloads."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Afterburner (Afterburner62497C)",
        data={CONF_DEVICE_ID: "Afterburner62497C"},
        unique_id="afterburner62497c",
    )
    entry.add_to_hass(hass)

    with (
        patch(
            "homeassistant.components.mqtt.async_wait_for_mqtt_client",
            return_value=True,
        ),
        patch(
            "homeassistant.config_entries.ConfigEntries.async_forward_entry_setups",
            new=AsyncMock(return_value=True),
        ) as mock_setup,
        patch(
            "homeassistant.config_entries.ConfigEntries.async_unload_platforms",
            new=AsyncMock(return_value=True),
        ) as mock_unload,
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_tasks()
        assert entry.state is ConfigEntryState.LOADED
        assert mock_setup.await_count == 1

        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            user_input={CONF_DEVICE_ID: "  Afterburner99AA  "},
        )
        await hass.async_block_tasks()

        assert result["type"] == FlowResultType.CREATE_ENTRY
        assert entry.title == "Afterburner (Afterburner99AA)"
        assert entry.data[CONF_DEVICE_ID] == "Afterburner99AA"
        assert entry.options[CONF_DEVICE_ID] == "Afterburner99AA"
        assert entry.runtime_data.device_id == "Afterburner99AA"
        assert mock_unload.await_count == 1
        assert mock_setup.await_count == 2
