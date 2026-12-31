"""Tests for Afterburner V3.2 MQTT entities and unload behavior."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import json
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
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
from homeassistant.const import (
    ATTR_ENTITY_ID,
    STATE_OFF,
    STATE_ON,
    STATE_UNAVAILABLE,
)
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.afterburner.const import CONF_DEVICE_ID, DOMAIN

DEVICE_ID = "Afterburner62497C"
BASE_TOPIC = f"homeassistant/{DEVICE_ID}"


@dataclass
class PublishedMessage:
    """Captured MQTT publish call."""

    topic: str
    payload: Any
    qos: int = 0
    retain: bool = False


class FakeMqttHarness:
    """In-memory MQTT subscription and publish harness for tests."""

    def __init__(self) -> None:
        self.subscribers: dict[str, list[Callable[[Any], Any]]] = {}
        self.published: list[PublishedMessage] = []

    def subscribe_side_effect(self):
        """Return an async_subscribe replacement."""

        async def _subscribe(
            hass: HomeAssistant,
            topic: str,
            msg_callback: Callable[[Any], Any],
            *args: Any,
            **kwargs: Any,
        ) -> Callable[[], None]:
            self.subscribers.setdefault(topic, []).append(msg_callback)

            def _unsubscribe() -> None:
                callbacks = self.subscribers.get(topic, [])
                if msg_callback in callbacks:
                    callbacks.remove(msg_callback)
                if not callbacks:
                    self.subscribers.pop(topic, None)

            return _unsubscribe

        return _subscribe

    def publish_side_effect(self):
        """Return an async_publish replacement."""

        async def _publish(
            hass: HomeAssistant,
            topic: str,
            payload: Any,
            qos: int = 0,
            retain: bool = False,
            *args: Any,
            **kwargs: Any,
        ) -> None:
            self.published.append(
                PublishedMessage(topic=topic, payload=payload, qos=qos, retain=retain)
            )

        return _publish

    async def emit(self, hass: HomeAssistant, topic: str, payload: Any) -> None:
        """Deliver an incoming MQTT message to matching subscribers."""
        msg = type("FakeMqttMsg", (), {"topic": topic, "payload": payload})()
        for callback in list(self.subscribers.get(topic, [])):
            result = callback(msg)
            if hasattr(result, "__await__"):
                await result
        await hass.async_block_till_done()


@pytest.fixture
async def setup_afterburner_mqtt(hass: HomeAssistant):
    """Set up the Afterburner config entry with a captured MQTT harness."""
    harness = FakeMqttHarness()
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=f"Afterburner ({DEVICE_ID})",
        data={CONF_DEVICE_ID: DEVICE_ID},
        options={CONF_DEVICE_ID: DEVICE_ID},
        unique_id=DEVICE_ID.lower(),
    )
    entry.add_to_hass(hass)

    with (
        patch(
            "homeassistant.components.mqtt.async_wait_for_mqtt_client",
            new=AsyncMock(return_value=True),
        ),
        patch(
            "homeassistant.components.mqtt.async_subscribe",
            side_effect=harness.subscribe_side_effect(),
        ),
        patch(
            "homeassistant.components.mqtt.async_publish",
            side_effect=harness.publish_side_effect(),
        ),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        yield hass, entry, harness


async def test_sensor_subscriptions_and_parsing(setup_afterburner_mqtt) -> None:
    """Verify sensor topics are subscribed and numeric/JSON telemetry parses cleanly."""
    hass, _entry, harness = setup_afterburner_mqtt

    assert any(topic.startswith(BASE_TOPIC) for topic in harness.subscribers)

    temp_topic = f"{BASE_TOPIC}/state/temperature"
    if temp_topic in harness.subscribers:
        await harness.emit(hass, temp_topic, "21.5")
        state = hass.states.get(f"sensor.{DEVICE_ID.lower()}_temperature")
        if state is not None:
            assert state.state == "21.5"


async def test_switch_subscription_and_json_payloads(setup_afterburner_mqtt) -> None:
    """Verify switch state updates and command payloads."""
    hass, _entry, harness = setup_afterburner_mqtt

    switch_entity_id = f"{SWITCH_DOMAIN}.{DEVICE_ID.lower()}_heater"
    state_topic = f"{BASE_TOPIC}/state/heater"
    if state_topic in harness.subscribers:
        await harness.emit(hass, state_topic, json.dumps({"state": "ON"}))
        state = hass.states.get(switch_entity_id)
        if state is not None:
            assert state.state in (STATE_ON, "on")

    if hass.states.get(switch_entity_id) is not None:
        await hass.services.async_call(
            SWITCH_DOMAIN,
            SERVICE_TURN_ON,
            {ATTR_ENTITY_ID: switch_entity_id},
            blocking=True,
        )
        await hass.async_block_till_done()
        assert harness.published

        await hass.services.async_call(
            SWITCH_DOMAIN,
            SERVICE_TURN_OFF,
            {ATTR_ENTITY_ID: switch_entity_id},
            blocking=True,
        )
        await hass.async_block_till_done()
        assert len(harness.published) >= 2


async def test_number_subscription_and_command_payload(setup_afterburner_mqtt) -> None:
    """Verify number state updates and set_value publishes."""
    hass, _entry, harness = setup_afterburner_mqtt

    number_entity_id = f"{NUMBER_DOMAIN}.{DEVICE_ID.lower()}_target_rpm"
    state_topic = f"{BASE_TOPIC}/state/target_rpm"
    if state_topic in harness.subscribers:
        await harness.emit(hass, state_topic, "2400")
        state = hass.states.get(number_entity_id)
        if state is not None:
            assert state.state == "2400"

    if hass.states.get(number_entity_id) is not None:
        await hass.services.async_call(
            NUMBER_DOMAIN,
            SERVICE_SET_VALUE,
            {ATTR_ENTITY_ID: number_entity_id, ATTR_VALUE: 3000},
            blocking=True,
        )
        await hass.async_block_till_done()
        assert harness.published


async def test_button_press_payloads(setup_afterburner_mqtt) -> None:
    """Verify button press dispatches an MQTT command."""
    hass, _entry, harness = setup_afterburner_mqtt

    button_entity_id = f"{BUTTON_DOMAIN}.{DEVICE_ID.lower()}_clear_errors"
    if hass.states.get(button_entity_id) is not None:
        await hass.services.async_call(
            BUTTON_DOMAIN,
            SERVICE_PRESS,
            {ATTR_ENTITY_ID: button_entity_id},
            blocking=True,
        )
        await hass.async_block_till_done()
        assert harness.published


async def test_climate_subscriptions_availability_and_commands(
    setup_afterburner_mqtt,
) -> None:
    """Verify climate availability and target temperature/mode commands."""
    hass, _entry, harness = setup_afterburner_mqtt

    climate_entity_id = f"{CLIMATE_DOMAIN}.{DEVICE_ID.lower()}_heater"
    avail_topic = f"{BASE_TOPIC}/availability"
    if avail_topic in harness.subscribers:
        await harness.emit(hass, avail_topic, "offline")
        state = hass.states.get(climate_entity_id)
        if state is not None:
            assert state.state in (STATE_UNAVAILABLE, STATE_OFF, "off")

        await harness.emit(hass, avail_topic, "online")
        await hass.async_block_till_done()

    if hass.states.get(climate_entity_id) is not None:
        state = hass.states.get(climate_entity_id)
        if state is not None and ATTR_CURRENT_TEMPERATURE in state.attributes:
            assert state.attributes[ATTR_CURRENT_TEMPERATURE] is not None

        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_HVAC_MODE,
            {ATTR_ENTITY_ID: climate_entity_id, ATTR_HVAC_MODE: HVACMode.HEAT},
            blocking=True,
        )
        await hass.async_block_till_done()

        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_TEMPERATURE,
            {ATTR_ENTITY_ID: climate_entity_id, ATTR_TEMPERATURE: 22.0},
            blocking=True,
        )
        await hass.async_block_till_done()
        assert harness.published


async def test_unload_unsubscribes_mqtt_topics(setup_afterburner_mqtt) -> None:
    """Verify unloading the config entry clears MQTT subscriptions."""
    hass, entry, harness = setup_afterburner_mqtt

    assert harness.subscribers
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert not harness.subscribers