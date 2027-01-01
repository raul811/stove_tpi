"""Climate entity: TPI control of a radiator pump fed by a wood stove."""
from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityFeature,
    HVACAction,
    HVACMode,
)
from homeassistant.components.climate.const import (
    PRESET_AWAY,
    PRESET_BOOST,
    PRESET_COMFORT,
    PRESET_ECO,
    PRESET_NONE,
)
from homeassistant.const import ATTR_TEMPERATURE, STATE_UNAVAILABLE, STATE_UNKNOWN, UnitOfTemperature
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.event import async_call_later, async_track_state_change_event, async_track_time_interval
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.util import dt as dt_util

from .const import *
from .trend import TrendCalculator

_LOGGER = logging.getLogger(__name__)


# Home Assistant 2026.11 renamed the temperature properties of climate entities (native_*).
# Older versions only know the old names, so the integration supports both.
_NATIVE_API = hasattr(ClimateEntity, "native_current_temperature") or hasattr(ClimateEntity, "_attr_native_temperature_unit")


def _setting(key):
    """Read a live setting from the hub (changed in the integration's Configure screen)."""
    return property(lambda self: float(self._hub.settings[key]))


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([StoveTpiClimate(entry, hass.data[DOMAIN][entry.entry_id])])


class StoveTpiClimate(ClimateEntity, RestoreEntity):
    _attr_has_entity_name = True
    _attr_name = None
    if _NATIVE_API:
        _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    else:
        _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_hvac_modes = [HVACMode.HEAT, HVACMode.OFF]
    _attr_preset_modes = [PRESET_NONE, PRESET_AWAY, PRESET_ECO, PRESET_COMFORT, PRESET_BOOST]
    _attr_supported_features = (
        ClimateEntityFeature.TARGET_TEMPERATURE
        | ClimateEntityFeature.PRESET_MODE
        | ClimateEntityFeature.TURN_ON
        | ClimateEntityFeature.TURN_OFF
    )
    _attr_min_temp = 5
    _attr_max_temp = 30
    _attr_target_temperature_step = 0.5

    _ci = _setting(CONF_COEF_INT)
    _ce = _setting(CONF_COEF_EXT)
    _min_w = _setting(CONF_MIN_WATER)
    _max_w = _setting(CONF_MAX_WATER)
    _release = _setting(CONF_OVERHEAT_RELEASE)
    _stale_min = _setting(CONF_STALE_MIN)
    _exercise_days = _setting(CONF_EXERCISE_DAYS)
    _flow = _setting(CONF_FLOW)
    _water_high = _setting(CONF_WATER_HIGH)
    _flue_high = _setting(CONF_FLUE_HIGH)
    _start_flue = _setting(CONF_START_FLUE)
    _start_trend = _setting(CONF_START_TREND)
    _overheat_forecast = _setting(CONF_OVERHEAT_FORECAST)
    _high_remind = _setting(CONF_HIGH_REMIND)
    _water_critical = _setting(CONF_WATER_CRITICAL)
    _critical_remind = _setting(CONF_CRITICAL_REMIND)
    _chimney_hours = _setting(CONF_CHIMNEY_HOURS)
    _cool_trend = _setting(CONF_COOL_TREND)
    _cool_water = _setting(CONF_COOL_WATER)
    _flue_low = _setting(CONF_FLUE_LOW)
    _refuel_trend = _setting(CONF_REFUEL_TREND)
    _refuel_water = _setting(CONF_REFUEL_WATER)
    _refuel_delay = _setting(CONF_REFUEL_DELAY)

    def __init__(self, entry, hub):
        c = {**DEFAULTS, **entry.data, **entry.options}
        self._hub = hub
        self._attr_unique_id = entry.entry_id
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)}, name="Stove")
        self._indoor = c[CONF_INDOOR]
        self._outdoor = c[CONF_OUTDOOR]
        self._water = c[CONF_WATER]
        self._flue = c.get(CONF_FLUE) or None
        self._lock = c.get(CONF_LOCK) or None
        self._return = c.get(CONF_RETURN) or None
        self._trend = TrendCalculator(float(c[CONF_TREND_WINDOW]))
        self._flue_trend = TrendCalculator(float(c[CONF_TREND_WINDOW]))
        self._pump = c[CONF_PUMP]
        self._cycle = float(c[CONF_CYCLE])
        self._min_on = float(c[CONF_MIN_ON])
        self._presets = {
            PRESET_AWAY: float(c[CONF_P_AWAY]),
            PRESET_ECO: float(c[CONF_P_ECO]),
            PRESET_COMFORT: float(c[CONF_P_COMFORT]),
            PRESET_BOOST: float(c[CONF_P_BOOST]),
        }

        self._attr_hvac_mode = HVACMode.OFF
        self._attr_preset_mode = PRESET_NONE
        self._target = 20.0
        self._on_percent = 0.0
        self._reason = "init"
        self._safety = "ok"
        self._off_handle = None
        self._fire_status_value = "unknown"
        self._low_since = None
        self._cooldown_until = None
        # notifications
        self._prev_status = None
        self._prev_lock = False
        self._prev_water_ok = True
        self._soon_sent = False
        self._eta = None
        # fire started detection
        self._fire_lit = None
        self._unlit_since = None
        # critical water alert
        self._crit = False
        self._crit_first = None
        self._crit_last = None
        # add logs, forecast, statistics
        self._rearm_until = None
        self._peaks = []
        self._tick_dt = 0.0
        self._oh_latched = False
        self._oh_since = None
        self._overheat_eta_min = None
        self._out_since = None
        self._out_sent = False
        self._was_lit = False
        # high temperature alerts
        self._high = {"water": False, "flue": False}
        self._high_last_msg = {"water": None, "flue": None}
        self._high_first_at = {"water": None, "flue": None}
        # pump exercise
        self._exercising = False
        # heat estimate
        self._last_tick = None
        self._ticks = 0
        self._delta_t = None
        self._power_kw = None
        # night schedule
        self._sched_active = False
        self._sched_prev = None

    # ---------- lifecycle ----------
    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) is not None:
            if last.state in (HVACMode.HEAT, HVACMode.OFF):
                self._attr_hvac_mode = HVACMode(last.state)
            if (t := last.attributes.get(ATTR_TEMPERATURE)) is not None:
                self._target = float(t)
            p = last.attributes.get("preset_mode")
            if p in self._attr_preset_modes:
                self._attr_preset_mode = p
            if p in self._presets:
                self._target = self._presets[p]

        self.async_on_remove(
            async_track_time_interval(self.hass, self._async_cycle, timedelta(minutes=self._cycle))
        )
        watched = [self._water]
        watched += [e for e in (self._flue, self._lock) if e]
        self.async_on_remove(async_track_state_change_event(self.hass, watched, self._water_changed))
        self.async_on_remove(async_track_state_change_event(self.hass, [self._indoor], self._indoor_changed))
        self.async_on_remove(async_track_state_change_event(self.hass, [self._pump], self._pump_changed))
        self.async_on_remove(
            async_track_time_interval(self.hass, self._fire_tick, timedelta(seconds=30))
        )
        self._hub.snapshot_fn = lambda: {
            "flue": self._val(self._flue),
            "water": self._val(self._water),
            "trend": self._trend.per_hour,
        }
        self._hub.cooldown_cb = self._on_logs_added
        self.async_on_remove(self._hub.add_settings_listener(self._settings_changed))
        if self._hub.last_pump_on is None:
            self._hub.last_pump_on = dt_util.utcnow()   # start counting for the pump exercise
        self.hass.async_create_task(self._async_cycle())

    async def async_will_remove_from_hass(self):
        self._cancel_off()

    # ---------- helpers ----------
    def _val(self, entity_id):
        if not entity_id:
            return None
        s = self.hass.states.get(entity_id)
        if s is None or s.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return None
        try:
            return float(s.state)
        except ValueError:
            return None

    def _cancel_off(self):
        if self._off_handle:
            self._off_handle()
            self._off_handle = None

    async def _set_pump(self, on: bool):
        await self.hass.services.async_call(
            "homeassistant", "turn_on" if on else "turn_off",
            {"entity_id": self._pump}, blocking=True,
        )

    def _notify(self, kind, message, silent=False, **data):
        title = f"{NOTIFY_ICONS.get(kind, '')} Stove".strip()
        self.hass.async_create_task(self._hub.async_notify(kind, title, message, data, silent))

    def _lock_on(self):
        """True while the ESP controller's own safety lock is active."""
        if not self._lock:
            return False
        s = self.hass.states.get(self._lock)
        return s is not None and s.state == "on"

    def _water_stale(self):
        """The water sensor still has a value but has stopped reporting."""
        mins = self._stale_min
        if mins <= 0:
            return False
        s = self.hass.states.get(self._water)
        if s is None:
            return False
        ts = getattr(s, "last_reported", None) or s.last_updated
        return (dt_util.utcnow() - ts).total_seconds() > mins * 60

    def _safety_state(self):
        if self._lock_on():
            return "hot"      # the ESP is already forcing the pump on: never fight it
        w = self._val(self._water)
        if w is None or self._water_stale():
            return "hot"      # fail-safe: unknown water temperature counts as hot
        hot_limit = self._max_w
        if self._safety == "hot" and self._release > 0:
            hot_limit = self._max_w - self._release   # stay hot a little longer (hysteresis)
        if w >= hot_limit:
            return "hot"
        if w < self._min_w:
            return "cold"
        tr = self._trend.per_hour   # °C/h, computed here from the water sensor
        if tr is not None and w < self._cool_water:
            was = self._safety == "cooling"
            fl = self._val(self._flue)
            # with a flue sensor the fire must really be low too: a strong fire is not "dying"
            flue_low = fl is None or fl < self._flue_low + (15 if was else 0)
            if tr <= (self._cool_trend / 2 if was else self._cool_trend) and flue_low:
                return "cooling"  # fire dying: stop draining heat from the jacket
        return "ok"

    if _NATIVE_API:
        @property
        def native_current_temperature(self):
            return self._val(self._indoor)

        @property
        def native_target_temperature(self):
            return self._target
    else:
        @property
        def current_temperature(self):
            return self._val(self._indoor)

        @property
        def target_temperature(self):
            return self._target

    # ---------- control ----------
    def _hot_reason(self):
        if self._lock_on():
            return "ESP safety lock active"
        if self._val(self._water) is None or self._water_stale():
            return "water sensor failed"
        return "overheat protection"

    def _compute_on_seconds(self):
        cycle_s = self._cycle * 60
        if self._safety == "hot":
            self._reason = self._hot_reason()
            self._on_percent = 1.0
            return cycle_s
        self._on_percent = 0.0
        if self._attr_hvac_mode == HVACMode.OFF:
            self._reason = "off"
            return 0
        if self._safety == "cold":
            self._reason = "water too cold"
            return 0
        if self._safety == "cooling":
            self._reason = "stove cooling down"
            return 0
        t_in, t_out = self._val(self._indoor), self._val(self._outdoor)
        if t_in is None or t_out is None:
            self._reason = "indoor/outdoor sensor unavailable"
            return 0
        tgt = self._target
        pct = self._ci * (tgt - t_in) + self._ce * (tgt - t_out)
        pct = max(0.0, min(1.0, pct))
        self._on_percent = round(pct, 3)
        self._reason = "tpi"
        on_s = pct * cycle_s
        if on_s < self._min_on:
            return 0
        if cycle_s - on_s < self._min_on:
            return cycle_s
        return on_s

    async def _async_cycle(self, _now=None):
        self._trend.add(self._val(self._water))
        self._cancel_off()
        self._safety = self._safety_state()
        if self._exercising and self._safety != "hot":
            self._reason = "pump exercise"      # leave the pump alone during the exercise run
            self._update_fire()
            self.async_write_ha_state()
            return
        on_s = self._compute_on_seconds()
        if on_s > 0:
            await self._set_pump(True)
            if on_s < self._cycle * 60:
                self._off_handle = async_call_later(self.hass, on_s, self._async_pump_off)
        else:
            await self._set_pump(False)
        self._update_fire()
        self.async_write_ha_state()

    async def _async_pump_off(self, _now):
        self._off_handle = None
        if self._exercising:
            return
        await self._set_pump(False)
        self.async_write_ha_state()

    # ---------- pump exercise ----------
    def _exercise_tick(self, now):
        days = self._exercise_days
        if days <= 0 or self._exercising or self._safety == "hot":
            return
        last = self._hub.last_pump_on
        if last is None:
            self._hub.last_pump_on = now
            return
        pump = self.hass.states.get(self._pump)
        if pump is not None and pump.state == "on":
            return
        if (now - last).total_seconds() >= days * 86400:
            self._exercising = True
            self.hass.async_create_task(self._start_exercise())

    async def _start_exercise(self):
        self._hub.last_pump_on = dt_util.utcnow()
        self._reason = "pump exercise"
        await self._set_pump(True)
        async_call_later(self.hass, EXERCISE_SECONDS, self._end_exercise)
        self.async_write_ha_state()

    async def _end_exercise(self, _now):
        self._exercising = False
        await self._async_cycle()

    @callback
    def _pump_changed(self, event):
        new = event.data.get("new_state")
        if new is None:
            return
        if new.state == "on":
            self._hub.last_pump_on = dt_util.utcnow()
        elif new.state == "off":
            self.hass.async_create_task(self._hub.async_save())

    # ---------- heat delivered estimate ----------
    def _tick_heat(self, now):
        dt = (now - self._last_tick).total_seconds() if self._last_tick else 0.0
        self._last_tick = now
        self._tick_dt = dt
        self._delta_t = None
        self._power_kw = None
        w = self._val(self._water)
        ret = self._val(self._return) if self._return else None
        if w is None or ret is None:
            return
        self._delta_t = round(w - ret, 1)
        flow = self._flow
        if flow <= 0:
            return
        pump = self.hass.states.get(self._pump)
        on = pump is not None and pump.state == "on"
        # kW = flow (L/min) x delta T x 4.186 kJ/(kg K) / 60 s
        self._power_kw = round(flow * max(0.0, w - ret) * 4.186 / 60, 2) if on else 0.0
        self._hub.energy_kwh += self._power_kw * min(dt, 120.0) / 3600
        self._ticks += 1
        if self._ticks % 20 == 0:
            self.hass.async_create_task(self._hub.async_save())

    # ---------- night schedule ----------
    def _schedule_tick(self):
        c = self._hub.conf
        if not c.get(CONF_SCHEDULE_ENABLED):
            self._sched_active = False
            return
        start = dt_util.parse_time(str(c.get(CONF_NIGHT_START) or DEFAULTS[CONF_NIGHT_START]))
        end = dt_util.parse_time(str(c.get(CONF_NIGHT_END) or DEFAULTS[CONF_NIGHT_END]))
        if start is None or end is None or start == end:
            return
        t = dt_util.now().time()
        in_window = (start <= t < end) if start < end else (t >= start or t < end)
        preset = c.get(CONF_NIGHT_PRESET) or DEFAULTS[CONF_NIGHT_PRESET]
        if in_window and not self._sched_active:
            self._sched_active = True
            if self._attr_preset_mode == preset:
                self._sched_prev = (PRESET_COMFORT, None)
            else:
                self._sched_prev = (self._attr_preset_mode, self._target)
            self._set_preset_now(preset)
        elif not in_window and self._sched_active:
            self._sched_active = False
            if self._attr_preset_mode == preset and self._sched_prev:   # not changed by hand
                prev_preset, prev_temp = self._sched_prev
                if prev_preset == PRESET_NONE and prev_temp is not None:
                    self._attr_preset_mode = PRESET_NONE
                    self._target = prev_temp
                    self.hass.async_create_task(self._async_cycle())
                else:
                    self._set_preset_now(prev_preset)

    def _set_preset_now(self, preset):
        self._attr_preset_mode = preset
        if preset in self._presets:
            self._target = self._presets[preset]
        self.hass.async_create_task(self._async_cycle())

    # ---------- fire status ("add logs") ----------
    def _demand(self):
        t_in = self._val(self._indoor)
        return self._attr_hvac_mode == HVACMode.HEAT and (
            t_in is None or t_in < self._target
        )

    def _recent_peak(self):
        """Highest flue (or water, without a flue sensor) value of the last two hours."""
        return max((v for _, v in self._peaks), default=None)

    def _fire_status(self, w, tr, fl, now):
        if self._lock_on():
            self._low_since = None
            return "overheating"
        if w is None:
            return "unknown"
        if w >= self._max_w:
            self._low_since = None
            return "overheating"
        prev = self._fire_status_value
        lit_limit = self._start_flue if self._start_flue > 0 else self._flue_low
        flue_lit = fl is not None and fl >= lit_limit
        if w < self._min_w:
            self._low_since = None
            return "heating_up" if flue_lit else "out"
        if fl is not None and fl < FIRE_OUT_FLUE + (10 if prev == "out" else 0):
            self._low_since = None
            return "out"       # the fire is out while the jacket is still warm
        # water is usable: look for a dying fire
        if self._cooldown_until is not None:
            if now < self._cooldown_until:
                self._low_since = None
                return "burning"   # logs were just added
            self._cooldown_until = None
        peak = self._recent_peak()
        if fl is not None:
            limit = self._flue_low + (15 if prev == "add_logs" else 0)
            # the fire must have been clearly hotter in the last 2 hours (not a fire that is just starting)
            low = fl < limit and peak is not None and peak >= self._flue_low + ADD_LOGS_HOT_MARGIN
        else:
            tlim = self._refuel_trend / 2 if prev == "add_logs" else self._refuel_trend
            low = (tr is not None and tr <= tlim and w < self._refuel_water
                   and peak is not None and peak >= self._refuel_water + 5)
        rearmed = prev == "add_logs" or self._rearm_until is None or now >= self._rearm_until
        if low and rearmed and self._demand():
            if self._low_since is None:
                self._low_since = now
            if (now - self._low_since).total_seconds() >= self._refuel_delay * 60:
                return "add_logs"
        else:
            self._low_since = None
        return "burning"

    def _logs_eta(self, w, tr, fl):
        """Minutes until the fire reaches the 'add logs' level, from how fast it is cooling."""
        if not self._demand():
            return None
        if fl is not None:
            ftr = self._flue_trend.per_hour
            if ftr is None or ftr >= 0 or fl <= self._flue_low:
                return None
            eta = (fl - self._flue_low) / -ftr * 60
        else:
            if tr is None or tr >= 0 or w is None or w <= self._refuel_water:
                return None
            eta = (w - self._refuel_water) / -tr * 60
        return round(eta) if eta <= 600 else None

    def _track_fire_out(self, status, now):
        """'The fire is out' once the flue has stayed cold for 10 minutes after a burn."""
        if status == "out":
            if self._out_since is None and self._was_lit:
                self._out_since = now
            if (self._out_since is not None and not self._out_sent
                    and (now - self._out_since).total_seconds() >= FIRE_OUT_CONFIRM_S):
                self._out_sent = True
                self._was_lit = False
                self._notify("fire_out", "The fire is out.")
        else:
            self._out_since = None
            self._out_sent = False
            if status in ("burning", "add_logs", "heating_up", "overheating"):
                self._was_lit = True

    def _check_events(self, status, lock, water_ok, eta):
        prev = self._prev_status
        self._track_fire_out(status, dt_util.utcnow())
        if prev is not None:
            if status != prev:
                if status == "add_logs":
                    self._notify("add_logs", "The fire is getting low, add logs.")
                elif status == "overheating" and not lock:
                    self._notify("overheating", "The stove is overheating, the pump is forced on.")
            if lock and not self._prev_lock:
                self._notify("esp_safe_mode", "The ESP safety lock is active, the pump is forced on.")
            if not water_ok and self._prev_water_ok:
                self._notify("sensor_failed", "The water temperature sensor stopped reporting, the pump is forced on.")
            if eta is not None and eta <= LOGS_SOON_MIN and status == "burning" and not self._soon_sent:
                self._soon_sent = True
                self._notify("logs_soon", f"Add logs in about {eta} minutes.", minutes=eta)
        if status != "burning" or eta is None or eta > LOGS_SOON_MIN + 10:
            self._soon_sent = False
        self._prev_status = status
        self._prev_lock = lock
        self._prev_water_ok = water_ok

    def _check_ignition(self, w, tr, fl, now):
        """Event when the stove is lit again after it was out for a while (for example in the morning)."""
        if fl is not None:
            if self._start_flue <= 0:
                return
            lit_now = fl >= self._start_flue
            unlit_now = fl < self._start_flue - FIRE_START_HYSTERESIS
        else:                                   # no flue sensor: use the water temperature rising
            if w is None or tr is None or self._start_trend <= 0:
                return
            lit_now = tr >= self._start_trend
            unlit_now = w < self._min_w and tr <= 2
        if self._fire_lit is None:              # first look after a start: only learn the state
            self._fire_lit = lit_now and not unlit_now
            if not self._fire_lit:
                self._unlit_since = now - timedelta(minutes=FIRE_OUT_MIN_MINUTES)
            return
        if self._fire_lit:
            if unlit_now:
                self._fire_lit = False
                self._unlit_since = now
        elif lit_now:
            was_out = self._unlit_since is not None and (now - self._unlit_since) >= timedelta(minutes=FIRE_OUT_MIN_MINUTES)
            self._fire_lit = True
            self._unlit_since = None
            if was_out:
                self._hub.last_fire_start = now
                self._hub.add_start()
                self.hass.async_create_task(self._hub.async_save())
                if fl is not None:
                    detail = f"flue {fl:.0f} °C"
                    data = {"temperature": round(fl, 1)}
                else:
                    detail = f"water rising {tr:.0f} °C/h"
                    data = {"trend": tr}
                self._notify("fire_started", f"The stove is starting, the fire was lit ({detail}).", **data)
        elif self._unlit_since is None:
            self._unlit_since = now

    def _check_high(self, which, label, value, limit, now):
        """Warning when a temperature goes above its limit (0 = off): a message at once, then every
        *repeat* minutes while it stays above. The event always fires; messages are limited to one per interval."""
        if limit <= 0 or value is None:
            self._high[which] = False
            return
        interval = self._high_remind * 60
        last = self._high_last_msg[which]
        data = {"temperature": round(value, 1), "threshold": limit, "state": "high"}
        if not self._high[which]:
            if value >= limit:
                self._high[which] = True
                quiet = last is not None and (now - last).total_seconds() < interval
                if not quiet:
                    self._high_last_msg[which] = now
                    self._high_first_at[which] = now
                self._notify(f"{which}_high", f"Warning: {label} is {value:.0f} °C, above the limit of {limit:.0f} °C.",
                             silent=quiet, **data)
        elif value < limit - HIGH_HYSTERESIS:
            self._high[which] = False
            data["state"] = "normal"
            self._notify(f"{which}_high", f"{label} is back to normal: {value:.0f} °C.", silent=True, **data)
        elif last is not None and (now - last).total_seconds() >= interval:
            self._high_last_msg[which] = now
            started = self._high_first_at[which] or now
            minutes = round((now - started).total_seconds() / 60)
            self._notify(f"{which}_high", f"Warning: {label} is still {value:.0f} °C (limit {limit:.0f} °C) after {minutes} minutes.", **data)

    def _check_critical(self, w, tr, now):
        """Critical water temperature: a message at once, then every few minutes while it is not cooling down."""
        limit = self._water_critical
        if limit <= 0:
            self._crit = False
            return
        if w is None:
            return                                   # unknown: keep the state (the sensor-failed alert covers it)
        data = {"temperature": round(w, 1), "threshold": limit}
        if not self._crit:
            if w >= limit:
                self._crit, self._crit_first, self._crit_last = True, now, now
                self._notify(
                    "water_critical",
                    f"The water jacket is at {w:.0f} °C, above the critical limit of {limit:.0f} °C. "
                    "Close the air supply and open the radiator valves.",
                    state="high", **data,
                )
        elif w < limit - HIGH_HYSTERESIS:
            self._crit = False
            self._notify("water_critical", f"The water jacket is back to {w:.0f} °C, below {limit:.0f} °C.", state="normal", **data)
        elif (now - self._crit_last).total_seconds() >= self._critical_remind * 60:
            self._crit_last = now
            minutes = round((now - self._crit_first).total_seconds() / 60)
            cooling = tr is not None and tr <= CRITICAL_COOLING_TREND
            if cooling:      # it is coming down: no message, the event still fires for your automations
                self._notify("water_critical", f"The water jacket is cooling down: {w:.0f} °C.", silent=True, state="cooling", **data)
            else:
                self._notify(
                    "water_critical",
                    f"The water jacket is still at {w:.0f} °C after {minutes} minutes and is not cooling down.",
                    state="high", **data,
                )

    def _overheat_eta(self, w, tr):
        """Minutes until the water reaches the forced-on temperature, if it keeps rising like now."""
        if self._overheat_forecast <= 0 or w is None or tr is None:
            return None
        if tr < OVERHEAT_MIN_TREND or not (self._max_w - 12 <= w < self._max_w):
            return None
        return round((self._max_w - w) / tr * 60)

    def _check_overheat_soon(self, w, tr, now):
        """Early warning, sent once per heating cycle and only when the forecast holds for 5 minutes."""
        eta = self._overheat_eta(w, tr)
        self._overheat_eta_min = eta
        if self._oh_latched:
            if w is None or w < self._max_w - OVERHEAT_REARM_BELOW:
                self._oh_latched = False
            self._oh_since = None
            return
        if eta is not None and eta <= self._overheat_forecast:
            if self._oh_since is None:
                self._oh_since = now
            if (now - self._oh_since).total_seconds() >= OVERHEAT_SUSTAIN_S:
                self._oh_latched = True
                self._notify(
                    "overheat_soon",
                    f"The water is rising fast and will reach {self._max_w:.0f} °C in about {eta} minutes. "
                    "Close the air supply or open the radiator valves.",
                    minutes=eta,
                )
        else:
            self._oh_since = None

    # ---------- statistics, daily summary, maintenance ----------
    def _sample_peak(self, now):
        fl, w = self._val(self._flue), self._val(self._water)
        value = fl if fl is not None else w
        if value is None:
            return
        cutoff = now - timedelta(minutes=PEAK_WINDOW_MIN)
        self._peaks = [p for p in self._peaks if p[0] >= cutoff] + [(now, value)]

    def _stats_tick(self):
        pump = self.hass.states.get(self._pump)
        lit = self._fire_status_value in ("heating_up", "burning", "add_logs", "overheating")
        self._hub.tick_stats(
            dt_util.now(), lit, pump is not None and pump.state == "on",
            self._val(self._water), self._val(self._flue), min(self._tick_dt, 120.0) / 60,
        )

    def _summary_tick(self):
        c = self._hub.conf
        if not c.get(CONF_SUMMARY_ENABLED):
            return
        at = dt_util.parse_time(str(c.get(CONF_SUMMARY_TIME) or DEFAULTS[CONF_SUMMARY_TIME]))
        now = dt_util.now()
        today = now.date().isoformat()
        if at is not None and now.time() >= at and self._hub.summary_day != today and self._hub.stats.get("day") == today:
            self._hub.summary_day = today
            self._notify("daily_summary", self._hub.summary_text())
            self.hass.async_create_task(self._hub.async_save())

    def _maintenance_tick(self):
        hours = self._chimney_hours
        if hours <= 0 or self._hub.maintenance_sent or self._hub.chimney_min < hours * 60:
            return
        self._hub.maintenance_sent = True
        self._notify("maintenance", f"The stove has burned {self._hub.chimney_min / 60:.0f} hours since the chimney was cleaned. Time to clean it.")
        self.hass.async_create_task(self._hub.async_save())

    def _update_fire(self):
        w = self._val(self._water)
        tr = self._trend.per_hour
        fl = self._val(self._flue)
        now = dt_util.utcnow()
        status = self._fire_status(w, tr, fl, now)
        if self._fire_status_value == "add_logs" and status != "add_logs":
            self._rearm_until = now + timedelta(seconds=ADD_LOGS_REARM_S)   # one alert per 30 minutes
        self._fire_status_value = status
        lock = self._lock_on()
        water_ok = w is not None and not self._water_stale()
        self._eta = self._logs_eta(w, tr, fl)
        self._check_events(status, lock, water_ok, self._eta)
        self._check_ignition(w, tr, fl, now)
        self._check_high("water", "The water jacket temperature", w, self._water_high, now)
        if self._flue:
            self._check_high("flue", "The flue gas temperature", fl, self._flue_high, now)
        self._check_overheat_soon(w, tr, now)
        self._check_critical(w, tr, now)
        pump = self.hass.states.get(self._pump)
        self._hub.update(
            status,
            {
                "water_temperature": w,
                "water_trend_per_hour": tr,
                "flue_temperature": fl,
                "outdoor_temperature": self._val(self._outdoor),
                "return_temperature": self._val(self._return) if self._return else None,
                "delta_t": self._delta_t,
                "heat_power_kw": self._power_kw,
                "pump_on_percent": round(self._on_percent * 100, 1),
                "reason": self._reason,
                "safety_zone": self._safety,
                "pump_running": pump is not None and pump.state == "on",
                "esp_safe_mode": lock if self._lock else None,
                "water_problem": not water_ok,
                "water_high": self._high["water"],
                "water_critical": self._crit,
                "overheat_eta_min": self._overheat_eta_min,
                "flue_high": self._high["flue"] if self._flue else None,
                "logs_eta_min": self._eta,
                "schedule_active": self._sched_active,
                "heat_demand": self._attr_hvac_mode == HVACMode.HEAT,
            },
        )

    # ---------- callbacks ----------
    @callback
    def _on_logs_added(self):
        self._cooldown_until = dt_util.utcnow() + timedelta(minutes=LOGS_COOLDOWN_MIN)
        self._low_since = None
        self._update_fire()
        self.async_write_ha_state()

    @callback
    def _settings_changed(self):
        self.hass.async_create_task(self._async_cycle())

    @callback
    def _fire_tick(self, _now):
        now = dt_util.utcnow()
        self._tick_heat(now)
        self._schedule_tick()
        self._exercise_tick(now)
        self._sample_peak(now)
        self._stats_tick()
        self._summary_tick()
        self._maintenance_tick()
        if self._safety_state() != self._safety:   # for example a water sensor that went silent
            self.hass.async_create_task(self._async_cycle())
            return
        self._update_fire()
        self.async_write_ha_state()

    @callback
    def _water_changed(self, event):
        self._trend.add(self._val(self._water))
        if self._flue:
            self._flue_trend.add(self._val(self._flue))
        self._update_fire()
        # re-run immediately only when the safety zone changes
        if self._safety_state() != self._safety:
            self.hass.async_create_task(self._async_cycle())
        else:
            self.async_write_ha_state()

    @callback
    def _indoor_changed(self, event):
        self._update_fire()
        self.async_write_ha_state()

    # ---------- user actions ----------
    async def async_set_hvac_mode(self, hvac_mode):
        self._attr_hvac_mode = hvac_mode
        await self._async_cycle()

    async def async_set_temperature(self, **kwargs):
        if (t := kwargs.get(ATTR_TEMPERATURE)) is not None:
            self._target = t
            self._attr_preset_mode = PRESET_NONE
            await self._async_cycle()

    async def async_set_preset_mode(self, preset_mode):
        self._attr_preset_mode = preset_mode
        if preset_mode in self._presets:
            self._target = self._presets[preset_mode]
        await self._async_cycle()

    @property
    def hvac_action(self):
        if self._attr_hvac_mode == HVACMode.OFF and self._safety != "hot":
            return HVACAction.OFF
        s = self.hass.states.get(self._pump)
        return HVACAction.HEATING if s and s.state == "on" else HVACAction.IDLE

    def _card_entities(self):
        """Entity IDs of this stove for the dashboard card (they follow renames)."""
        registry = er.async_get(self.hass)
        found = {}
        for key, (platform, suffix) in CARD_ENTITIES.items():
            entity_id = registry.async_get_entity_id(platform, DOMAIN, f"{self._attr_unique_id}_{suffix}")
            if entity_id:
                found[key] = entity_id
        return found

    @property
    def extra_state_attributes(self):
        return {
            "card_entities": self._card_entities(),
            "card_settings": {
                "min_water": self._min_w, "warn_water": self._water_high, "crit_water": self._water_critical,
                "max_water": self._max_w, "flue_low": self._flue_low, "flue_high": self._flue_high,
                "has_flue": bool(self._flue), "has_return": bool(self._return),
            },
            "on_percent": self._on_percent,
            "reason": self._reason,
            "safety_zone": self._safety,
            "water_temperature": self._val(self._water),
            "water_trend_per_hour": self._trend.per_hour,
            "outdoor_temperature": self._val(self._outdoor),
            "cycle_minutes": self._cycle,
            "fire_status": self._fire_status_value,
            "last_fire_start": self._hub.last_fire_start.isoformat() if self._hub.last_fire_start else None,
            "logs_eta_min": self._eta,
            "esp_safe_mode": self._lock_on() if self._lock else None,
            "schedule_active": self._sched_active,
        }
