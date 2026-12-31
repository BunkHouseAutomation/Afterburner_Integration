"""Unit system resolution and conversion helpers for Afterburner."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTemperature, UnitOfVolume

from .const import (
    CONF_UNIT_SYSTEM,
    DEFAULT_UNIT_SYSTEM,
    UNIT_SYSTEM_IMPERIAL,
    UNIT_SYSTEM_METRIC,
)


def get_unit_system(entry: ConfigEntry) -> str:
    """Return the active unit system for a config entry."""
    value = entry.options.get(
        CONF_UNIT_SYSTEM,
        entry.data.get(CONF_UNIT_SYSTEM, DEFAULT_UNIT_SYSTEM),
    )
    if value in (UNIT_SYSTEM_METRIC, UNIT_SYSTEM_IMPERIAL):
        return str(value)
    return DEFAULT_UNIT_SYSTEM


def is_imperial(unit_system: str) -> bool:
    """Return True when imperial unit conversions are active."""
    return unit_system == UNIT_SYSTEM_IMPERIAL


def temperature_unit(unit_system: str) -> UnitOfTemperature:
    """Return the Home Assistant temperature unit for the entry."""
    return (
        UnitOfTemperature.FAHRENHEIT
        if is_imperial(unit_system)
        else UnitOfTemperature.CELSIUS
    )


def volume_unit(unit_system: str) -> UnitOfVolume:
    """Return the Home Assistant volume unit for fuel totals."""
    return (
        UnitOfVolume.FLUID_OUNCES
        if is_imperial(unit_system)
        else UnitOfVolume.MILLILITERS
    )


def flow_rate_unit(unit_system: str) -> str:
    """Return the display unit for fuel flow rates."""
    return "fl oz/hr" if is_imperial(unit_system) else "mL/hr"


def celsius_to_unit(value_c: float, unit_system: str) -> float:
    """Convert Celsius MQTT telemetry to the configured display unit."""
    if is_imperial(unit_system):
        return round((value_c * 9.0 / 5.0) + 32.0, 2)
    return value_c


def unit_to_celsius(value: float, unit_system: str) -> float:
    """Convert user target temperature back to Celsius for MQTT commands."""
    if is_imperial(unit_system):
        return round((value - 32.0) * 5.0 / 9.0, 2)
    return value


def ml_to_unit(value_ml: float, unit_system: str) -> float:
    """Convert milliliter MQTT volume telemetry to the configured unit."""
    if is_imperial(unit_system):
        # US fluid ounces (1 US fl oz = 29.5735295625 mL).
        return round(value_ml / 29.5735295625, 2)
    return value_ml
