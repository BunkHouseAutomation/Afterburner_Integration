"""Tests for Afterburner config entry options flow."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.afterburner.const import CONF_DEVICE_ID, DOMAIN

try:
    from homeassistant.data_entries import FlowResultType
except ImportError:  # pragma: no cover
    from homeassistant.data_entry_flow import FlowResultType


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
    hass: HomeAssistant,
    invalid_id: str,
) -> None:
    """Reject invalid device_id values in the options flow."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_DEVICE_ID: "Afterburner62497C"},
        options={CONF_DEVICE_ID: "Afterburner62497C"},
        unique_id="afterburner62497c",
    )
    entry.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] == FlowResultType.FORM

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        user_input={CONF_DEVICE_ID: invalid_id},
    )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {CONF_DEVICE_ID: "invalid_device_id"}


async def test_options_flow_rejects_duplicate_device_id_case_insensitive(
    hass: HomeAssistant,
) -> None:
    """Reject duplicate device_id values regardless of casing."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_DEVICE_ID: "Afterburner62497C"},
        options={CONF_DEVICE_ID: "Afterburner62497C"},
        unique_id="afterburner62497c",
    )
    entry.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] == FlowResultType.FORM

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        user_input={CONF_DEVICE_ID: "afterburner62497c"},
    )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {CONF_DEVICE_ID: "already_configured"}


async def test_options_flow_rejects_duplicate_against_other_entry_options(
    hass: HomeAssistant,
) -> None:
    """Reject a device_id already present in another entry's options."""
    first = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_DEVICE_ID: "Afterburner111111"},
        options={CONF_DEVICE_ID: "Afterburner222222"},
        unique_id="afterburner111111",
    )
    second = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_DEVICE_ID: "Afterburner333333"},
        options={CONF_DEVICE_ID: "Afterburner333333"},
        unique_id="afterburner333333",
    )
    first.add_to_hass(hass)
    second.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(second.entry_id)
    assert result["type"] == FlowResultType.FORM

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        user_input={CONF_DEVICE_ID: "AFTERBURNER222222"},
    )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {CONF_DEVICE_ID: "already_configured"}


async def test_options_flow_updates_entry_and_triggers_reload(
    hass: HomeAssistant,
) -> None:
    """Save valid options updates and trigger config entry reload."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Afterburner (Afterburner62497C)",
        data={CONF_DEVICE_ID: "Afterburner62497C"},
        options={CONF_DEVICE_ID: "Afterburner62497C"},
        unique_id="afterburner62497c",
    )
    entry.add_to_hass(hass)

    with (
        patch(
            "homeassistant.components.mqtt.async_wait_for_mqtt_client",
            return_value=True,
        ),
        patch(
            "homeassistant.components.mqtt.async_subscribe",
            return_value=AsyncMock(),
        ),
        patch(
            "homeassistant.components.mqtt.async_publish",
            return_value=None,
        ),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    with patch.object(
        hass.config_entries,
        "async_reload",
        new=AsyncMock(return_value=True),
    ) as mock_reload:
        result = await hass.config_entries.options.async_init(entry.entry_id)
        assert result["type"] == FlowResultType.FORM

        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            user_input={CONF_DEVICE_ID: "Afterburner999999"},
        )
        assert result["type"] == FlowResultType.CREATE_ENTRY
        assert entry.options[CONF_DEVICE_ID] == "Afterburner999999"
        await hass.async_block_till_done()

        assert mock_reload.await_count == 1
        mock_reload.assert_awaited_once_with(entry.entry_id)