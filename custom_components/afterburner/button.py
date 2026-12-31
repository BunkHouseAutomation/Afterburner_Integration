"""Button platform for the Afterburner Diesel Heater Controller."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components import mqtt
from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import AfterburnerConfigEntry
from .entity import AfterburnerMqttEntity


@dataclass(frozen=True, kw_only=True)
class AfterburnerButtonDescription(ButtonEntityDescription):
    """Describe an MQTT action button."""

    unique_suffix: str
    command_suffix: str
    payload_press: str


BUTTON_DESCRIPTIONS: tuple[AfterburnerButtonDescription, ...] = (
    AfterburnerButtonDescription(
        key="reset_fuel_usage",
        unique_suffix="ResetFuelUsage",
        command_suffix="cmd/FuelUsage",
        payload_press="0",
        name="Afterburner Reset Trip Fuel",
        icon="mdi:gas-station-off",
    ),
    AfterburnerButtonDescription(
        key="prime_pump",
        unique_suffix="PrimePump",
        command_suffix="cmd/Prime",
        payload_press="1",
        name="Afterburner Fuel Prime",
        icon="mdi:water-pump",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AfterburnerConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Afterburner MQTT buttons."""
    async_add_entities(
        AfterburnerButton(entry, description) for description in BUTTON_DESCRIPTIONS
    )


class AfterburnerButton(AfterburnerMqttEntity, ButtonEntity):
    """Representation of an Afterburner MQTT command button."""

    entity_description: AfterburnerButtonDescription

    def __init__(
        self,
        entry: AfterburnerConfigEntry,
        description: AfterburnerButtonDescription,
    ) -> None:
        """Initialize the button."""
        super().__init__(
            entry=entry,
            key=description.unique_suffix,
            name=description.name or description.key,
            icon=description.icon,
        )
        self.entity_description = description

    async def async_press(self) -> None:
        """Publish the press payload to MQTT."""
        await mqtt.async_publish(
            self.hass,
            self.topic(self.entity_description.command_suffix),
            self.entity_description.payload_press,
            qos=0,
            retain=False,
        )
