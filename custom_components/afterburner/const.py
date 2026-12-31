"""Constants for the Afterburner Diesel Heater Controller custom integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "afterburner"

CONF_DEVICE_ID: Final = "device_id"
DEFAULT_DEVICE_ID: Final = "Afterburner62497C"

CONF_UNIT_SYSTEM: Final = "unit_system"
UNIT_SYSTEM_METRIC: Final = "metric"
UNIT_SYSTEM_IMPERIAL: Final = "imperial"
DEFAULT_UNIT_SYSTEM: Final = UNIT_SYSTEM_METRIC
UNIT_SYSTEMS: Final[tuple[str, str]] = (
    UNIT_SYSTEM_METRIC,
    UNIT_SYSTEM_IMPERIAL,
)
