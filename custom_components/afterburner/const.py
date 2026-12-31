"""Constants for the Afterburner Diesel Heater Controller integration."""

from __future__ import annotations

from homeassistant.const import Platform

DOMAIN = "afterburner"
CONF_DEVICE_ID = "device_id"
DEFAULT_DEVICE_ID = "Afterburner62497C"

PLATFORMS: list[Platform] = [
    Platform.BUTTON,
    Platform.CLIMATE,
    Platform.NUMBER,
    Platform.SENSOR,
    Platform.SWITCH,
]
