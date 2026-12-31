"""Shared MQTT entity helpers for the Afterburner integration."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from homeassistant.components import mqtt
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from . import AfterburnerConfigEntry, build_topic


class AfterburnerMqttEntity(Entity):
    """Base class for MQTT-backed Afterburner entities."""

    _attr_should_poll = False
    _attr_has_entity_name = True

    def __init__(
        self,
        entry: AfterburnerConfigEntry,
        key: str,
        name: str,
        icon: str | None = None,
    ) -> None:
        """Initialize common identity and device metadata."""
        self._entry = entry
        self._device_id: str = entry.runtime_data.device_id
        self._attr_unique_id = f"{self._device_id}_{key}"
        self._attr_name = name
        self._attr_device_info: DeviceInfo = entry.runtime_data.device_info
        if icon is not None:
            self._attr_icon = icon
        self._unsub_callbacks: list[Callable[[], None]] = []

    def topic(self, suffix: str) -> str:
        """Return a device-scoped MQTT topic."""
        return build_topic(self._device_id, suffix)

    async def async_subscribe_topic(
        self,
        suffix: str,
        callback: Callable[[mqtt.ReceiveMessage], Any],
        qos: int = 0,
    ) -> None:
        """Subscribe to a device topic and track cleanup."""
        # MQTT subscriptions remain active until their unsubscribe function is
        # called. Store each function and drain the list in
        # async_will_remove_from_hass so an entity reload or removal cannot
        # leave stale callbacks updating an entity that is no longer registered.
        unsub = await mqtt.async_subscribe(
            self.hass,
            self.topic(suffix),
            callback,
            qos=qos,
        )
        self._unsub_callbacks.append(unsub)

    async def async_will_remove_from_hass(self) -> None:
        """Unsubscribe all MQTT listeners when removed or reloaded."""
        while self._unsub_callbacks:
            unsub = self._unsub_callbacks.pop()
            unsub()
        await super().async_will_remove_from_hass()
