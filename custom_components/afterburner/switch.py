"""Switch platform for the Afterburner Diesel Heater Controller."""

from __future__ import annotations

from homeassistant.components import mqtt
from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import AfterburnerConfigEntry
from .entity import AfterburnerMqttEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AfterburnerConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Afterburner MQTT switches."""
    async_add_entities([AfterburnerThermostatSwitch(entry)])


class AfterburnerThermostatSwitch(AfterburnerMqttEntity, SwitchEntity):
    """Switch to toggle the diesel thermostat run state via MQTT."""

    def __init__(self, entry: AfterburnerConfigEntry) -> None:
        """Initialize the switch."""
        super().__init__(
            entry=entry,
            key="DTOnOff",
            name="Diesel Thermostat On / Off",
            icon="mdi:power",
        )
        self._attr_is_on: bool | None = None

    async def async_added_to_hass(self) -> None:
        """Subscribe to thermostat run state updates."""
        await super().async_added_to_hass()

        @callback
        def _message_received(msg: mqtt.ReceiveMessage) -> None:
            payload = msg.payload.strip()
            if payload == "1":
                self._attr_is_on = True
            elif payload == "0":
                self._attr_is_on = False
            self.async_write_ha_state()

        await self.async_subscribe_topic("sts/Run", _message_received, qos=0)

    async def async_turn_on(self, **kwargs: object) -> None:
        """Turn the thermostat on via JSONin."""
        # The thermostat switch writes commands to the controller's JSONin
        # endpoint, using the Run field to request the desired state. The
        # sts/Run topic is a status feed; publishing to it would not command
        # the heater and could give a false optimistic result.
        await mqtt.async_publish(
            self.hass,
            self.topic("JSONin"),
            '{"Run":1}',
            qos=0,
            retain=False,
        )

    async def async_turn_off(self, **kwargs: object) -> None:
        """Turn the thermostat off via JSONin."""
        await mqtt.async_publish(
            self.hass,
            self.topic("JSONin"),
            '{"Run":0}',
            qos=0,
            retain=False,
        )
