# Afterburner_Integration
HACS Integration for the Afterburner Diesel Heater

# Afterburner Diesel Heater Controller (Home Assistant MQTT)

Integrate an **Afterburner diesel heater controller** with Home Assistant over MQTT—exposing telemetry sensors, fuel/prime controls, a fixed pump rate number entity, a thermostat power switch, and a `climate` entity.

> **Reference:** Based on the Afterburner controller MQTT layout and [Afterburner User Manual V3.2](https://www.mrjones.id.au/afterburner/assets/files/UserManual-V3.2.pdf).

---

## Prerequisites

- **Home Assistant** (OS or Supervised recommended if using the built-in add-on store).
- An **Afterburner controller** connected to your Wi-Fi network with its **Device ID** (for example, `Afterburner62497C`).
- **MQTT broker** (this guide uses the official **Mosquitto broker** add-on).

---

## 1. Install and Configure Mosquitto MQTT

1. Open Home Assistant and go to **Settings → Add-ons → Add-on Store**.
2. Search for **Mosquitto broker**, select it, and click **Install**.
3. Open the add-on's **Configuration** tab if you want to customize logins/ACLs, or create a dedicated Home Assistant user under **Settings → People → Users** for MQTT authentication.
4. Go to the **Info** tab, enable **Start on boot** (optional) and **Watchdog**, then click **Start**.
5. Go to **Settings → Devices & services**, click **+ Add integration**, and select **MQTT**.
   - If auto-discovered, confirm the broker; otherwise enter your Home Assistant host/IP, port (`1883`), and MQTT credentials.

---

## 2. Point Afterburner to Your Broker

1. Open the Afterburner controller's web UI or configuration menu (per [UserManual-V3.2.pdf](https://www.mrjones.id.au/afterburner/assets/files/UserManual-V3.2.pdf)).
2. Set the MQTT broker host to your Home Assistant IP address, port `1883`, and your MQTT username/password.
3. Note the controller's **Device ID** (e.g., `Afterburner62497C`) used in its MQTT topics.

---

## 3. Install the YAML Package

### Option A: Using Home Assistant Packages (Recommended)

1. In `configuration.yaml`, ensure packages are enabled under `homeassistant:`:

   ```yaml
   homeassistant:
     packages: !include_dir_named packages

## Lovelace Dashboard Examples

Example card configurations for monitoring and controlling the **Main Floor Afterburner** (`afterburner62497c`) in Home Assistant:

| File | Preview | Purpose | Notes |
| --- | --- | --- | --- |
| `entities-card.yaml` | ![Entities Card](custom_components/afterburner/docs/images/Entities_Card.png) | Full device inspection card | Updated with all climate, switch, number, button, and sensor entities grouped into sections. |
| `Top-Bar Telemetry Card.yaml` | ![Top-Bar Telemetry](custom_components/afterburner/docs/images/Top-Bar_Telemetry.png) | Compact glance overview | Quick summary of state, temperature, fuel usage, and input voltage. |
| `Fault & Status Banner.yaml` | ![Fault & Status Banner](custom_components/afterburner/docs/images/Fault_%26_Status_Banner.png) | Conditional fault alert | Surfaces error codes and error strings only when `afterburner_error_state` is non-zero. |
| `Temperature & Thermal Trend Card.yaml` | ![Temperature & Thermal Trend](custom_components/afterburner/docs/images/Temperature_%26_Thermal_Trend.png) | Multi-series thermal graph | Plots desired, current, body, and PCB temperatures over time. |
| `Fuel & Pump Diagnostics Card.yaml` | ![Fuel & Pump Diagnostics](custom_components/afterburner/docs/images/Fuel_%26_Pump_Diagnostics.png) | Fuel and pump troubleshooting | Combines trip/total fuel, commanded vs. actual rates, `PumpFixed` control, and trip reset. |
| `Ignition & Electrical Health Card.yaml` | ![Ignition & Electrical Health](custom_components/afterburner/docs/images/Ignition_%26_Electrical_Health.png) | Start/bus voltage history | Tracks input voltage alongside glow-plug voltage and current. |
| `Frost Protection & Maintenance Card.yaml` | ![Frost Protection & Maintenance](custom_components/afterburner/docs/images/Frost_Protection_%26_Maintenance.png) | Frost settings & guarded actions | Groups frost thresholds, runtime, Wi-Fi signal, and confirmation-gated fuel priming. |
| `flex-horseshoe-card.yaml` | ![Flex Horseshoe Card](custom_components/afterburner/docs/images/flex-horseshoe-card.png) | Custom gauge layout | Radial/horseshoe card configuration (requires the custom `flex-horseshoe-card` frontend resource). |

### Usage Notes

- **Entity ID prefix:** The examples use `main_floor_afterburner_afterburner62497c_`. Adjust the prefix if your Home Assistant device or area name differs.
- **Image path:** Screenshots live under `custom_components/afterburner/docs/images/` using `%26` encoding for `&` in image URLs.
- **HACS / hassfest check:** Having `docs/` inside `custom_components/afterburner/` works for relative README links, though if `hassfest` or a packaging rule ever flags non-integration files inside `custom_components/afterburner/`, moving the screenshots to repo-root `docs/images/` is a clean fallback.
