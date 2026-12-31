"""Initialization for the Afterburner Diesel Heater Controller integration."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components import mqtt
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.device_registry import DeviceInfo

from .const import CONF_DEVICE_ID, DOMAIN

PLATFORMS: list[Platform] = [
    Platform.BUTTON,
    Platform.CLIMATE,
    Platform.NUMBER,
    Platform.SENSOR,
    Platform.SWITCH,
]


@dataclass(slots=True)
class AfterburnerRuntimeData:
    """Runtime data stored per configured Afterburner heater."""

    device_id: str
    device_info: DeviceInfo


type AfterburnerConfigEntry = ConfigEntry[AfterburnerRuntimeData]


def build_topic(device_id: str, suffix: str) -> str:
    """Build an MQTT topic under the device's configured prefix."""
    # The controller names all entity topics beneath homeassistant/<device_id>.
    # Normalize suffixes here so callers can provide either "sts/Run" or
    # "/sts/Run" without producing a malformed topic with an extra slash.
    return f"homeassistant/{device_id}/{suffix.lstrip('/')}"


def build_device_info(device_id: str) -> DeviceInfo:
    """Create shared DeviceInfo so all entities group under one device."""
    return DeviceInfo(
        identifiers={(DOMAIN, device_id)},
        name=f"Afterburner ({device_id})",
        manufacturer="Afterburner",
        model="Diesel Heater Controller",
        serial_number=device_id,
    )


async def async_setup_entry(hass: HomeAssistant, entry: AfterburnerConfigEntry) -> bool:
    """Set up Afterburner from a config entry."""
    if not await mqtt.async_wait_for_mqtt_client(hass):
        raise ConfigEntryNotReady("MQTT integration is not ready")

    device_id: str = entry.data[CONF_DEVICE_ID]
    entry.runtime_data = AfterburnerRuntimeData(
        device_id=device_id,
        device_info=build_device_info(device_id),
    )

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: AfterburnerConfigEntry) -> bool:
    """Unload a config entry and its platforms."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

async def _async_entry_updated(
    hass: HomeAssistant, entry: AfterburnerConfigEntry
) -> None:
    """Reload the config entry after options or metadata changes."""
    # Reloading is necessary when device_id changes: it reconstructs runtime
    # data and removes and recreates platform entities, ensuring every MQTT
    # subscription moves to the topics for the newly configured controller.
    await hass.config_entries.async_reload(entry.entry_id)


async def async_setup_entry(
    hass: HomeAssistant, entry: AfterburnerConfigEntry
) -> bool:
    """Set up Afterburner from a config entry."""
    if not await mqtt.async_wait_for_mqtt_client(hass):
        raise ConfigEntryNotReady("MQTT integration is not ready")

    device_id: str = entry.options.get(CONF_DEVICE_ID, entry.data[CONF_DEVICE_ID])
    entry.runtime_data = AfterburnerRuntimeData(
        device_id=device_id,
        device_info=build_device_info(device_id),
    )

    entry.async_on_unload(entry.add_update_listener(_async_entry_updated))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True

async def test_options_flow_updates_entry_and_triggers_reload(
    hass: HomeAssistant,
) -> None:
    """Save valid options updates and trigger config entry reload."""
    from homeassistant.config_entries import ConfigEntries

    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Afterburner (Afterburner62497C)",
        data={CONF_DEVICE_ID: "Afterburner62497C"},
        options={CONF_DEVICE_ID: "Afterburner62497C"},
        unique_id="afterburner62497c",
    )
    entry.add_to_hass(hass)

    reloaded_ids: list[str] = []

    async def _fake_reload(entry_id: str) -> bool:
        reloaded_ids.append(entry_id)
        return True

    # Attach listener before configuring the flow so options/update changes fire it.
    entry.add_update_listener(
        lambda h, e: h.async_create_task(h.config_entries.async_reload(e.entry_id))
    )

    with patch.object(ConfigEntries, "async_reload", side_effect=_fake_reload):
        result = await hass.config_entries.options.async_init(entry.entry_id)
        assert result["type"] == FlowResultType.FORM

        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            user_input={CONF_DEVICE_ID: "Afterburner999999"},
        )
        assert result["type"] == FlowResultType.CREATE_ENTRY
        assert entry.options[CONF_DEVICE_ID] == "Afterburner999999"

        await hass.async_block_till_done()

    assert reloaded_ids == [entry.entry_id]