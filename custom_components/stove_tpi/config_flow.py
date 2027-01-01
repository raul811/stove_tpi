import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import *

PUMP_DOMAINS = ["switch", "input_boolean", "light", "fan"]

# Fields of the first setup form
SETUP_FIELDS = [
    CONF_INDOOR, CONF_OUTDOOR, CONF_WATER, CONF_FLUE, CONF_PUMP, CONF_LOCK,
    CONF_CYCLE, CONF_TREND_WINDOW, CONF_MIN_ON,
    CONF_P_AWAY, CONF_P_ECO, CONF_P_COMFORT, CONF_P_BOOST,
]

# Fields of every page of the Settings (Configure) menu
STEP_FIELDS = {
    "basic": [CONF_INDOOR, CONF_OUTDOOR, CONF_WATER, CONF_FLUE, CONF_PUMP, CONF_LOCK],
    "tpi": [
        CONF_CYCLE, CONF_TREND_WINDOW, CONF_MIN_ON, CONF_COEF_INT, CONF_COEF_EXT,
        CONF_P_AWAY, CONF_P_ECO, CONF_P_COMFORT, CONF_P_BOOST,
    ],
    "safety": [
        CONF_MIN_WATER, CONF_MAX_WATER, CONF_OVERHEAT_RELEASE, CONF_COOL_TREND,
        CONF_COOL_WATER, CONF_WATER_HIGH, CONF_FLUE_HIGH, CONF_HIGH_REMIND, CONF_WATER_CRITICAL, CONF_CRITICAL_REMIND, CONF_OVERHEAT_FORECAST,
        CONF_STALE_MIN, CONF_EXERCISE_DAYS,
    ],
    "fire": [
        CONF_START_FLUE, CONF_START_TREND, CONF_FLUE_LOW, CONF_REFUEL_TREND,
        CONF_REFUEL_WATER, CONF_REFUEL_DELAY, CONF_CHIMNEY_HOURS, CONF_AUTO_TUNE,
    ],
    "notifications": [
        CONF_NOTIFY_SERVICE, CONF_NOTIFY_ENTITIES, CONF_TELEGRAM_CHATS,
        CONF_NOTIFY_EVENTS, CONF_NOTIFY_PERSISTENT, CONF_SUMMARY_ENABLED, CONF_SUMMARY_TIME,
    ],
    "schedule": [CONF_SCHEDULE_ENABLED, CONF_NIGHT_START, CONF_NIGHT_END, CONF_NIGHT_PRESET],
    "heat": [CONF_RETURN, CONF_FLOW],
}

REQUIRED_ENTITIES = {CONF_INDOOR: "temperature", CONF_OUTDOOR: "temperature", CONF_WATER: "temperature"}
OPTIONAL_FIELDS = {CONF_FLUE, CONF_LOCK, CONF_RETURN, CONF_NOTIFY_SERVICE, CONF_NOTIFY_ENTITIES, CONF_TELEGRAM_CHATS}
BOOL_FIELDS = {CONF_AUTO_TUNE, CONF_NOTIFY_PERSISTENT, CONF_SCHEDULE_ENABLED, CONF_SUMMARY_ENABLED}
SMALL_NUMBERS = {
    CONF_CYCLE: (2, 60, 1, "min"),
    CONF_TREND_WINDOW: (3, 60, 1, "min"),
    CONF_MIN_ON: (0, 600, 10, "s"),
    CONF_P_AWAY: (5, 30, 0.5, "°C"),
    CONF_P_ECO: (5, 30, 0.5, "°C"),
    CONF_P_COMFORT: (5, 30, 0.5, "°C"),
    CONF_P_BOOST: (5, 30, 0.5, "°C"),
}


def _ent(domain, device_class=None):
    # Only pass device_class when there is one: an empty filter hides every entity.
    cfg = {"domain": domain}
    if device_class:
        cfg["device_class"] = device_class
    return selector.EntitySelector(selector.EntitySelectorConfig(**cfg))


def _num(lo, hi, step, unit=None):
    cfg = {"min": lo, "max": hi, "step": step, "mode": "box"}
    if unit:
        cfg["unit_of_measurement"] = unit
    return selector.NumberSelector(selector.NumberSelectorConfig(**cfg))


def _field(key, d):
    """Return (voluptuous key, selector) for one setting."""
    sug = {"suggested_value": d.get(key)}
    if key in (CONF_FLUE, CONF_RETURN):
        return vol.Optional(key, description=sug), _ent("sensor", "temperature")
    if key == CONF_LOCK:
        return vol.Optional(key, description=sug), _ent("binary_sensor")
    if key == CONF_PUMP:
        return vol.Required(key, description=sug), _ent(PUMP_DOMAINS)
    if key in REQUIRED_ENTITIES:
        return vol.Required(key, description=sug), _ent("sensor", "temperature")
    if key in (CONF_NOTIFY_SERVICE, CONF_TELEGRAM_CHATS):
        return vol.Optional(key, description=sug), selector.TextSelector()
    if key == CONF_NOTIFY_ENTITIES:
        sel = selector.EntitySelector(selector.EntitySelectorConfig(domain="notify", multiple=True))
        return vol.Optional(key, description=sug), sel
    if key == CONF_NOTIFY_EVENTS:
        sel = selector.SelectSelector(selector.SelectSelectorConfig(
            options=NOTIFY_KINDS, multiple=True, mode="list", translation_key="notify_kinds"))
        return vol.Required(key, default=d.get(key, DEFAULTS[key])), sel
    if key == CONF_NIGHT_PRESET:
        sel = selector.SelectSelector(selector.SelectSelectorConfig(
            options=NIGHT_PRESETS, mode="dropdown", translation_key="night_preset"))
        return vol.Required(key, default=d.get(key, DEFAULTS[key])), sel
    if key in (CONF_NIGHT_START, CONF_NIGHT_END, CONF_SUMMARY_TIME):
        return vol.Required(key, default=d.get(key, DEFAULTS[key])), selector.TimeSelector()
    if key in BOOL_FIELDS:
        return vol.Required(key, default=d.get(key, DEFAULTS.get(key, False))), selector.BooleanSelector()
    if key in SMALL_NUMBERS:
        lo, hi, step, unit = SMALL_NUMBERS[key]
        return vol.Required(key, default=d.get(key, DEFAULTS[key])), _num(lo, hi, step, unit)
    _name, lo, hi, step, unit, _icon = TUNABLES[key]
    return vol.Required(key, default=d.get(key, DEFAULTS[key])), _num(lo, hi, step, unit)


def _schema(keys, d) -> vol.Schema:
    return vol.Schema(dict(_field(k, d) for k in keys))


class StoveTpiFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="Stove TPI", data=user_input)
        return self.async_show_form(step_id="user", data_schema=_schema(SETUP_FIELDS, {}))

    @staticmethod
    @callback
    def async_get_options_flow(entry):
        return StoveTpiOptions(entry)


class StoveTpiOptions(config_entries.OptionsFlow):
    """Settings menu: every page saves into a draft, 'Save and close' stores it."""

    def __init__(self, entry):
        self._entry = entry
        self._opts = dict(entry.options)
        self._cur = {**entry.data, **entry.options}

    async def async_step_init(self, user_input=None):
        return self.async_show_menu(step_id="init", menu_options=[*STEP_FIELDS, "save"])

    async def _page(self, step_id, user_input):
        if user_input is not None:
            for key in STEP_FIELDS[step_id]:
                if key in OPTIONAL_FIELDS and key not in user_input:
                    user_input[key] = None   # an emptied optional field overrides the old value
            self._cur.update(user_input)
            self._opts.update(user_input)
            return await self.async_step_init()
        return self.async_show_form(step_id=step_id, data_schema=_schema(STEP_FIELDS[step_id], self._cur))

    async def async_step_basic(self, user_input=None):
        return await self._page("basic", user_input)

    async def async_step_tpi(self, user_input=None):
        return await self._page("tpi", user_input)

    async def async_step_safety(self, user_input=None):
        return await self._page("safety", user_input)

    async def async_step_fire(self, user_input=None):
        return await self._page("fire", user_input)

    async def async_step_notifications(self, user_input=None):
        return await self._page("notifications", user_input)

    async def async_step_schedule(self, user_input=None):
        return await self._page("schedule", user_input)

    async def async_step_heat(self, user_input=None):
        return await self._page("heat", user_input)

    async def async_step_save(self, user_input=None):
        return self.async_create_entry(title="", data=self._opts)
