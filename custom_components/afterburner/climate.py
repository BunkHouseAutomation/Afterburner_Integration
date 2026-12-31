"""Climate platform for the Afterburner Diesel Heater Controller."""

from __future__ import annotations

from homeassistant.components import mqtt
from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityFeature,
    HVACMode,
)
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import AfterburnerConfigEntry
from .entity import AfterburnerMqttEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AfterburnerConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Afterburner MQTT climate entity."""
    async_add_entities([AfterburnerClimateEntity(entry)])


class AfterburnerClimateEntity(AfterburnerMqttEntity, ClimateEntity):
    """Representation of the Afterburner heater thermostat."""

    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_hvac_modes = [HVACMode.OFF, HVACMode.HEAT]
    _attr_supported_features = ClimateEntityFeature.TARGET_TEMPERATURE
    _attr_min_temp = 45.0
    _attr_max_temp = 95.0
    _attr_target_temperature_step = 1.0

    def __init__(self, entry: AfterburnerConfigEntry) -> None:
        """Initialize the climate entity."""
        super().__init__(
            entry=entry,
            key="HeaterThermostat",
            name="Heater Thermostat",
        )
        self._attr_hvac_mode: HVACMode | None = None
        self._attr_current_temperature: float | None = None
        self._attr_target_temperature: float | None = None
        self._attr_available: bool = True

    @property
    def available(self) -> bool:
        """Return availability based on MQTT status topic."""
        return self._attr_available

    async def async_added_to_hass(self) -> None:
        """Subscribe to availability, HVAC mode, and temperature topics."""
        await super().async_added_to_hass()

        @callback
        def _status_received(msg: mqtt.ReceiveMessage) -> None:
            payload = msg.payload.strip().lower()
            if payload == "online":
                self._attr_available = True
            elif payload == "offline":
                self._attr_available = False
            self.async_write_ha_state()

        @callback
        def _mode_received(msg: mqtt.ReceiveMessage) -> None:
            payload = msg.payload.strip().lower()
            self._attr_hvac_mode = (
                HVACMode.HEAT if payload in ("1", "heat") else HVACMode.OFF
            )
            self.async_write_ha_state()

        @callback
        def _current_temp_received(msg: mqtt.ReceiveMessage) -> None:
            try:
                self._attr_current_temperature = float(msg.payload.strip())
            except ValueError:
                self._attr_current_temperature = None
            self.async_write_ha_state()

        @callback
        def _target_temp_received(msg: mqtt.ReceiveMessage) -> None:
            try:
                self._attr_target_temperature = float(msg.payload.strip())
            except ValueError:
                self._attr_target_temperature = None
            self.async_write_ha_state()

        await self.async_subscribe_topic("status", _status_received)
        await self.async_subscribe_topic("sts/RunHA", _mode_received)
        await self.async_subscribe_topic("sts/TempCurrent", _current_temp_received)
        await self.async_subscribe_topic("sts/TempDesired", _target_temp_received)

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Set heater HVAC mode via MQTT."""
        payload = "1" if hvac_mode == HVACMode.HEAT else "0"
        await mqtt.async_publish(
            self.hass,
            self.topic("cmd/Run"),
            payload,
            qos=0,
            retain=False,
        )
        self._attr_hvac_mode = hvac_mode
        self.async_write_ha_state()

    async def async_set_temperature(self, **kwargs: object) -> None:
        """Set target temperature via MQTT."""
        temperature = kwargs.get(ATTR_TEMPERATURE)
        if temperature is None:
            return
        temp_value = float(temperature)
        await mqtt.async_publish(
            self.hass,
            self.topic("cmd/TempDesired"),
            f"{temp_value:.0f}",
            qos=0,
            retain=False,
        )
        self._attr_target_temperature = temp_value
        self.async_write_ha_state()
