"""Shared pytest fixtures for Afterburner Home Assistant tests."""

from __future__ import annotations

from collections.abc import Generator
from unittest.mock import patch

import pytest

pytest_plugins = "pytest_homeassistant_custom_component"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(
    enable_custom_integrations: None,
) -> Generator[None, None, None]:
    """Enable custom integrations across all tests."""
    yield


@pytest.fixture(autouse=True)
def prevent_mqtt_dependency_setup() -> Generator[None, None, None]:
    """Avoid loading full MQTT broker setup during isolated integration tests."""
    with patch(
        "homeassistant.components.mqtt.async_wait_for_mqtt_client",
        return_value=True,
    ):
        yield
