"""Tests for the Afterburner config and options flows."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.afterburner.const import (
    CONF_DEVICE_ID,
    CONF_UNIT_SYSTEM,
    DOMAIN,
    UNIT_SYSTEM_IMPERIAL,
    UNIT_SYSTEM_METRIC,
)


@pytest.mark.parametrize(
    "bad_id",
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
    hass: HomeAssistant, bad_id: str
) -> None:
    """Reject invalid device_id values in the options flow."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Afterburner (Afterburner62497C)",
        data={
            CONF_DEVICE_ID: "Afterburner62497C",
            CONF_UNIT_SYSTEM: UNIT_SYSTEM_METRIC,
        },
        options={},
        entry_id="entry_1",
        unique_id="afterburner62497c",
    )
    entry.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] == FlowResultType.FORM

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        user_input={
            CONF_DEVICE_ID: bad_id,
            CONF_UNIT_SYSTEM: UNIT_SYSTEM_METRIC,
        },
    )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {CONF_DEVICE_ID: "invalid_device_id"}


async def test_options_flow_rejects_duplicate_device_id_case_insensitive(
    hass: HomeAssistant,
) -> None:
    """Prevent saving a device_id that collides case-insensitively with another entry."""
    entry_1 = MockConfigEntry(
        domain=DOMAIN,
        title="Afterburner (Afterburner62497C)",
        data={CONF_DEVICE_ID: "Afterburner62497C"},
        options={},
        entry_id="entry_1",
        unique_id="afterburner62497c",
    )
    entry_2 = MockConfigEntry(
        domain=DOMAIN,
        title="Afterburner (HeaterBunk)",
        data={CONF_DEVICE_ID: "HeaterBunk"},
        options={},
        entry_id="entry_2",
        unique_id="heaterbunk",
    )
    entry_1.add_to_hass(hass)
    entry_2.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(entry_1.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        user_input={
            CONF_DEVICE_ID: "HEATERBUNK",
            CONF_UNIT_SYSTEM: UNIT_SYSTEM_METRIC,
        },
    )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {CONF_DEVICE_ID: "already_configured"}


async def test_options_flow_rejects_duplicate_against_other_entry_options(
    hass: HomeAssistant,
) -> None:
    """Prevent colliding with another entry's overridden device_id in options."""
    entry_1 = MockConfigEntry(
        domain=DOMAIN,
        title="Afterburner (Afterburner62497C)",
        data={CONF_DEVICE_ID: "Afterburner62497C"},
        options={},
        entry_id="entry_1",
        unique_id="afterburner62497c",
    )
    entry_2 = MockConfigEntry(
        domain=DOMAIN,
        title="Afterburner (HeaterBunk)",
        data={CONF_DEVICE_ID: "HeaterBunk"},
        options={CONF_DEVICE_ID: "BunkHouseHeater"},
        entry_id="entry_2",
        unique_id="heaterbunk",
    )
    entry_1.add_to_hass(hass)
    entry_2.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(entry_1.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        user_input={
            CONF_DEVICE_ID: "bunkhouseheater",
            CONF_UNIT_SYSTEM: UNIT_SYSTEM_METRIC,
        },
    )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {CONF_DEVICE_ID: "already_configured"}


async def test_options_flow_updates_entry_and_triggers_reload(
    hass: HomeAssistant,
) -> None:
    """Save unit_system and device_id once so reload runs with await_count == 1."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Afterburner (Afterburner62497C)",
        data={
            CONF_DEVICE_ID: "Afterburner62497C",
            CONF_UNIT_SYSTEM: UNIT_SYSTEM_METRIC,
        },
        options={},
        entry_id="entry_1",
        unique_id="afterburner62497c",
    )
    entry.add_to_hass(hass)

    mock_reload = AsyncMock(return_value=True)
    with (
        patch.object(hass.config_entries, "async_reload", mock_reload),
        patch(
            "homeassistant.components.mqtt.async_subscribe",
            return_value=lambda: None,
        ),
        patch(
            "homeassistant.components.mqtt.async_publish",
            new=AsyncMock(),
        ),
    ):
        entry.async_on_unload(entry.add_update_listener(mock_reload))
        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            user_input={
                CONF_DEVICE_ID: "Afterburner62497C",
                CONF_UNIT_SYSTEM: UNIT_SYSTEM_IMPERIAL,
            },
        )
        await hass.async_block_till_done()

    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_UNIT_SYSTEM] == UNIT_SYSTEM_IMPERIAL
    assert mock_reload.await_count == 1
