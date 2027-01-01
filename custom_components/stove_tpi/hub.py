"""Shared state: settings, live values, logs history, statistics and notifications."""
from __future__ import annotations

import logging
import re
import time
from datetime import timedelta
from statistics import median

from homeassistant.util import dt as dt_util

from .const import *

_LOGGER = logging.getLogger(__name__)


class Hub:
    def __init__(self, hass, entry, store=None):
        self.hass = hass
        self.entry = entry
        self._store = store
        self.conf = {}
        self.settings = {}
        self.auto_tune = False
        self.status = "unknown"
        self.attrs = {}           # live values shown by the sensors
        self.events = []          # logs added: [{ts, flue, water, trend}]
        self.last_pump_on = None
        self.last_fire_start = None
        self.stats = {}            # today's statistics
        self.yesterday = None
        self.chimney_min = 0.0     # burning minutes since the chimney was cleaned
        self.maintenance_sent = False
        self.summary_day = None    # the day the daily summary was last sent
        self.energy_kwh = 0.0
        self.snapshot_fn = None   # set by the climate entity
        self.cooldown_cb = None   # set by the climate entity
        self.struct = None        # values that need a reload when changed
        self._last_sent = {}
        self._listeners = []
        self._settings_listeners = []
        self.apply_options({**entry.data, **entry.options}, notify=False)

    # ----- listeners -----
    def add_listener(self, cb):
        self._listeners.append(cb)
        return lambda: self._listeners.remove(cb)

    def add_settings_listener(self, cb):
        self._settings_listeners.append(cb)
        return lambda: self._settings_listeners.remove(cb)

    def _notify(self):
        for cb in list(self._listeners):
            cb()

    # ----- settings (changed only in the integration's Configure screen) -----
    def apply_options(self, conf, notify=True):
        self.conf = dict(conf)
        for key, (_name, lo, hi, *_rest) in TUNABLES.items():
            self.settings[key] = min(max(float(conf.get(key, DEFAULTS[key])), lo), hi)
        self.auto_tune = bool(conf.get(CONF_AUTO_TUNE, False))
        if notify:
            for cb in list(self._settings_listeners):
                cb()
            self._notify()

    def set_setting(self, key, value):
        """Used by auto-tune: store the new value in the integration's settings."""
        _name, lo, hi, *_rest = TUNABLES[key]
        value = min(max(float(value), lo), hi)
        self.settings[key] = value
        self.hass.config_entries.async_update_entry(
            self.entry, options={**self.entry.options, key: value}
        )

    # ----- fire status -----
    @property
    def add_logs(self):
        return self.status == "add_logs"

    def update(self, status, attrs):
        self.status = status
        self.attrs = attrs
        self._notify()

    # ----- storage -----
    async def async_load(self):
        if self._store is None:
            return
        data = await self._store.async_load()
        if data:
            self.events = data.get("events", [])
            lp = data.get("last_pump_on")
            self.last_pump_on = dt_util.parse_datetime(lp) if lp else None
            self.stats = data.get("stats", {})
            self.yesterday = data.get("yesterday")
            self.chimney_min = float(data.get("chimney_min", 0.0))
            self.maintenance_sent = bool(data.get("maintenance_sent", False))
            self.summary_day = data.get("summary_day")
            lf = data.get("last_fire_start")
            self.last_fire_start = dt_util.parse_datetime(lf) if lf else None
            self.energy_kwh = float(data.get("energy_kwh", 0.0))

    async def async_save(self):
        if self._store is None:
            return
        await self._store.async_save(
            {
                "events": self.events[-200:],
                "last_pump_on": self.last_pump_on.isoformat() if self.last_pump_on else None,
                "last_fire_start": self.last_fire_start.isoformat() if self.last_fire_start else None,
                "energy_kwh": round(self.energy_kwh, 3),
                "stats": self.stats,
                "yesterday": self.yesterday,
                "chimney_min": round(self.chimney_min, 1),
                "maintenance_sent": self.maintenance_sent,
                "summary_day": self.summary_day,
            }
        )

    # ----- daily statistics, chimney counter -----
    def _blank_day(self, day):
        return {"day": day, "burn_min": 0.0, "pump_min": 0.0, "max_water": None,
                "max_flue": None, "starts": 0, "energy_start": round(self.energy_kwh, 3)}

    def tick_stats(self, now_local, lit, pump_on, water, flue, dt_min):
        day = now_local.date().isoformat()
        if self.stats.get("day") != day:
            if self.stats.get("day"):
                self.yesterday = self.stats
            self.stats = self._blank_day(day)
        s = self.stats
        if lit:
            s["burn_min"] += dt_min
            self.chimney_min += dt_min
        if pump_on:
            s["pump_min"] += dt_min
        for key, value in (("max_water", water), ("max_flue", flue)):
            if value is not None and (s[key] is None or value > s[key]):
                s[key] = round(value, 1)

    def add_start(self):
        if self.stats:
            self.stats["starts"] = self.stats.get("starts", 0) + 1

    def reset_chimney(self):
        self.chimney_min = 0.0
        self.maintenance_sent = False
        self._notify()

    def summary_text(self):
        s = self.stats or self._blank_day(None)
        parts = [f"burned {s['burn_min'] / 60:.1f} h", f"{s['starts']} fire start(s)",
                 f"{self.logs_today()} refuel(s)", f"pump ran {s['pump_min'] / 60:.1f} h"]
        if s["max_water"] is not None:
            parts.append(f"max water {s['max_water']:.0f} °C")
        if s["max_flue"] is not None:
            parts.append(f"max flue {s['max_flue']:.0f} °C")
        kwh = self.energy_kwh - s.get("energy_start", self.energy_kwh)
        if kwh > 0.05:
            parts.append(f"about {kwh:.1f} kWh to the radiators")
        return "Today: " + ", ".join(parts) + "."

    # ----- fuel statistics -----
    def logs_since(self, since):
        n = 0
        for e in self.events:
            t = dt_util.parse_datetime(e["ts"])
            if t is not None and t >= since:
                n += 1
        return n

    def logs_today(self):
        return self.logs_since(dt_util.start_of_local_day())

    def logs_last_days(self, days):
        return self.logs_since(dt_util.utcnow() - timedelta(days=days))

    # ----- logs added / auto-tune -----
    def suggestions(self):
        recent = self.events[-5:]
        fl = [e["flue"] for e in recent if e.get("flue") is not None]
        wt = [e["water"] for e in recent if e.get("water") is not None]
        out = {}
        if fl:
            out[CONF_FLUE_LOW] = round(median(fl) + 10)
        if wt:
            out[CONF_REFUEL_WATER] = round(median(wt) + 3)
        return out

    async def async_logs_added(self):
        snap = self.snapshot_fn() if self.snapshot_fn else {}
        self.events.append({"ts": dt_util.utcnow().isoformat(), **snap})
        self.events = self.events[-200:]
        await self.async_save()
        if self.auto_tune and len(self.events) >= 3:
            sug = self.suggestions()
            key = CONF_FLUE_LOW if snap.get("flue") is not None else CONF_REFUEL_WATER
            if key in sug:   # move half-way to the suggestion each time
                self.set_setting(key, round(self.settings[key] + 0.5 * (sug[key] - self.settings[key])))
        if self.cooldown_cb:
            self.cooldown_cb()
        self._notify()

    # ----- notifications and events -----
    async def async_notify(self, kind, title, message, data=None, silent=False):
        """Fire a Home Assistant event, then send the notification if the kind is enabled."""
        payload = {
            "entry_id": self.entry.entry_id,
            "kind": kind,
            "title": title,
            "message": message,
            **(data or {}),
        }
        self.hass.bus.async_fire(EVENT_NOTIFICATION, payload)   # always, for your own automations
        if silent:        # for example a 'back to normal' event: no phone or Telegram message
            return

        enabled = self.conf.get(CONF_NOTIFY_EVENTS)
        if enabled is None:
            enabled = list(NOTIFY_KINDS)
        if kind not in enabled:
            return
        now = time.monotonic()
        last = self._last_sent.get(kind)
        if last is not None and now - last < NOTIFY_COOLDOWN_BY_KIND.get(kind, NOTIFY_COOLDOWN_S):
            return
        self._last_sent[kind] = now

        chat_ids = [
            int(c) for c in re.split(r"[,\s]+", str(self.conf.get(CONF_TELEGRAM_CHATS) or ""))
            if c.lstrip("-").isdigit()
        ]
        for svc in [s.strip() for s in (self.conf.get(CONF_NOTIFY_SERVICE) or "").split(",") if s.strip()]:
            domain, _, name = svc.partition(".")
            if not name:
                domain, name = "notify", domain
            service_data = {"title": title, "message": message}
            if domain == "telegram_bot" and chat_ids:
                service_data["chat_id"] = chat_ids
            try:
                await self.hass.services.async_call(domain, name, service_data, blocking=False)
            except Exception as err:   # service missing, phone not registered, ...
                _LOGGER.warning("Could not send notification with %s: %s", svc, err)
        entities = self.conf.get(CONF_NOTIFY_ENTITIES) or []
        if isinstance(entities, str):
            entities = [entities]
        if entities:   # notify entities, for example the ones the Telegram bot integration creates
            try:
                await self.hass.services.async_call(
                    "notify", "send_message",
                    {"entity_id": list(entities), "title": title, "message": message},
                    blocking=False,
                )
            except Exception as err:
                _LOGGER.warning("Could not send notification to %s: %s", entities, err)
        if self.conf.get(CONF_NOTIFY_PERSISTENT):
            await self.hass.services.async_call(
                "persistent_notification", "create",
                {"title": title, "message": message, "notification_id": f"{DOMAIN}_{kind}"},
            )
