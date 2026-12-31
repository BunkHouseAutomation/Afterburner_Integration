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

## Example Dashboards

Example Lovelace card YAML files live under [examples/dashboards/](examples/dashboards/):

- [Entities Card](examples/dashboards/entities-card.yaml) — Built-in Home Assistant `entities` card covering climate, controls, and V3.2 MQTT sensors.
- [Flex Horseshoe Card](examples/dashboards/flex-horseshoe-card.yaml) — Gauged thermostat/fuel layout using `custom:flex-horseshoe-card` (requires installing the third-party card separately).

> Note: Replace the `main_floor_afterburner_afterburner62497c_` entity prefixes with the IDs generated for your area and `device_id`.

## HACS Installation

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assist
