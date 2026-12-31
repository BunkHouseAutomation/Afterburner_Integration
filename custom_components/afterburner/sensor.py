"""Sensor platform for the Afterburner Diesel Heater Controller."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components import mqtt
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfFrequency,
    UnitOfInformation,
    UnitOfTemperature,
    UnitOfTime,
    UnitOfVolume,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import AfterburnerConfigEntry
from .entity import AfterburnerMqttEntity


@dataclass(frozen=True, kw_only=True)
class AfterburnerSensorDescription(SensorEntityDescription):
    """Describe an MQTT sensor exposed by Afterburner."""

    unique_suffix: str
    topic_suffix: str
    numeric: bool = False


SENSOR_DESCRIPTIONS: tuple[AfterburnerSensorDescription, ...] = (
    AfterburnerSensorDescription(
        key="status",
        unique_suffix="Status",
        topic_suffix="status",
        name="Afterburner State",
        icon="mdi:state-machine",
    ),
    AfterburnerSensorDescription(
        key="run_state",
        unique_suffix="RunState",
        topic_suffix="sts/RunState",
        name="Diesel Thermostat Run State",
        icon="mdi:state-machine",
    ),
    AfterburnerSensorDescription(
        key="run_string",
        unique_suffix="RunString",
        topic_suffix="sts/RunString",
        name="Diesel Thermostat Run String",
        icon="mdi:state-machine",
    ),
    AfterburnerSensorDescription(
        key="error_state",
        unique_suffix="ErrorState",
        topic_suffix="sts/ErrorState",
        name="Afterburner Error State",
        icon="mdi:alert-circle-outline",
    ),
    AfterburnerSensorDescription(
        key="error_string",
        unique_suffix="ErrorString",
        topic_suffix="sts/ErrorString",
        name="Afterburner Error String",
        icon="mdi:alert-circle-outline",
    ),
    AfterburnerSensorDescription(
        key="temp_desired",
        unique_suffix="TempDesired",
        topic_suffix="sts/TempDesired",
        name="Heater Desired Temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:home-thermometer",
        numeric=True,
    ),
    AfterburnerSensorDescription(
        key="temp_current",
        unique_suffix="TempCurrent",
        topic_suffix="sts/TempCurrent",
        name="Diesel Current Temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:home-thermometer-outline",
        numeric=True,
    ),
    AfterburnerSensorDescription(
        key="temp_2_current",
        unique_suffix="Temp2Current",
        topic_suffix="sts/Temp2Current",
        name="Diesel Additional Temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:home-thermometer-outline",
        numeric=True,
    ),
    AfterburnerSensorDescription(
        key="temp_body",
        unique_suffix="TempBody",
        topic_suffix="sts/TempBody",
        name="Body Temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:engine-outline",
        numeric=True,
    ),
    AfterburnerSensorDescription(
        key="fuel_usage",
        unique_suffix="FuelUsage",
        topic_suffix="sts/FuelUsage",
        name="Heater Fuel Usage",
        device_class=SensorDeviceClass.VOLUME,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfVolume.MILLILITERS,
        icon="mdi:fuel",
        numeric=True,
    ),
    AfterburnerSensorDescription(
        key="total_fuel_usage",
        unique_suffix="TotalFuelUsage",
        topic_suffix="sts/TotalFuelUsage",
        name="Total Fuel Used",
        device_class=SensorDeviceClass.VOLUME,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfVolume.MILLILITERS,
        icon="mdi:fuel",
        numeric=True,
    ),
    AfterburnerSensorDescription(
        key="glow_plug_time",
        unique_suffix="GlowPlugTime",
        topic_suffix="sts/SysGlowTime",
        name="Glowplug Time",
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        icon="mdi:timelapse",
        numeric=True,
    ),
    AfterburnerSensorDescription(
        key="glow_current",
        unique_suffix="GlowCurrent",
        topic_suffix="sts/GlowCurrent",
        name="Diesel Glow Current",
        device_class=SensorDeviceClass.CURRENT,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        numeric=True,
    ),
    AfterburnerSensorDescription(
        key="glow_voltage",
        unique_suffix="GlowVoltage",
        topic_suffix="sts/GlowVoltage",
        name="Diesel Glow Voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        icon="mdi:lightning-bolt",
        numeric=True,
    ),
    AfterburnerSensorDescription(
        key="glow_thermostat",
        unique_suffix="GlowThermostat",
        topic_suffix="sts/Thermostat",
        name="Diesel Glow Thermostat",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermostat",
        numeric=True,
    ),
    AfterburnerSensorDescription(
        key="glow_thermostat_mode",
        unique_suffix="GlowThermostatMode",
        topic_suffix="sts/ThermostatMode",
        name="Diesel Glow Thermostat Mode",
        icon="mdi:error",
    ),
    AfterburnerSensorDescription(
        key="input_voltage",
        unique_suffix="InputVoltage",
        topic_suffix="sts/InputVoltage",
        name="Input Voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        icon="mdi:lightning-bolt",
        numeric=True,
    ),
    AfterburnerSensorDescription(
        key="fan_rpm",
        unique_suffix="FanRPM",
        topic_suffix="sts/FanRPM",
        name="Fan RPM",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement="RPM",
        icon="mdi:fan",
        numeric=True,
    ),
    AfterburnerSensorDescription(
        key="fuel_rate",
        unique_suffix="FuelRate",
        topic_suffix="sts/FuelRate",
        name="Diesel Fuel Rate",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement="mL/hr",
        icon="mdi:fuel",
        numeric=True,
    ),
    AfterburnerSensorDescription(
        key="pump_actual",
        unique_suffix="PumpActual",
        topic_suffix="sts/PumpActual",
        name="Diesel Fuel Rate Actual",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement="mL/hr",
        icon="mdi:fuel",
        numeric=True,
    ),
    AfterburnerSensorDescription(
        key="pump_fixed",
        unique_suffix="PumpFixed",
        topic_suffix="sts/PumpFixed",
        name="Diesel Pump Fixed Rate",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement="mL/hr",
        icon="mdi:fuel",
        numeric=True,
    ),
    AfterburnerSensorDescription(
        key="frost_mode",
        unique_suffix="FrostMode",
        topic_suffix="sts/FrostMode",
        name="Diesel Frost Mode",
        icon="mdi:snowflake-alert",
    ),
    AfterburnerSensorDescription(
        key="frost_enable",
        unique_suffix="FrostEnable",
        topic_suffix="sts/FrostEnable",
        name="Diesel Frost Enable",
        icon="mdi:snowflake-check",
    ),
    AfterburnerSensorDescription(
        key="frost_on",
        unique_suffix="FrostOn",
        topic_suffix="sts/FrostOn",
        name="Diesel Frost Start Temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:snowflake-thermometer",
        numeric=True,
    ),
    AfterburnerSensorDescription(
        key="frost_rise",
        unique_suffix="FrostRise",
        topic_suffix="sts/FrostRise",
        name="Diesel Frost Rise",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer-chevron-up",
        numeric=True,
    ),
    AfterburnerSensorDescription(
        key="frost_target",
        unique_suffix="FrostTarget",
        topic_suffix="sts/FrostTarget",
        name="Diesel Frost Target Temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer-check",
        numeric=True,
    ),
    AfterburnerSensorDescription(
        key="frost_hold",
        unique_suffix="FrostHold",
        topic_suffix="sts/FrostHold",
        name="Diesel Frost Hold",
        icon="mdi:snowflake-off",
    ),
    AfterburnerSensorDescription(
        key="temp_pcb",
        unique_suffix="TempPCB",
        topic_suffix="sts/TempPCB",
        name="Afterburner PCB Temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:chip",
        numeric=True,
    ),
    AfterburnerSensorDescription(
        key="wifi_rssi",
        unique_suffix="WifiRSSI",
        topic_suffix="sts/WifiRSSI",
        name="Afterburner WiFi Signal",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        icon="mdi:wifi",
        numeric=True,
    ),
    AfterburnerSensorDescription(
        key="total_runtime",
        unique_suffix="TotalRunTime",
        topic_suffix="sts/TotalRunTime",
        name="Afterburner Total Runtime",
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        icon="mdi:clock-outline",
        numeric=True,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AfterburnerConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Afterburner MQTT sensors."""
    async_add_entities(
        AfterburnerSensor(entry, description) for description in SENSOR_DESCRIPTIONS
    )


class AfterburnerSensor(AfterburnerMqttEntity, SensorEntity):
    """Representation of an Afterburner MQTT sensor."""

    entity_description: AfterburnerSensorDescription

    def __init__(
        self,
        entry: AfterburnerConfigEntry,
        description: AfterburnerSensorDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(
            entry=entry,
            key=description.unique_suffix,
            name=description.name or description.key,
            icon=description.icon,
        )
        self.entity_description = description
        self._attr_native_value: float | str | None = None

    @property
    def native_value(self) -> float | str | None:
        """Return the current sensor value."""
        return self._attr_native_value

    async def async_added_to_hass(self) -> None:
        """Subscribe to MQTT state updates."""
        await super().async_added_to_hass()

        @callback
        def _message_received(msg: mqtt.ReceiveMessage) -> None:
            payload = msg.payload.strip()
            if self.entity_description.numeric:
                # The controller publishes many numeric values as MQTT text.
                # Convert only well-formed payloads to floats; malformed or
                # temporarily unavailable values must become unknown rather than
                # allowing a parsing exception to disrupt the callback.
                try:
                    self._attr_native_value = float(payload)
                except ValueError:
                    self._attr_native_value = None
            else:
                self._attr_native_value = payload
            self.async_write_ha_state()

        await self.async_subscribe_topic(
            self.entity_description.topic_suffix,
            _message_received,
        )
