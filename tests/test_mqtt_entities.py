"""Tests for Afterburner MQTT entity subscriptions and command payloads."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any
from unittest.mock import patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.components.button import DOMAIN as BUTTON_DOMAIN, SERVICE_PRESS
from homeassistant.components.climate import (
    ATTR_CURRENT_TEMPERATURE,
    ATTR_HVAC_MODE,
    ATTR_TEMPERATURE,
    DOMAIN as CLIMATE_DOMAIN,
    HVACMode,
    SERVICE_SET_HVAC_MODE,
    SERVICE_SET_TEMPERATURE,
)
from homeassistant.components.number import (
    ATTR_VALUE,
    DOMAIN as NUMBER_DOMAIN,
    SERVICE_SET_VALUE,
)
from homeassistant.components.switch import (
    DOMAIN as SWITCH_DOMAIN,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
)
from homeassistant.const import ATTR_ENTITY_ID, STATE_OFF, STATE_ON, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from custom_components.afterburner.const import CONF_DEVICE_ID, DOMAIN

DEVICE_ID = "Afterburner62497C"
TOPIC_PREFIX = f"homeassistant/{DEVICE_ID}"


@dataclass
class FakeMqttHarness:
    """In-memory MQTT subscription and publish capture helper."""

    subscribers: dict[str, list[Callable[[Any], None]]]
    published: list[dict[str, Any]]

    async def subscribe(
        self,
        hass: HomeAssistant,
        topic: str,
        callback: Callable[[Any], None],
        qos: int = 0,
    ) -> Callable[[], None]:
        self.subscribers.setdefault(topic, []).append(callback)

        def _unsub() -> None:
            callbacks = self.subscribers.get(topic, [])
            if callback in callbacks:
                callbacks.remove(callback)

        return _unsub

    async def publish(
        self,
        hass: HomeAssistant,
        topic: str,
        payload: str,
        qos: int = 0,
        retain: bool = False,
    ) -> None:
        self.published.append(
            {
                "topic": topic,
                "payload": payload,
                "qos": qos,
                "retain": retain,
            }
        )

    def emit(self, topic: str, payload: str) -> None:
        msg = type("ReceiveMessage", (), {"topic": topic, "payload": payload})()
        for cb in list(self.subscribers.get(topic, [])):
            cb(msg)


def resolve_entity_id(
    hass: HomeAssistant,
    domain: str,
    unique_suffix: str,
    device_id: str = DEVICE_ID,
) -> str:
    """Resolve a registered entity_id from EntityRegistry by platform and unique_id."""
    registry = er.async_get(hass)
    unique_id = f"{device_id}_{unique_suffix}"
    entity_id = registry.async_get_entity_id(domain, DOMAIN, unique_id)
    assert entity_id is not None, (
        f"Entity not registered for {domain}.{DOMAIN} unique_id={unique_id}"
    )
    return entity_id


@pytest.fixture
async def setup_afterburner_mqtt(hass: HomeAssistant):
    """Set up the Afterburner config entry with a captured MQTT harness."""
    harness = FakeMqttHarness(subscribers={}, published=[])
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=f"Afterburner ({DEVICE_ID})",
        data={CONF_DEVICE_ID: DEVICE_ID},
        unique_id=DEVICE_ID.lower(),
    )
    entry.add_to_hass(hass)

    with (
        patch(
            "homeassistant.components.mqtt.async_wait_for_mqtt_client",
            return_value=True,
        ),
        patch(
            "homeassistant.components.mqtt.async_subscribe",
            side_effect=harness.subscribe,
        ),
        patch(
            "homeassistant.components.mqtt.async_publish",
            side_effect=harness.publish,
        ),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        yield entry, harness
        await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()


async def test_sensor_subscriptions_and_parsing(
    hass: HomeAssistant, setup_afterburner_mqtt
) -> None:
    """Verify numeric and string sensors subscribe to expected topics and parse values."""
    _, harness = setup_afterburner_mqtt

    assert f"{TOPIC_PREFIX}/sts/TempCurrent" in harness.subscribers
    assert f"{TOPIC_PREFIX}/sts/TotalFuelUsage" in harness.subscribers
    assert f"{TOPIC_PREFIX}/sts/RunString" in harness.subscribers

    harness.emit(f"{TOPIC_PREFIX}/sts/TempCurrent", "21.5")
    harness.emit(f"{TOPIC_PREFIX}/sts/TotalFuelUsage", "1450")
    harness.emit(f"{TOPIC_PREFIX}/sts/RunString", "Running")
    harness.emit(f"{TOPIC_PREFIX}/sts/TempBody", "not-a-number")
    await hass.async_block_till_done()

    temp_id = resolve_entity_id(hass, "sensor", "TempCurrent")
    fuel_id = resolve_entity_id(hass, "sensor", "TotalFuelUsage")
    run_id = resolve_entity_id(hass, "sensor", "RunString")
    body_id = resolve_entity_id(hass, "sensor", "TempBody")

    temp_state = hass.states.get(temp_id)
    fuel_state = hass.states.get(fuel_id)
    run_state = hass.states.get(run_id)
    body_state = hass.states.get(body_id)

    assert temp_state is not None and temp_state.state == "21.5"
    assert fuel_state is not None and fuel_state.state == "1450.0"
    assert run_state is not None and run_state.state == "Running"
    assert body_state is not None and body_state.state in ("unknown", "None", "")


async def test_switch_subscription_and_json_payloads(
    hass: HomeAssistant, setup_afterburner_mqtt
) -> None:
    """Verify switch subscribes to sts/Run and publishes JSONin payloads."""
    _, harness = setup_afterburner_mqtt
    entity_id = resolve_entity_id(hass, SWITCH_DOMAIN, "DTOnOff")

    assert f"{TOPIC_PREFIX}/sts/Run" in harness.subscribers

    harness.emit(f"{TOPIC_PREFIX}/sts/Run", "1")
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).state == STATE_ON

    await hass.services.async_call(
        SWITCH_DOMAIN,
        SERVICE_TURN_OFF,
        {ATTR_ENTITY_ID: entity_id},
        blocking=True,
    )
    assert harness.published[-1] == {
        "topic": f"{TOPIC_PREFIX}/JSONin",
        "payload": '{"Run":0}',
        "qos": 0,
        "retain": False,
    }

    harness.emit(f"{TOPIC_PREFIX}/sts/Run", "0")
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).state == STATE_OFF

    await hass.services.async_call(
        SWITCH_DOMAIN,
        SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: entity_id},
        blocking=True,
    )
    assert harness.published[-1] == {
        "topic": f"{TOPIC_PREFIX}/JSONin",
        "payload": '{"Run":1}',
        "qos": 0,
        "retain": False,
    }


async def test_number_subscription_and_command_payload(
    hass: HomeAssistant, setup_afterburner_mqtt
) -> None:
    """Verify number subscribes to sts/PumpFixed and publishes formatted cmd/PumpFixed."""
    _, harness = setup_afterburner_mqtt
    entity_id = resolve_entity_id(hass, NUMBER_DOMAIN, "SetPumpFixed")

    assert f"{TOPIC_PREFIX}/sts/PumpFixed" in harness.subscribers

    harness.emit(f"{TOPIC_PREFIX}/sts/PumpFixed", "2.4")
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).state == "2.4"

    await hass.services.async_call(
        NUMBER_DOMAIN,
        SERVICE_SET_VALUE,
        {ATTR_ENTITY_ID: entity_id, ATTR_VALUE: 3.7},
        blocking=True,
    )
    assert harness.published[-1] == {
        "topic": f"{TOPIC_PREFIX}/cmd/PumpFixed",
        "payload": "3.7",
        "qos": 0,
        "retain": False,
    }


async def test_button_press_payloads(
    hass: HomeAssistant, setup_afterburner_mqtt
) -> None:
    """Verify reset trip fuel and prime buttons publish exact command payloads."""
    _, harness = setup_afterburner_mqtt

    reset_id = resolve_entity_id(hass, BUTTON_DOMAIN, "ResetFuelUsage")
    prime_id = resolve_entity_id(hass, BUTTON_DOMAIN, "PrimePump")

    await hass.services.async_call(
        BUTTON_DOMAIN, SERVICE_PRESS, {ATTR_ENTITY_ID: reset_id}, blocking=True
    )
    assert harness.published[-1] == {
        "topic": f"{TOPIC_PREFIX}/cmd/FuelUsage",
        "payload": "0",
        "qos": 0,
        "retain": False,
    }

    await hass.services.async_call(
        BUTTON_DOMAIN, SERVICE_PRESS, {ATTR_ENTITY_ID: prime_id}, blocking=True
    )
    assert harness.published[-1] == {
        "topic": f"{TOPIC_PREFIX}/cmd/Prime",
        "payload": "1",
        "qos": 0,
        "retain": False,
    }


async def test_climate_subscriptions_availability_and_commands(
    hass: HomeAssistant, setup_afterburner_mqtt
) -> None:
    """Verify climate state updates, offline availability, and HVAC/temp commands."""
    _, harness = setup_afterburner_mqtt
    entity_id = resolve_entity_id(hass, CLIMATE_DOMAIN, "HeaterThermostat")

    for suffix in ("status", "sts/RunHA", "sts/TempCurrent", "sts/TempDesired"):
        assert f"{TOPIC_PREFIX}/{suffix}" in harness.subscribers

    harness.emit(f"{TOPIC_PREFIX}/status", "online")
    harness.emit(f"{TOPIC_PREFIX}/sts/RunHA", "1")
    harness.emit(f"{TOPIC_PREFIX}/sts/TempCurrent", "19.0")
    harness.emit(f"{TOPIC_PREFIX}/sts/TempDesired", "65")
    await hass.async_block_till_done()

    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == HVACMode.HEAT
    assert state.attributes[ATTR_CURRENT_TEMPERATURE] == 19.0
    assert state.attributes[ATTR_TEMPERATURE] == 65.0

    await hass.services.async_call(
        CLIMATE_DOMAIN,
        SERVICE_SET_HVAC_MODE,
        {ATTR_ENTITY_ID: entity_id, ATTR_HVAC_MODE: HVACMode.OFF},
        blocking=True,
    )
    assert harness.published[-1] == {
        "topic": f"{TOPIC_PREFIX}/cmd/Run",
        "payload": "0",
        "qos": 0,
        "retain": False,
    }

    await hass.services.async_call(
        CLIMATE_DOMAIN,
        SERVICE_SET_TEMPERATURE,
        {ATTR_ENTITY_ID: entity_id, ATTR_TEMPERATURE: 72},
        blocking=True,
    )
    assert harness.published[-1] == {
        "topic": f"{TOPIC_PREFIX}/cmd/TempDesired",
        "payload": "72",
        "qos": 0,
        "retain": False,
    }

    harness.emit(f"{TOPIC_PREFIX}/status", "offline")
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).state == STATE_UNAVAILABLE


async def test_unload_unsubscribes_mqtt_topics(
    hass: HomeAssistant, setup_afterburner_mqtt
) -> None:
    """Verify unloading removes registered MQTT callbacks cleanly."""
    entry, harness = setup_afterburner_mqtt
    assert any(callbacks for callbacks in harness.subscribers.values())

    assert await hass.config_entries.async_unload(entry.entry_id)
await hass.async_block_till_done()

    assert all(len(callbacks) == 0 for callbacks in harness.subscribers.values())
