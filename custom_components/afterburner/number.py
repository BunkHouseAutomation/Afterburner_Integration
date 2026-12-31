"""Number platform for the Afterburner Diesel Heater Controller."""

from __future__ import annotations

from homeassistant.components import mqtt
from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import UnitOfFrequency
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import AfterburnerConfigEntry
from .entity import AfterburnerMqttEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AfterburnerConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Afterburner MQTT number entities."""
    async_add_entities([AfterburnerFixedPumpRateNumber(entry)])


class AfterburnerFixedPumpRateNumber(AfterburnerMqttEntity, NumberEntity):
    """Control fixed fuel pump rate via MQTT."""

    _attr_native_min_value = 1.0
    _attr_native_max_value = 5.5
    _attr_native_step = 0.1
    _attr_native_unit_of_measurement = UnitOfFrequency.HERTZ
    _attr_mode = NumberMode.SLIDER

    def __init__(self, entry: AfterburnerConfigEntry) -> None:
        """Initialize the number entity."""
        super().__init__(
            entry=entry,
            key="SetPumpFixed",
            name="Afterburner Fixed Pump Rate",
            icon="mdi:pump",
        )
        self._attr_native_value: float | None = None

    async def async_added_to_hass(self) -> None:
        """Subscribe to fixed pump rate state updates."""
        await super().async_added_to_hass()

        @callback
        def _message_received(msg: mqtt.ReceiveMessage) -> None:
            try:
                self._attr_native_value = float(msg.payload.strip())
            except ValueError:
                self._attr_native_value = None
            self.async_write_ha_state()

        await self.async_subscribe_topic("sts/PumpFixed", _message_received)

    async def async_set_native_value(self, value: float) -> None:
        """Publish a new fixed pump rate to MQTT."""
        # Fixed pump-rate commands use the controller's one-decimal protocol
        # format, even if Home Assistant supplied a value with more precision.
        # This formatting also keeps MQTT command payloads consistent across
        # service calls and avoids ambiguous representations such as 3.700.
        await mqtt.async_publish(
            self.hass,
            self.topic("cmd/PumpFixed"),
            f"{value:.1f}",
            qos=0,
            retain=False,
        )
        self._attr_native_value = value
        self.async_write_ha_state()
