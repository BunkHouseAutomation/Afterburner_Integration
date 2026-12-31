"""Unit tests for unit conversions and climate MQTT payload serialization."""

from __future__ import annotations

import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature

from custom_components.afterburner.climate import AfterburnerClimate
from custom_components.afterburner.const import (
    CONF_DEVICE_ID,
    CONF_UNIT_SYSTEM,
    DOMAIN,
    UNIT_SYSTEM_IMPERIAL,
    UNIT_SYSTEM_METRIC,
)
from custom_components.afterburner.units import (
    celsius_to_unit,
    ml_to_unit,
    unit_to_celsius,
)


def _make_entry(unit_system: str, device_id: str = "Afterburner62497C") -> ConfigEntry:
    """Create a minimal ConfigEntry for unit tests."""
    return ConfigEntry(
        version=1,
        minor_version=1,
        domain=DOMAIN,
        title=f"Afterburner ({device_id})",
        data={
            CONF_DEVICE_ID: device_id,
            CONF_UNIT_SYSTEM: unit_system,
        },
        options={},
        entry_id="entry_units_test",
        source="user",
        unique_id=device_id.lower(),
        subentries_data=None,
    )


def test_celsius_to_unit_metric_and_imperial() -> None:
    """Verify Celsius pass-through in metric and F conversion in imperial."""
    assert celsius_to_unit(0.0, UNIT_SYSTEM_METRIC) == 0.0
    assert celsius_to_unit(21.5, UNIT_SYSTEM_METRIC) == 21.5

    assert celsius_to_unit(0.0, UNIT_SYSTEM_IMPERIAL) == 32.0
    assert celsius_to_unit(20.0, UNIT_SYSTEM_IMPERIAL) == 68.0
    assert celsius_to_unit(37.7778, UNIT_SYSTEM_IMPERIAL) == pytest.approx(100.0, abs=0.05)


def test_unit_to_celsius_metric_and_imperial() -> None:
    """Verify outbound target temperature conversion back to Celsius."""
    assert unit_to_celsius(22.5, UNIT_SYSTEM_METRIC) == 22.5

    assert unit_to_celsius(32.0, UNIT_SYSTEM_IMPERIAL) == 0.0
    assert unit_to_celsius(68.0, UNIT_SYSTEM_IMPERIAL) == 20.0
    assert unit_to_celsius(77.0, UNIT_SYSTEM_IMPERIAL) == 25.0


def test_ml_to_unit_metric_and_imperial() -> None:
    """Verify mL pass-through in metric and US fl oz conversion in imperial."""
    assert ml_to_unit(10000.0, UNIT_SYSTEM_METRIC) == 10000.0
    assert ml_to_unit(0.0, UNIT_SYSTEM_IMPERIAL) == 0.0
    assert ml_to_unit(29.5735295625, UNIT_SYSTEM_IMPERIAL) == 1.0
    assert ml_to_unit(10000.0, UNIT_SYSTEM_IMPERIAL) == pytest.approx(338.14, abs=0.05)


async def test_climate_set_temperature_publishes_celsius_in_imperial_mode() -> None:
    """Ensure imperial UI targets convert to Celsius in the MQTT command payload."""
    entry = _make_entry(UNIT_SYSTEM_IMPERIAL)
    climate = AfterburnerClimate(
        entry=entry,
        device_id="Afterburner62497C",
        unit_system=UNIT_SYSTEM_IMPERIAL,
    )
    climate.hass = SimpleNamespace()
    climate.async_write_ha_state = lambda: None  # type: ignore[method-assign]
    climate._publish_mqtt = AsyncMock()  # type: ignore[method-assign]

    assert climate.temperature_unit == UnitOfTemperature.FAHRENHEIT

    await climate.async_set_temperature(**{ATTR_TEMPERATURE: 72.0})

    climate._publish_mqtt.assert_awaited_once()
    topic, payload = climate._publish_mqtt.await_args.args
    assert topic == "homeassistant/Afterburner62497C/temperature/desired/set"
    assert json.loads(payload) == {"temperature": pytest.approx(22.22, abs=0.05)}
    assert climate.target_temperature == 72.0


async def test_climate_set_temperature_publishes_celsius_in_metric_mode() -> None:
    """Ensure metric UI targets publish unmodified Celsius payloads."""
    entry = _make_entry(UNIT_SYSTEM_METRIC)
    climate = AfterburnerClimate(
        entry=entry,
        device_id="Afterburner62497C",
        unit_system=UNIT_SYSTEM_METRIC,
    )
    climate.hass = SimpleNamespace()
    climate.async_write_ha_state = lambda: None  # type: ignore[method-assign]
    climate._publish_mqtt = AsyncMock()  # type: ignore[method-assign]

    assert climate.temperature_unit == UnitOfTemperature.CELSIUS

    await climate.async_set_temperature(**{ATTR_TEMPERATURE: 21.5})

    topic, payload = climate._publish_mqtt.await_args.args
    assert topic == "homeassistant/Afterburner62497C/temperature/desired/set"
    assert json.loads(payload) == {"temperature": 21.5}
    assert climate.target_temperature == 21.5


async def test_climate_set_temperature_ignores_missing_attribute() -> None:
    """Skip MQTT publish when ATTR_TEMPERATURE is absent."""
    entry = _make_entry(UNIT_SYSTEM_IMPERIAL)
    climate = AfterburnerClimate(
        entry=entry,
        device_id="Afterburner62497C",
        unit_system=UNIT_SYSTEM_IMPERIAL,
    )
    climate._publish_mqtt = AsyncMock()  # type: ignore[method-assign]

    await climate.async_set_temperature()

    climate._publish_mqtt.assert_not_awaited()
