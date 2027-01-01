# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the
project uses [Semantic Versioning](https://semver.org/): `MAJOR.MINOR.PATCH`.

## [Unreleased]

## [2.9.1] - 2026-12-31

### Changed
- **Works on older Home Assistant versions too.** The thermostat uses the new `native_*` temperature properties on Home Assistant 2026.11 and newer and the
  old ones before that. The minimum version is now **2024.8** (it was 2026.11). Only 2026.11 and newer are tested.
- The README has one-click install buttons: the **Marketplace** (Home Assistant 2026.11 and newer, where HACS is built in) and **HACS** (2026.10 and older),
  with steps for both.
- The repository links now point to `raul811/stove_tpi`.


## [2.9.0] - 2026-12-31

### Added
- **Dashboard card `stove-tpi-card`**, shipped with the integration and loaded by Home Assistant automatically (the manifest now depends on
  `frontend` and `http`). It shows a drawn wood stove with a flame that follows the fire, the chimney pipe with the flue sensor, the water jacket with its
  sensor, the pipes, the circulation pump (turning impeller and flowing water while it runs) and the radiator; alert bars; water and flue gauges with zones
  from your settings; the main numbers; and the **Logs added** and **Chimney cleaned** buttons. English and Romanian, light and dark themes, a visual editor.
- The thermostat publishes `card_entities` (the real entity IDs, they follow renames) and `card_settings` (the limits) for the card.
- `examples/dashboard.yaml` now uses the card.

### Notes
- After updating, restart Home Assistant and hard-refresh the browser or the app once so the card is loaded.


## [2.8.0] - 2026-12-29

### Changed
- **Two water levels.** The warning (*Water high alert*) now defaults to **65 °C** (was 68) and is repeated **every 30 minutes** while the water
  stays above it. The critical alert (75 °C) is repeated every 10 minutes while it is not cooling down.
- Warning messages now start with "Warning:" and the reminder says how long it has been above the limit.
- One rule for the warning cadence: at most one message per repeat time, even if the temperature drops and rises again (the event still fires).

### Added
- **Warning alert repeat** setting (default 30 minutes, 5 to 240) for the water and flue warnings.

### Notes
- With a warning at 65 °C a stove that reaches 65 °C every day sends several messages a day. Raise the limit or the repeat time if that is too many.


## [2.7.0] - 2026-12-29

### Added
- **Critical water alert** (`water_critical`): a message when the water jacket goes above 75 °C (adjustable, 0 = off), then a
  reminder every 10 minutes (adjustable) while it is not cooling down. While it is cooling down no message is sent (the event still
  fires with `state: cooling`), and one all-clear message is sent when it is back below the limit. It is not held back by the 30-minute limit
  between messages.
- **Water temperature critical** binary sensor.

### Notes
- If you saved the Notifications page before, tick **Water jacket critical** there.


## [2.6.0] - 2026-12-28

Tuned on 15 days of real recordings from a wood stove (about 20,000 minutes of water, flue and trend data).

### Changed
- **Cooling cut-off** needs the flue to be low as well (with a flue sensor) and has a release margin. On the recordings the pump was
  cut 82 times for 10 hours instead of 226 times for 27 hours, and no longer while the fire was strong.
- **Add logs** only when the fire was clearly hotter in the last 2 hours, with one alert per 30 minutes. It no longer reacts to a fire that is
  just starting, and the flue is not required to be falling. On the recordings: about 3 alerts a day instead of about 21.
- With a flue sensor, **fire out** is detected when the flue stays below 40 °C for 10 minutes, even while the water is still warm.
- **High temperature alerts:** reminders every 30 minutes (was 10) and a new first message at most every 30 minutes. The event still fires every time.
- New defaults: *Water high alert* 68 °C (was 60), *Cooling cut-off trend* −20 °C/h (was −10), *Wait before add logs* 10 minutes (was 3).
  They apply to settings you have not saved yet.

### Added
- **Overheat forecast** (`overheat_soon`): early warning once per heating cycle, and the **Overheat in** sensor.
- **Daily summary** message (`daily_summary`) at a time you choose.
- **Statistics of today:** burn time, pump runtime, highest water and flue temperature, fire starts.
- **Chimney cleaning reminder** (`maintenance`), the **Burn hours since chimney cleaning** sensor and the **Chimney cleaned** button.
- **Phone dashboard** in `examples/dashboard.yaml`.

### Notes
- If you saved the Notifications page before, tick the new event kinds there.
- With a flue sensor, set *Fire low below flue temp* from your own stove: the fire must have been 30 °C above it in the last 2 hours for an alert.


## [2.5.0] - 2026-12-07

### Added
- **Fire started** event and message when the stove is lit again after being out for at least 10 minutes, for example in the
  morning. It uses the flue temperature (*Fire start flue temp*, default 60 °C) or, without a flue sensor, the water trend
  (*Fire start water trend*, default 10 °C/h). Both can be turned off with 0.
- **Last fire started** sensor and the `last_fire_start` attribute.

### Notes
- If you saved the Notifications page before, tick **Fire started** there.


## [2.4.0] - 2026-12-06

### Added
- **High temperature alerts** for the flue gas and the water jacket, each with its own limit in the Settings
  (*Flue gas high alert*, *Water high alert*, 0 = off). They fire a `stove_tpi_notification` event
  (`flue_high` / `water_high`, with `temperature`, `threshold` and `state`), send a phone or Telegram message,
  remind every 10 minutes while the temperature stays high, and fire a silent `state: normal` event when it clears.
- **Water temperature high** and **Flue gas temperature high** binary sensors.

### Notes
- If you saved the Notifications page before, tick the two new event kinds there.


## [2.3.0] - 2026-12-05

### Added
- **Telegram notifications:** use `telegram_bot.send_message` as the notification service (with optional chat IDs) or
  pick Telegram notify entities in the new **Notification entities** field. Any notify entity works.
- **Icon and logo** (`brand/` folder, shown by Home Assistant 2026.3+), a README banner and a GitHub social preview image.
- Emoji in the notification titles.


## [2.2.0] - 2026-12-05

### Added
- **Notifications:** pick a notify service and the events to send (add logs, logs soon, overheating, ESP safe mode,
  water sensor failed, fire is out). Each kind is sent at most every 30 minutes. Optional persistent notification.
- **`stove_tpi_notification` event** fired for every one of those moments, for your own automations.
- **Water sensor stale detection** (default 5 minutes) with a **Water sensor problem** binary sensor. A silent sensor is
  treated as failed and the pump is forced on.
- **Overheat release margin** (default 3 °C) so the pump does not switch around the overheat limit.
- **Pump exercise:** runs the pump for one minute after 3 idle days (adjustable).
- **Logs needed in** forecast sensor and a *logs soon* message.
- **Fuel statistics:** logs added today and in the last 7 days.
- **Night schedule** that switches the preset automatically.
- **Heat delivered estimate** from an optional return sensor and the flow rate (temperature difference, power and energy).
- **Settings menu** with pages (sensors and pump, thermostat, water safety, fire, notifications, night schedule, heat)
  and Save and close.
- **Romanian translation** of the setup and Settings screens.
- **Diagnostics download**, automated tests and a *Tests* GitHub workflow.

### Changed
- The Settings screen is a menu instead of one long form.
- Example ESPHome config: the safety lock's on and off temperatures are now adjustable numbers (`Safety lock ON at`, `Safety lock OFF below`), the reboot timeout is 15 minutes and the pump relay uses a standard output.

## [2.1.1] - 2026-12-05

### Fixed
- Home Assistant warnings about deprecated climate properties. The thermostat now uses
  `native_temperature_unit`, `native_current_temperature` and `native_target_temperature`
  (required from Home Assistant 2026.11, the old names stop working in 2027.11).

### Changed
- Minimum Home Assistant version is now **2026.11**.

## [2.1.0] - 2026-12-04

### Added
- Optional **ESP safety lock sensor** field. While the ESP controller's lock is on, the integration shows an
  **ESP safe mode** binary sensor, reports the zone as hot and the fire as overheating, shows the thermostat
  as heating while the pump runs, and never tries to switch the pump off, even when the thermostat is Off.

## [2.0.0] - 2026-12-03

### Changed
- **Breaking:** all tuning values (coefficients, thresholds, delays) and the auto-tune option moved from
  number/switch entities into the integration's **Settings** (Configure). The Stove device page no longer
  has a Controls/Configuration section, so nothing can be changed by accident from the dashboard.
- Thresholds and coefficients apply immediately when saved. Auto-tune now stores its new value in the Settings.
- After updating, open Configure once and re-enter any value you had changed; they start from the defaults.

### Added
- Sensors for every value that used to be only an attribute: water temperature, water trend, outdoor
  temperature, flue temperature (when configured), pump on percent, pump reason and safety zone.
- **Pump running** binary sensor.

### Removed
- The `number.*` tuning entities and the **Auto-tune add logs** switch.

## [1.1.1] - 2026-12-03

### Fixed
- The pump field in the setup form showed an empty list, so no switch could be selected.

## [1.1.0] - 2026-12-03

### Added
- The pump can now be any `switch`, `input_boolean`, `light` or `fan` entity.
- Every field in the setup form has a description, and the form states which fields are required and which are optional.

## [1.0.0] - 2026-12-03

First public release.

### Added
- `climate` entity that runs a radiator pump with a TPI (Time Proportional & Integral)
  algorithm from indoor and outdoor temperature, with Heat/Off modes.
- Water-jacket safety zones: pump forced on when the water is hot or the water sensor
  fails, pump off when the water is too cold or the stove is cooling down.
- Water temperature trend (°C/h) calculated inside the integration, no extra sensor needed.
- Presets: Away, Eco, Comfort, Boost (editable temperatures).
- Fire status sensor (`out`, `heating_up`, `burning`, `add_logs`, `overheating`) and an
  **Add logs** binary sensor, optionally using a flue/chimney temperature sensor.
- **Logs added** button, **Last logs added** sensor and an **Auto-tune add logs** switch
  that learns when you usually refuel.
- Live tuning through number entities (coefficients, thresholds, delays), kept across restarts.
- Example ESPHome configuration for the controller (`examples/cazan.yaml`).

## Release checklist

1. Move the items from `[Unreleased]` into a new `[X.Y.Z] - YYYY-MM-DD` section.
2. Set `"version": "X.Y.Z"` in `custom_components/stove_tpi/manifest.json`.
3. Commit, then tag and push: `git tag vX.Y.Z && git push origin vX.Y.Z`.
4. The *Release* workflow builds `stove_tpi.zip` and publishes the GitHub release.

[Unreleased]: https://github.com/raul811/stove_tpi/compare/v2.9.1...HEAD
[2.9.1]: https://github.com/raul811/stove_tpi/compare/v2.9.0...v2.9.1
[2.9.0]: https://github.com/raul811/stove_tpi/compare/v2.8.0...v2.9.0
[2.8.0]: https://github.com/raul811/stove_tpi/compare/v2.7.0...v2.8.0
[2.7.0]: https://github.com/raul811/stove_tpi/compare/v2.6.0...v2.7.0
[2.6.0]: https://github.com/raul811/stove_tpi/compare/v2.5.0...v2.6.0
[2.5.0]: https://github.com/raul811/stove_tpi/compare/v2.4.0...v2.5.0
[2.4.0]: https://github.com/raul811/stove_tpi/compare/v2.3.0...v2.4.0
[2.3.0]: https://github.com/raul811/stove_tpi/compare/v2.2.0...v2.3.0
[2.2.0]: https://github.com/raul811/stove_tpi/compare/v2.1.1...v2.2.0
[2.1.1]: https://github.com/raul811/stove_tpi/compare/v2.1.0...v2.1.1
[2.1.0]: https://github.com/raul811/stove_tpi/compare/v2.0.0...v2.1.0
[2.0.0]: https://github.com/raul811/stove_tpi/compare/v1.1.1...v2.0.0
[1.1.1]: https://github.com/raul811/stove_tpi/compare/v1.1.0...v1.1.1
[1.1.0]: https://github.com/raul811/stove_tpi/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/raul811/stove_tpi/releases/tag/v1.0.0
