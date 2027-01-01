# Stove TPI Controller for Home Assistant

<p align="center"><img src="docs/banner.png" alt="Stove TPI Controller" width="640"></p>

[![Version](https://img.shields.io/badge/version-2.9.1-blue.svg)](CHANGELOG.md)
[![Tests](https://github.com/raul811/stove_tpi/actions/workflows/tests.yaml/badge.svg)](https://github.com/raul811/stove_tpi/actions/workflows/tests.yaml)

**Install in one click**

| Home Assistant **2026.11 or newer** (Marketplace) | Home Assistant **2026.10 or older** (HACS) |
|:--:|:--:|
| [![Open your Home Assistant instance and open a repository inside the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=raul811&repository=stove_tpi&category=integration) | [![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=raul811&repository=stove_tpi&category=integration) |

A Home Assistant integration for a **wood stove with a water jacket** that heats your radiators
through a circulation pump. You cannot switch a wood fire on or off, so the only thing you control
is **how much of the stove's heat the pump moves into the house**. This integration does that with a
TPI thermostat, protects the stove with water-temperature safety rules, tells you **when to put
logs on the fire**, and sends you notifications and Home Assistant events.

> **Safety first.** This is hobby software that controls a pump on a heat source that cannot be
> switched off. It is **not** a certified safety device. Always keep a mechanical thermal relief
> valve on the water jacket and a safety rule that runs inside the controller itself (see
> [Safety](#safety)). Use it at your own risk.

---

## Contents

- [Features](#features)
- [How it works](#how-it-works)
- [Requirements](#requirements)
- [Installation](#installation)
- [Settings](#settings)
- [Entities](#entities)
- [Tuning](#tuning)
- [Add logs, logs soon and fuel statistics](#add-logs-logs-soon-and-fuel-statistics)
- [Notifications, Telegram and events](#notifications-telegram-and-events)
- [Fire started (morning start)](#fire-started-morning-start)
- [Critical water alert](#critical-water-alert)
- [Overheat forecast](#overheat-forecast)
- [Daily summary and statistics](#daily-summary-and-statistics)
- [Chimney cleaning reminder](#chimney-cleaning-reminder)
- [High temperature alerts](#high-temperature-alerts)
- [Safety features](#safety-features)
- [ESP safe mode](#esp-safe-mode)
- [Night schedule](#night-schedule)
- [Heat delivered estimate](#heat-delivered-estimate)
- [Presets](#presets)
- [Dashboard card](#dashboard-card)
- [Safety](#safety)
- [First-day test plan](#first-day-test-plan)
- [Troubleshooting](#troubleshooting)
- [Icon and branding](#icon-and-branding)
- [Diagnostics, translations and tests](#diagnostics-translations-and-tests)
- [Versioning and releases](#versioning-and-releases)
- [License](#license)

---

## Features

- **Climate entity** with Heat / Off, a target temperature and presets (Away, Eco, Comfort, Boost).
- **TPI control** from the indoor and outdoor temperature, switching the pump in time cycles.
- **Water safety zones**: pump forced on when too hot or when the water sensor fails or goes silent,
  off when the water is too cold or the fire is dying, with a release margin after an overheat.
- **Water trend (°C/h)** calculated inside the integration. No extra sensor needed.
- **Fire status**, **Add logs** and **Logs needed in** (a forecast), with an optional flue sensor.
- **Logs added** button, **auto-tune** and **fuel statistics** (today and 7 days).
- **Notifications** to your phone **and Telegram**, plus a Home Assistant **event** for your own automations.
- **Pump exercise** so the pump does not seize when it is not used.
- **Overheat forecast**: an early warning when the water is rising fast.
- **Daily summary and statistics** (burn time, pump runtime, fire starts, highest temperatures) and a **chimney cleaning reminder**.
- A **dashboard card** that comes with the integration: a drawn wood stove with the water jacket, the flue sensor and the pump, gauges, status and buttons.
- **Night schedule** that switches the preset automatically.
- **Heat delivered estimate** from an optional return sensor and the pump flow rate.
- **One place for settings**: a menu in the integration's Settings. The dashboard only shows live values.
- **Diagnostics download**, English and Romanian settings, and automated tests.

## How it works

Every cycle (default 10 minutes) the integration calculates what share of the cycle the pump
should run:

```
on % = coef_int × (target − indoor) + coef_ext × (target − outdoor)      (limited to 0–100 %)
```

A cold room or a cold outdoor temperature gives a higher percentage. At 60 % the pump runs
6 minutes of every 10. A minimum on/off time prevents tiny pulses.

Before TPI is applied, the **water temperature** puts the stove in one of four zones:

| Zone | Condition | Pump |
|------|-----------|------|
| **hot** | water ≥ *forced-on* temperature, **or the water sensor is unavailable or silent**, **or the ESP safety lock is on** | forced **on** all cycle |
| **cold** | water < *pump-off* temperature | **off** |
| **cooling** | water trend ≤ *cooling trend* while water < *cooling water temp*, **and with a flue sensor the flue is low too** | **off** (fire is dying, don't drain the jacket) |
| **ok** | everything else | TPI decides |

After an overheat the zone stays *hot* until the water is *release margin* degrees below the limit
(default 3 °C), so the pump does not switch on and off around the limit. If the indoor or outdoor
sensor is unavailable the pump stays off (unless the zone is *hot*).

## Requirements

- Home Assistant **2024.8** or newer. It is developed and tested on **2026.11 and newer**; on older versions it uses the older climate properties but has not been tested there, please report problems.
  The icon needs 2026.3 or newer and shows nothing on older versions.
- A **water jacket temperature sensor** (for example a DS18B20 on the outlet pipe).
- An **indoor** and an **outdoor** temperature sensor in Home Assistant.
- A controllable entity for the pump: a **switch** (for example an ESPHome relay), an **input boolean**, a **light** or a **fan**. A *binary sensor* cannot be used, because it is read-only.
- Optional: a **flue / chimney temperature sensor**, a **return pipe temperature sensor**, and the binary sensor of your **ESP safety lock**.

An example ESPHome configuration is in [`examples/cazan.yaml`](examples/cazan.yaml). It uses an ESP8266
with two DS18B20 sensors, a MAX6675 thermocouple and a relay, and includes a safety lock that works
without Wi-Fi or Home Assistant, with adjustable on and off temperatures. Adjust the pins and sensor addresses to your hardware.

## Installation

First check your Home Assistant version (**Settings → About**). Home Assistant **2026.11** built HACS into the core under a new name, the **Marketplace**, so the
way to install depends on your version:

| Your Home Assistant | Install with | One-click button |
|---------------------|--------------|------------------|
| **2026.11 or newer** | the built-in **Marketplace** (**Settings → Marketplace**) | [![Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=raul811&repository=stove_tpi&category=integration) |
| **2026.10 or older** | **HACS** (the Home Assistant Community Store) | [![HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=raul811&repository=stove_tpi&category=integration) |

The buttons use [My Home Assistant](https://my.home-assistant.io/): the first time it asks for the address of your Home Assistant, then it opens
the right page in your own instance.

### Home Assistant 2026.11 or newer: Marketplace

1. Press the **Marketplace** button above. Home Assistant opens this repository in **Settings → Marketplace**.
2. Press **Download** and choose the newest version.
3. **Restart Home Assistant.**
4. Go to **Settings → Devices & Services → Add Integration → Stove TPI Controller**.

If the button does not open the repository, go to **Settings → Marketplace**, add `https://github.com/raul811/stove_tpi` as a custom repository with the
category **Integration**, and download it from the list. If you already had HACS, Home Assistant moved it to the Marketplace by itself on the first start of 2026.11,
and what you installed before is still there.

### Home Assistant 2026.10 or older: HACS

1. You need HACS first. If you do not have it, install it with the [HACS download guide](https://www.hacs.xyz/docs/use/download/download/)
   (on Home Assistant OS the [add-on shortcut](https://my.home-assistant.io/redirect/supervisor_addon/?addon=cb646a50_get&repository_url=https%3A%2F%2Fgithub.com%2Fhacs%2Faddons) installs it).
2. Press the **HACS** button above. If it does not open the repository, in HACS open the three-dot menu → **Custom repositories**, add
   `https://github.com/raul811/stove_tpi` with the category **Integration**.
3. Open **Stove TPI Controller** in HACS, press **Download**, then **restart Home Assistant**.
4. Go to **Settings → Devices & Services → Add Integration → Stove TPI Controller**.

When you later update Home Assistant to 2026.11, the integration keeps working and updates then come through the Marketplace.

### Manual

1. Download `stove_tpi.zip` from the [latest release](https://github.com/raul811/stove_tpi/releases/latest).
2. Unzip it into `config/custom_components/stove_tpi/`.
3. Restart Home Assistant, then add the integration as above.

## Settings

The first setup form asks for the sensors, the pump and the basics. Everything is changed later in
**Settings → Devices & Services → Stove TPI Controller → Configure**, a menu with these pages.
Each field has a description, and nothing is stored until you choose **Save and close**.

| Page | What is in it | Required? |
|------|---------------|-----------|
| **Sensors and pump** | Indoor, outdoor and water sensor, flue sensor, pump, ESP safety lock sensor | Indoor, outdoor, water and pump are **required**. Flue and lock are *optional* |
| **Thermostat (TPI) and presets** | Cycle length, trend window, minimum on/off time, coefficients, the four preset temperatures | All required, with defaults |
| **Water safety** | Pump-off and forced-on water temperatures, overheat release margin, cooling cut-off, sensor-stale time, pump exercise | All required, with defaults |
| **Fire and add logs** | Flue threshold, no-flue trend and water temperature, wait time, auto-tune | All required, with defaults |
| **Notifications** | Notification service, which events to send, persistent notification | Service is *optional* |
| **Night schedule** | On/off, start, end, night preset | All required, with defaults |
| **Heat delivered** | Return sensor, flow rate | Return sensor is *optional*, flow rate 0 = off |

Changes to thresholds, notifications and the schedule apply **immediately**. Changing a sensor, the
pump, the cycle or a preset reloads the integration.

## Entities

All entities belong to one device called **Stove**. Entity IDs depend on your names; these are the usual
ones. The device page only shows live values and the Logs added button. Nothing there changes a setting.

| Entity | Type | Purpose |
|--------|------|---------|
| `climate.stove` | climate | Thermostat with Heat / Off, target temperature and presets |
| `sensor.stove_water_temperature` | sensor | Water jacket temperature |
| `sensor.stove_water_trend` | sensor | Water temperature trend in °C/h |
| `sensor.stove_outdoor_temperature` | sensor | Outdoor temperature used by TPI |
| `sensor.stove_flue_temperature` | sensor | Flue temperature (only with a flue sensor) |
| `sensor.stove_pump_on_percent` | sensor | Share of the cycle the pump runs (TPI result, %) |
| `sensor.stove_pump_reason` | sensor | Why the pump is on or off: `tpi`, `overheat protection`, `water sensor failed`, `ESP safety lock active`, `water too cold`, `stove cooling down`, `pump exercise`, `off` |
| `sensor.stove_safety_zone` | sensor | `ok`, `hot`, `cold` or `cooling` |
| `sensor.stove_fire_status` | sensor | `out`, `heating_up`, `burning`, `add_logs`, `overheating`, `unknown` |
| `sensor.stove_logs_needed_in` | sensor | Forecast: minutes until logs are needed |
| `binary_sensor.stove_add_logs` | binary sensor | **On** when the fire is low and the house needs heat |
| `binary_sensor.stove_pump_running` | binary sensor | The pump is physically on |
| `binary_sensor.stove_water_sensor_problem` | binary sensor | The water sensor is unavailable or silent |
| `binary_sensor.stove_water_temperature_high` | binary sensor | The water jacket is above its alert limit |
| `binary_sensor.stove_water_temperature_critical` | binary sensor | The water jacket is above the critical limit (default 75 °C) |
| `binary_sensor.stove_flue_gas_temperature_high` | binary sensor | The flue gas is above its alert limit (only with a flue sensor) |
| `binary_sensor.stove_esp_safe_mode` | binary sensor | The ESP safety lock is on (only with the lock sensor) |
| `button.stove_logs_added` | button | Press it when you add logs |
| `sensor.stove_last_fire_started` | sensor | When the stove was last lit after being out |
| `sensor.stove_last_logs_added` | sensor | Time of the last refuel, average interval, suggestions |
| `sensor.stove_logs_added_today`, `sensor.stove_logs_added_7_days` | sensor | Fuel statistics |
| `sensor.stove_burn_time_today`, `sensor.stove_pump_runtime_today`, `sensor.stove_max_water_today`, `sensor.stove_max_flue_today`, `sensor.stove_fire_starts_today` | sensor | Statistics of today (they start again at midnight) |
| `sensor.stove_burn_hours_since_chimney_cleaning` | sensor | Burning hours since you pressed *Chimney cleaned* |
| `sensor.stove_overheat_in` | sensor | Forecast: minutes until the water reaches the forced-on temperature (only while it rises fast) |
| `button.stove_chimney_cleaned` | button | Press it after you cleaned the chimney |
| `sensor.stove_return_temperature`, `sensor.stove_temperature_difference`, `sensor.stove_heat_power_estimate`, `sensor.stove_heat_delivered_estimate` | sensor | Only with a return sensor, see [Heat delivered estimate](#heat-delivered-estimate) |

The main values are also attributes of `climate.stove` (`reason`, `on_percent`, `safety_zone`, `water_temperature`,
`water_trend_per_hour`, `outdoor_temperature`, `fire_status`, `logs_eta_min`, `esp_safe_mode`, `schedule_active`).

## Tuning

Open **Configure** on the integration. Each field has a description.

| Setting | Default | Range | Meaning |
|---------|---------|-------|---------|
| Indoor coefficient | 0.6 | 0–5 | How strongly the room error drives the pump |
| Outdoor coefficient | 0.01 | 0–1 | How strongly the outside error drives the pump |
| Pump off below water temp | 45 °C | 30–60 | Below this the pump is off (cold water would cool the house) |
| Pump forced on above water temp | 65 °C | 50–70 | Above this the pump always runs |
| Overheat release margin | 3 °C | 0–10 | After an overheat the pump runs until the water is this far below the limit |
| Cooling cut-off trend | −20 °C/h | −60–0 | Water falling at least this fast means the fire is dying |
| Cooling cut-off below water temp | 55 °C | 40–70 | The cooling cut-off only applies under this water temperature |
| Overheat forecast | 15 min | 0–60 | Early warning when the water will reach the forced-on temperature within this time (0 = off) |
| Chimney cleaning every | 0 h | 0–2000 | Reminder after this many burning hours (0 = off) |
| Water high alert (warning) | 65 °C | 0–90 | Warning message when the water jacket reaches this, repeated while it stays above (0 = off) |
| Warning alert repeat | 30 min | 5–240 | How often the warning is repeated (water and flue) |
| Critical water alert | 75 °C | 0–95 | Critical message at once, then repeated while it is not cooling down (0 = off) |
| Critical alert repeat | 10 min | 1–60 | How often the critical message is repeated |
| Flue gas high alert | 150 °C | 0–400 | Event and message when the flue gas reaches this (0 = off) |
| Water sensor stale after | 5 min | 0–60 | No report for this long counts as a failed sensor (0 = off) |
| Pump exercise every | 3 days | 0–30 | Runs the pump one minute if it was idle this long (0 = off) |
| Fire start flue temp | 60 °C | 0–200 | Flue above this after the stove was out = fire started (0 = off) |
| Fire start water trend (no flue sensor) | 10 °C/h | 0–60 | Water rising this fast after the stove was out = fire started (0 = off) |
| Fire low below flue temp | 90 °C | 30–300 | Flue under this means the fire is low |
| Add logs trend (no flue sensor) | −5 °C/h | −60–0 | Used only without a flue sensor |
| Add logs below water temp (no flue sensor) | 58 °C | 40–70 | Used only without a flue sensor |
| Wait before add logs | 10 min | 0–30 | Condition must last this long before "add logs" turns on |

**Tuning the TPI:** start with the defaults and change one value a day.

- Room reaches the target too slowly → raise the **indoor coefficient**.
- Pump keeps running long after the room is warm → lower the **outdoor coefficient**.
- Pump clicks too often → raise the **minimum on/off time** or the **cycle length**.

Set **Pump forced on above water temp** a few degrees below any hardware safety lock, so the integration
acts first.

## Add logs, logs soon and fuel statistics

The **Add logs** sensor turns on when:

1. the mode is **Heat** and the room is below the target, **and**
2. the fire is low **after it was clearly hotter**, which means:
   - **with a flue sensor:** the flue is below *Fire low below flue temp*, and in the last 2 hours it was at least 30 °C above that limit (so a fire that is only starting never counts), or
   - **without one:** the water is falling faster than the *Add logs trend* while below the *Add logs below water temp*, **and**
3. the condition has lasted at least *Wait before add logs* (default 10 minutes), **and**
4. at least 30 minutes have passed since the previous alert ended.

It turns off again when the flue climbs about 15 °C above the threshold, or when you press **Logs added**.
With a flue sensor, if the flue falls below 40 °C the status becomes **out** even while the water is still warm.

**Set *Fire low below flue temp* from your own stove.** Look at the flue temperature when you usually add logs (the sensor's history
graph shows it) and put the limit about 10 °C above it. The fire must have been 30 °C above this limit to count as "was hot", so the limit
must not be higher than your normal flue peak minus 30.

**Logs needed in** is a forecast. It takes how fast the flue (or the water, without a flue sensor) is cooling and
estimates the minutes until the threshold. You also get a *logs soon* message when it is 10 minutes away.

### Using the "Logs added" button

Press **Logs added** every time you put logs on the fire. It:

- records the flue temperature, water temperature and trend at that moment,
- clears the "add logs" state and stays quiet for 10 minutes,
- updates **Last logs added** (average time between refuels and a **suggested** flue threshold: the typical
  flue temperature when you pressed, plus 10 °C),
- feeds **Logs added today** and **Logs added (7 days)**.

### Auto-tune

Turn on **Auto-tune add logs** in the Settings (Fire and add logs). After at least 3 presses, every press moves
the threshold half-way toward the suggestion. The new value is saved in the Settings, where you can read or
change it. Turn auto-tune off when you are happy with the value.

## Notifications, Telegram and events

Messages are sent from the Settings (**Notifications** page). You can use any mix of these, they all receive the same message:

| Field | What to enter |
|-------|---------------|
| **Notification service** | A phone: `notify.mobile_app_my_phone` (Companion app). Telegram: `telegram_bot.send_message`. Several services separated by commas |
| **Notification entities** | Notify entities, such as the ones the Telegram bot integration creates for every allowed chat (for example `notify.telegram_bot_chat`) |
| **Telegram chat IDs** | Only with `telegram_bot.send_message`: chat IDs separated by commas. Empty uses the bot's first allowed chat |

Each message has an emoji in its title (🔥 add logs, ⏳ logs soon, 🌡️ overheating, 🛡️ ESP safe mode, ⚠️ sensor failed, 💨 fire is out).
Choose which events are sent. The same kind of message is sent at most every 30 minutes (the warning follows its own repeat setting, the critical alert every 10 minutes). You can also create a persistent
notification inside Home Assistant.

| Event | Sent when |
|-------|-----------|
| **Fire started** | You lit the stove again after it was out for a while, for example in the morning |
| **Add logs** | The fire is low and the house needs heat |
| **Logs needed soon** | The forecast says logs are needed in about 10 minutes |
| **Overheating** | The water reached the forced-on temperature |
| **Overheat forecast** | The water is rising fast and will reach the forced-on temperature soon (see [Overheat forecast](#overheat-forecast)) |
| **Daily summary** | Once a day at the time you set (see [Daily summary and statistics](#daily-summary-and-statistics)) |
| **Maintenance reminder** | The chimney cleaning hours are reached |
| **Flue gas temperature high** | The flue gas reached its alert limit (see [High temperature alerts](#high-temperature-alerts)) |
| **Water jacket temperature high** | **Warning:** the water jacket went above the warning limit (default 65 °C), repeated every 30 minutes while it stays above |
| **Water jacket critical** | The water jacket went above the critical limit (default 75 °C), then repeated every 10 minutes while it is not cooling down (see [Critical water alert](#critical-water-alert)) |
| **ESP safe mode** | The ESP safety lock turned on |
| **Water sensor failed** | The water sensor is unavailable or has stopped reporting |
| **Fire is out** | The fire went out |

### Sending messages to Telegram

1. Set up the **Telegram bot** integration in Home Assistant (create a bot with @BotFather and add its token).
2. Allow your chat: **Settings → Devices & services → Telegram bot → Add allowed chat ID**. Get your ID by sending any
   message to @id_bot. Group chat IDs are negative numbers.
3. In this integration's Settings → **Notifications**, use one of two ways:
   - **Easiest:** under *Notification entities* pick the Telegram notify entity of your chat (for example `notify.telegram_bot_chat`).
   - **Or:** type `telegram_bot.send_message` in *Notification service* and, if you have several chats, the chat IDs in *Telegram chat IDs*.
4. Press **Logs added** or wait for an event, and check that the message arrives. If you have more than one Telegram bot,
   use the notify entity method, because it is bound to one bot and one chat.

### The `stove_tpi_notification` event

Every one of these moments **always** fires a Home Assistant event, even if you set no notification service,
so you can build your own automations (a voice announcement, a light, a Telegram message, ...):

```yaml
event_type: stove_tpi_notification
data:
  entry_id: 01J...        # the integration
  kind: add_logs          # fire_started | add_logs | logs_soon | overheating | overheat_soon | flue_high | water_high | water_critical | esp_safe_mode | sensor_failed | fire_out | daily_summary | maintenance
  title: Stove
  message: The fire is getting low, add logs.
  minutes: 8              # only for logs_soon
  temperature: 162.3      # only for flue_high, water_high and fire_started (flue, when there is a flue sensor)
  trend: 14               # only for fire_started without a flue sensor (water °C/h)
  threshold: 150          # only for flue_high and water_high
  state: high             # only for flue_high and water_high: high | normal
```

```yaml
alias: Stove - say it out loud
trigger:
  - platform: event
    event_type: stove_tpi_notification
    event_data:
      kind: add_logs
action:
  - service: tts.speak
    target:
      entity_id: tts.home_assistant_cloud
    data:
      media_player_entity_id: media_player.living_room
      message: "{{ trigger.event.data.message }}"
```

## Fire started (morning start)

When you light the stove again, for example in the morning, you get a **Fire started** event and message.

- **With a flue sensor:** it fires when the flue gas rises above *Fire start flue temp* (default 60 °C).
- **Without one:** it fires when the water rises faster than *Fire start water trend* (default 10 °C/h).
- The stove must have been out for at least **10 minutes** first, so adding logs or a flicker of the fire is not counted.
- It is also not triggered by a Home Assistant restart while the fire is already burning.
- **Last fire started** shows when it last happened, and the same time is the attribute `last_fire_start` of the thermostat.

The event is `stove_tpi_notification` with `kind: fire_started`. Use it in your own automations, for example to switch on the
hallway light, announce it on a speaker, or set the thermostat to Heat:

```yaml
alias: Stove - lit in the morning
trigger:
  - platform: event
    event_type: stove_tpi_notification
    event_data:
      kind: fire_started
action:
  - service: climate.set_hvac_mode
    target:
      entity_id: climate.stove
    data:
      hvac_mode: heat
```

If you saved the **Notifications** page before this version, tick **Fire started** there.

## High temperature alerts

The water has **two levels**, and the flue gas has a warning level:

| Level | Setting | Default | Message | Repeated |
|-------|---------|---------|---------|----------|
| **Warning**: water above this | *Water high alert* | **65 °C** | "Warning: the water jacket is 66 °C, above the limit of 65 °C." | every **30 minutes** while it stays above |
| **Critical**: water above this | *Critical water alert* | **75 °C** | "The water jacket is at 76 °C, above the critical limit of 75 °C. Close the air supply..." | every **10 minutes** while it is not cooling down (see [Critical water alert](#critical-water-alert)) |
| **Warning**: flue gas above this | *Flue gas high alert* | 150 °C | "Warning: the flue gas is 162 °C, above the limit of 150 °C." | every 30 minutes while it stays above |

Set the **Water safety** page of the Settings: *Water high alert*, *Critical water alert*, *Flue gas high alert*, and the repeat times (*Warning alert repeat*,
*Critical alert repeat*). A limit of **0** turns that alert off. Keep the critical limit above the warning limit.

What happens when a temperature goes above a warning limit:

- a message goes to your phone and Telegram at once, then **a reminder every 30 minutes** while it stays above, for example
  *"Warning: the water jacket is still 67 °C (limit 65 °C) after 60 minutes."*,
- a `stove_tpi_notification` event fires (`kind: water_high` or `flue_high`, `state: high`, with the `temperature` and the `threshold`),
- the **Water temperature high** or **Flue gas temperature high** binary sensor turns on,
- if the temperature drops and rises again within the repeat time, the second crossing only fires the event (no second message), so you are not
  messaged twice in 30 minutes.

The alert clears when the temperature drops 3 °C below the limit. Then a `state: normal` event fires (events only, no message)
and the binary sensor turns off. Use the binary sensors or the events in your own automations, for example to flash a light or to
open a window vent.

> **How often will the warning message come?** That depends on your stove. If the water goes above the warning limit every day, you get a message
> every 30 minutes while it is above. On a 15-day recording of a stove that reached 65 °C every day, a 65 °C warning meant about 8 messages a day.
> To get fewer messages, raise the warning limit (68 °C gave about 2 a day), raise *Warning alert repeat*, or use only the critical alert.

```yaml
alias: Stove - flue gas too hot
trigger:
  - platform: event
    event_type: stove_tpi_notification
    event_data:
      kind: flue_high
      state: high
action:
  - service: light.turn_on
    target:
      entity_id: light.hallway
    data:
      color_name: red
      flash: long
```

If you saved the **Notifications** page before this version, tick the two new event kinds there, because your saved list does not
include them.

## Critical water alert

The most serious water alert. When the water jacket goes **above 75 °C** (setting *Critical water alert*, 0 = off) you get a message at once:
*"The water jacket is at 76 °C, above the critical limit of 75 °C. Close the air supply and open the radiator valves."*

Then, **every 10 minutes** (setting *Critical alert repeat*) the integration checks again:

- **Still hot and not cooling down** (the water is not falling by at least 3 °C/h): you get another message, for example
  *"The water jacket is still at 77 °C after 20 minutes and is not cooling down."*
- **Cooling down:** no message, so you are not bothered while it comes down. The event still fires with `state: cooling`.
- **Back below the limit** (3 °C under it): one all-clear message, *"The water jacket is back to 72 °C, below 75 °C."*

Events: `stove_tpi_notification` with `kind: water_critical` and `state: high`, `cooling` or `normal`, plus `temperature` and `threshold`.
The **Water temperature critical** binary sensor is on while the alert is active. This alert is not held back by the usual 30-minute limit between messages.
Keep it above *Water high alert* and above *Pump forced on above water temp*, so the earlier alerts come first. Tick **Water jacket critical** in the
Notifications page if you saved it before.

On a 15-day recording of a real stove, it fired once (water 76.7 °C on Dec 14): a first message at 75 °C, a reminder 10 minutes later while it was still
rising, and an all-clear 21 minutes after the first message.

## Overheat forecast

Set in the Settings (**Water safety**, *Overheat forecast*, default 15 minutes, 0 = off). When the water is within 12 °C of the forced-on
temperature and rising by at least 15 °C/h, the integration works out how long it needs to reach it. If that is within the forecast time and
the forecast holds for **5 minutes**, you get one message, for example *"The water is rising fast and will reach 65 °C in about 12 minutes. Close
the air supply or open the radiator valves."* The **Overheat in** sensor shows the forecast live. It is sent **once per heating cycle** and re-armed when
the water falls 10 °C below the limit. It is a forecast from the current trend, so it can be wrong: on a 15-day recording it was right about two
times out of three.

## Daily summary and statistics

Turn on **Daily summary** in the Settings (Notifications) and choose the time (default 22:30). You get one message a day, for example:
*"Today: burned 6.2 h, 2 fire start(s), 3 refuel(s), pump ran 4.1 h, max water 69 °C, max flue 133 °C, about 11.4 kWh to the radiators."* (the
kWh part needs the return sensor and the flow rate). The same numbers are available all day as sensors: **Burn time today**, **Pump runtime today**,
**Max water today**, **Max flue today** and **Fire starts today**. They start again at midnight.

## Chimney cleaning reminder

The integration counts the hours the stove burns. Set *Chimney cleaning every* in the Settings (Fire and add logs), for example 150 hours, and
you get a **Maintenance reminder** when that many hours have passed. After you clean the chimney, press **Chimney cleaned**. The count starts again from zero.
The **Burn hours since chimney cleaning** sensor shows where you are.

## Safety features

- **Water sensor stale detection:** if the water temperature is not reported for the *stale* time (default 5 minutes),
  the sensor counts as failed. The pump is forced on, **Water sensor problem** turns on and you get a message.
- **Overheat release margin:** after an overheat the pump keeps running until the water is a few degrees below the limit.
- **Pump exercise:** if the pump has not run for the set number of days (default 3), it runs for one minute. Useful in
  summer. It is skipped while the stove is in the *hot* zone and it never stops a pump that the zone is forcing on.

## ESP safe mode

If your ESP controller has its own safety lock (see [`examples/cazan.yaml`](examples/cazan.yaml): pump forced on at
the "Safety lock ON at" temperature, 70 °C by default, or when the water sensor fails), pick its binary sensor in
the optional **ESP safety lock sensor** field.

While the lock is on, even if the thermostat is **Off**:

- `binary_sensor.stove_esp_safe_mode` turns on,
- the pump reason is *ESP safety lock active*, the safety zone is `hot` and the fire status is `overheating`,
- the thermostat shows *heating* while the pump runs,
- the integration never tries to switch the pump off, so it does not fight the ESP.

Without this field the integration does not know about the ESP's lock. The ESP still protects the stove,
but the thermostat can show *off* while the pump is running.

## Night schedule

In the Settings (Night schedule) turn the schedule on and set the start, the end and the night preset
(default 22:00 to 06:00, Eco). Every day the thermostat switches to the night preset at the start and returns to
the previous preset or temperature at the end. If you change the preset yourself during the night, the schedule
leaves it alone.

## Heat delivered estimate

Optional. Put a temperature sensor on the **return pipe** (the water coming back from the radiators) and set the
**radiator flow rate** in litres per minute (see the pump label). While the pump runs, the integration estimates

```
power (kW) = flow (L/min) × (water temperature − return temperature) × 4.186 / 60
```

and adds it up into **Heat delivered (estimate)** in kWh, which you can use in the Energy dashboard. It is an
estimate: the water jacket temperature is used as the supply temperature.

## Presets

| Preset | Default |
|--------|---------|
| Away | 15 °C |
| Eco | 18 °C |
| Comfort | 21 °C |
| Boost | 23 °C |

Choosing a preset sets the target. Changing the temperature by hand switches back to *none*.
The last mode, target and preset are restored after a restart.

## Dashboard card

<p align="center"><img src="docs/card-preview.png" alt="The Stove TPI card: burning, critical and cold" width="640"></p>

The integration ships its own card, **Stove TPI**. There is nothing to download or add as a resource: Home Assistant loads it by itself when the integration
starts (restart, then hard-refresh the browser or the app once).

**Add it:** edit a dashboard → **Add card** → search **Stove TPI**, choose your thermostat (for example `climate.stove`) and save. Or in YAML:

```yaml
type: custom:stove-tpi-card
entity: climate.stove          # the thermostat of the integration
```

**What the card shows**

- **A drawn wood stove** with a glass door and a flame that grows and shrinks with the fire, the **chimney pipe with the flue sensor** (temperature on a tag),
  the **water jacket tank** with its sensor (temperature on a tag, the colour follows the temperature), the supply and return pipes, the **circulation pump**
  (the impeller turns and the water flows only while the pump is on, with the percentage under it) and the **radiator**. The outdoor and indoor temperature are in the corner.
- **Big alert bars**, only when they are true: critical water temperature, water warning, flue warning, ESP safe mode, water sensor problem, add logs.
- **Two gauges** (water jacket and flue gas) with coloured zones that follow your settings: blue (cold), green (normal), yellow (warning), red (critical).
- **The important numbers:** water trend, pump and why, safety zone, logs needed in, overheat forecast, burned and pump hours today, highest temperatures, fire starts,
  logs today, last logs, last fire, chimney hours and the heat delivered.
- **Two buttons:** **Logs added** and **Chimney cleaned** (asks to confirm).
- Tap the thermostat, a sensor tag, a gauge or a number to open its history. The card follows your language (English or Romanian).

| Option | Default | |
|--------|---------|--|
| `entity` | required | The thermostat of the integration |
| `name` | thermostat name | Title of the card |
| `show_scene` | `true` | The picture of the stove |
| `show_gauges` | `true` | The two gauges |
| `show_stats` | `true` | The numbers |
| `show_buttons` | `true` | The two buttons |

The card finds the sensors itself through the thermostat (the attribute `card_entities`), so it keeps working if you rename an entity. Without a flue sensor the flue
tag and gauge are hidden.

[`examples/dashboard.yaml`](examples/dashboard.yaml) is a complete dashboard page: the card, the thermostat and a 12-hour graph.
Paste it in **Settings → Dashboards → Add dashboard → Edit → three dots → Raw configuration editor**.

## Safety

- **The integration only works while Home Assistant is running.** If HA or Wi-Fi goes down, nothing
  here protects the stove. Put an overheat rule in the controller itself (see the ESPHome safety lock
  in [`examples/cazan.yaml`](examples/cazan.yaml)).
- Install a **mechanical thermal relief valve** on the water jacket. Never rely on software alone.
- A failed or silent water sensor is treated as **hot**, so the pump runs. That is the safe state for a
  stove that cannot be switched off.
- Do not control the same pump from anything else (another thermostat, automation or timer).
- The overheat setting is limited to 50–70 °C on purpose, and it can only be changed in the integration's Settings, not from the dashboard.

## First-day test plan

1. **Cold stove:** add the integration, set Heat. `reason` should be *water too cold* and the pump off.
2. **TPI check (cold):** temporarily set *Pump off below water temp* to 30 °C and the target 3 °C above the room.
   `on_percent` should rise and the pump should run part of each cycle. Put the setting back to 45 °C.
3. **Overheat rule (stove lit, supervised):** when the water is about 50 °C, lower *Pump forced on above water temp*
   to 50 °C. `reason` should become *overheat protection*. Put it back afterwards.
4. **Cooling rule:** as the fire dies, `water_trend_per_hour` should go negative and the pump should stop
   when it passes the cooling threshold.
5. **Sensor failure:** disable the water sensor entity for a minute. The pump should switch on and you should get a
   *water sensor failed* message.
6. **Notifications:** press **Logs added** and watch the `stove_tpi_notification` events in
   Developer Tools → Events (listen to `stove_tpi_notification`).
7. Watch `reason`, `safety_zone` and the water temperature for the first hour of the first real day.

## Troubleshooting

| Problem | Check |
|---------|-------|
| Pump never runs | `reason` and `safety_zone` on the climate entity. *water too cold* means the water is under the pump-off temperature |
| Pump runs all the time | Water above the forced-on temperature, the water sensor is unavailable or silent, or the ESP lock is on |
| HA shows the pump off but it runs | The relay is inverted. Fix it in the ESPHome pin configuration (see the example) |
| Pump list is empty in the setup form | Use version 1.1.1 or newer |
| The Marketplace button does nothing | Open My Home Assistant once and enter the address of your instance, or add the repository by hand as described in Installation |
| `water_trend_per_hour` is empty | Wait about half of the trend window after a restart for enough data |
| "Add logs" never turns on | Mode must be Heat and the room below the target. Check the flue threshold against real flue temperatures |
| "Add logs" turns on too early | Lower *Fire low below flue temp*, or raise *Wait before add logs* |
| "Add logs" never turns on although the fire is low | The fire must have been 30 °C above *Fire low below flue temp* within the last 2 hours. Lower that setting if your flue never gets that hot |
| Too many "overheat forecast" messages | Set *Overheat forecast* to 10, or to 0 to turn it off |
| No phone message | Check the service name (Developer Tools → Actions, search `notify`) and that the event kind is ticked |
| No "fire started" message | Needs the stove to be out for 10 minutes first. Check *Fire start flue temp* against your real flue temperature when lit. Tick the event kind in Notifications |
| No Telegram message | The chat ID must be allowed in the Telegram bot integration. With several bots use the notify entity. Test the entity in Developer Tools → Actions (`notify.send_message`) |
| Icon not shown | Needs Home Assistant 2026.3 or newer. Restart and hard-refresh the browser |
| The card shows "Custom element doesn't exist" | Restart Home Assistant, then hard-refresh the browser or clear the app cache (Companion app: Settings → Companion app → Debugging → Reset frontend cache). Check that the integration is set up |
| The card shows "Entity not found" | Choose the thermostat of the integration (it has the attribute `card_entities`) |
| "Water sensor problem" appears often | The sensor reports rarely. Raise *Water sensor stale after* or set it to 0 |

Logs: enable debug logging with

```yaml
logger:
  logs:
    custom_components.stove_tpi: debug
```

## Icon and branding

The integration ships its own icon and logo in `custom_components/stove_tpi/brand/` (`icon.png`, `logo.png`, their `@2x`
versions and a dark-theme logo). Home Assistant 2026.3 and newer shows them in the integration list, in the Add
Integration dialog and on the integration page, with no extra setup. Files in `docs/`:

- `docs/banner.png`: the banner at the top of this page
- `docs/social-preview.png` (1280×640): upload it in the repository's **Settings → Social preview** so links to the repo show it

Restart Home Assistant and hard-refresh the browser after an update, because the images are cached.

## Diagnostics, translations and tests

- **Diagnostics:** on the integration page choose **Download diagnostics** and attach the file to a bug report.
  The notification service name is redacted.
- **Translations:** the setup and Settings screens are in **English** and **Romanian**. Entity names stay in English.
- **Tests:** `tests/` holds automated tests (trend maths, settings limits, notification cooldown, Telegram delivery, translations, brand images, the dashboard card).
  Run them with `python -m pytest tests`. They also run on every push through GitHub Actions.

## Versioning and releases

The project uses [Semantic Versioning](https://semver.org/) (`MAJOR.MINOR.PATCH`):

- **PATCH** (2.9.2): bug fixes only
- **MINOR** (2.10.0): new features that keep working with existing setups
- **MAJOR** (3.0.0): changes that require re-adding the integration or editing configuration

The current version is in `custom_components/stove_tpi/manifest.json` and every release is listed in
[`CHANGELOG.md`](CHANGELOG.md).

**To publish a new release:**

1. Update `CHANGELOG.md` (move the *Unreleased* items into a new version section).
2. Set the same number in `custom_components/stove_tpi/manifest.json`.
3. Commit, then tag and push:

   ```bash
   git commit -am "Release 2.10.0"
   git tag v2.10.0
   git push origin main v2.10.0
   ```

4. The **Release** workflow checks that the tag matches the manifest version, builds `stove_tpi.zip` and
   creates the GitHub release. The Marketplace and HACS show the new version automatically.

## License

MIT, see [LICENSE](LICENSE).
