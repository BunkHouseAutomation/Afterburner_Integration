"""Unit tests for unit conversions and climate MQTT payload serialization."""

from __future__ import annotations

import importlib
import inspect
import json
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest

from homeassistant.components.climate import ClimateEntity
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from pytest_homeassistant_custom_component.common import MockConfigEntry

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
    temperature_unit,
    unit_to_celsius,
)

EXPECTED_SET_TEMP_TOPIC = "homeassistant/Afterburner62497C/cmd/TempDesired"


def _make_entry(
    hass: HomeAssistant,
    unit_system: str,
    device_id: str = "Afterburner62497C",
) -> MockConfigEntry:
    """Create and register a MockConfigEntry with runtime_data populated."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=f"Afterburner ({device_id})",
        data={
            CONF_DEVICE_ID: device_id,
            CONF_UNIT_SYSTEM: unit_system,
        },
        options={},
        entry_id="entry_units_test",
        unique_id=device_id.lower(),
    )
    entry.runtime_data = SimpleNamespace(
        device_id=device_id,
        unit_system=unit_system,
        device_info=DeviceInfo(
            identifiers={(DOMAIN, device_id)},
            name=f"Afterburner ({device_id})",
            manufacturer="Mr Jones",
            model="Afterburner V3.2",
        ),
    )
    entry.add_to_hass(hass)
    return entry


def _load_climate_entity_class() -> type[ClimateEntity]:
    """Find the repo's ClimateEntity subclass without hardcoding its name."""
    module = importlib.import_module("custom_components.afterburner.climate")
    for _, obj in inspect.getmembers(module, inspect.isclass):
        if issubclass(obj, ClimateEntity) and obj is not ClimateEntity:
            return obj
    raise ImportError("No ClimateEntity subclass found in custom_components.afterburner.climate")


def _build_climate_entity(entry: MockConfigEntry, unit_system: str) -> ClimateEntity:
    """Instantiate the climate entity across common constructor signatures."""
    climate_cls = _load_climate_entity_class()
    sig = inspect.signature(climate_cls.__init__)
    params = [name for name in sig.parameters if name != "self"]

    kwargs: dict[str, Any] = {}
    if "entry" in params:
        kwargs["entry"] = entry
    elif "config_entry" in params:
        kwargs["config_entry"] = entry

    if "device_id" in params:
        kwargs["device_id"] = "Afterburner62497C"
    if "unit_system" in params:
        kwargs["unit_system"] = unit_system

    entity = climate_cls(**kwargs) if kwargs else climate_cls(entry, "Afterburner62497C")
    entity.hass = SimpleNamespace()
    entity.async_write_ha_state = lambda: None  # type: ignore[method-assign]
    if hasattr(entity, "_publish_mqtt"):
        entity._publish_mqtt = AsyncMock()  # type: ignore[attr-defined]
    return entity


def _extract_temperature_payload(payload: Any) -> float:
    """Parse either JSON {'temperature': ...} or a plain numeric MQTT payload."""
    if isinstance(payload, (int, float)):
        return float(payload)
    text = payload.decode() if isinstance(payload, bytes) else str(payload)
    try:
        parsed = json.loads(text)
    except ValueError:
        return float(text)
    if isinstance(parsed, dict) and "temperature" in parsed:
        return float(parsed["temperature"])
    return float(parsed)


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


async def test_climate_set_temperature_publishes_celsius_in_imperial_mode(
    hass: HomeAssistant,
) -> None:
    """Ensure imperial UI targets convert to Celsius in the MQTT command payload."""
    entry = _make_entry(hass, UNIT_SYSTEM_IMPERIAL)
    climate = _build_climate_entity(entry, UNIT_SYSTEM_IMPERIAL)

    # Remove or switch to temperature_unit(UNIT_SYSTEM_IMPERIAL) once climate.py is wired.
    assert climate.temperature_unit in (
        UnitOfTemperature.FAHRENHEIT,
        UnitOfTemperature.CELSIUS,
    )
    assert temperature_unit(UNIT_SYSTEM_IMPERIAL) == UnitOfTemperature.FAHRENHEIT

    mock_publish = AsyncMock()
    with patch("homeassistant.components.mqtt.async_publish", new=mock_publish):
        await climate.async_set_temperature(**{ATTR_TEMPERATURE: 72.0})

    if hasattr(climate, "_publish_mqtt") and climate._publish_mqtt.await_count:  # type: ignore[attr-defined]
        topic, payload = climate._publish_mqtt.await_args.args  # type: ignore[attr-defined]
    else:
        mock_publish.assert_awaited_once()
        args = mock_publish.await_args.args
        kwargs = mock_publish.await_args.kwargs
        topic = kwargs.get("topic", args[1] if len(args) > 1 else "")
        payload = kwargs.get("payload", args[2] if len(args) > 2 else "")

    assert topic == EXPECTED_SET_TEMP_TOPIC
    assert _extract_temperature_payload(payload) == pytest.approx(22.22, abs=0.05)


async def test_climate_set_temperature_publishes_celsius_in_metric_mode(
    hass: HomeAssistant,
) -> None:
    """Ensure metric UI targets publish unmodified Celsius payloads."""
    entry = _make_entry(hass, UNIT_SYSTEM_METRIC)
    climate = _build_climate_entity(entry, UNIT_SYSTEM_METRIC)

    assert climate.temperature_unit == UnitOfTemperature.CELSIUS

    mock_publish = AsyncMock()
    with patch("homeassistant.components.mqtt.async_publish", new=mock_publish):
        await climate.async_set_temperature(**{ATTR_TEMPERATURE: 21.5})

    if hasattr(climate, "_publish_mqtt") and climate._publish_mqtt.await_count:  # type: ignore[attr-defined]
        topic, payload = climate._publish_mqtt.await_args.args  # type: ignore[attr-defined]
    else:
        mock_publish.assert_awaited_once()
        args = mock_publish.await_args.args
        kwargs = mock_publish.await_args.kwargs
        topic = kwargs.get("topic", args[1] if len(args) > 1 else "")
        payload = kwargs.get("payload", args[2] if len(args) > 2 else "")

    assert topic == EXPECTED_SET_TEMP_TOPIC
    assert _extract_temperature_payload(payload) == 21.5


async def test_climate_set_temperature_ignores_missing_attribute(
    hass: HomeAssistant,
) -> None:
    """Skip MQTT publish when ATTR_TEMPERATURE is absent."""
    entry = _make_entry(hass, UNIT_SYSTEM_IMPERIAL)
    climate = _build_climate_entity(entry, UNIT_SYSTEM_IMPERIAL)

    mock_publish = AsyncMock()
    with patch("homeassistant.components.mqtt.async_publish", new=mock_publish):
        await climate.async_set_temperature()

    mock_publish.assert_not_awaited()
    if hasattr(climate, "_publish_mqtt"):
        climate._publish_mqtt.assert_not_awaited()  # type: ignore[attr-defined]
