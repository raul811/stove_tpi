from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE, UnitOfEnergy, UnitOfPower, UnitOfTemperature, UnitOfTime
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.util import dt as dt_util

from .const import CONF_FLUE, CONF_RETURN, DOMAIN

STATES = ["out", "heating_up", "burning", "add_logs", "overheating", "unknown"]
ZONES = ["ok", "hot", "cold", "cooling"]
C = UnitOfTemperature.CELSIUS
TEMP = SensorDeviceClass.TEMPERATURE

# key, name, unit, device_class, icon, display precision
LIVE = [
    ("water_temperature", "Water temperature", C, TEMP, None, 1),
    ("water_trend_per_hour", "Water trend", "°C/h", None, "mdi:chart-line", 1),
    ("outdoor_temperature", "Outdoor temperature", C, TEMP, None, 1),
    ("pump_on_percent", "Pump on percent", PERCENTAGE, None, "mdi:percent", 0),
    ("logs_eta_min", "Logs needed in", UnitOfTime.MINUTES, SensorDeviceClass.DURATION, "mdi:timer-sand", 0),
    ("overheat_eta_min", "Overheat in", UnitOfTime.MINUTES, SensorDeviceClass.DURATION, "mdi:alarm-light-outline", 0),
]
FLUE = ("flue_temperature", "Flue temperature", C, TEMP, None, 1)
HEAT = [
    ("return_temperature", "Return temperature", C, TEMP, None, 1),
    ("delta_t", "Temperature difference", "°C", None, "mdi:delta", 1),
    ("heat_power_kw", "Heat power (estimate)", UnitOfPower.KILO_WATT, SensorDeviceClass.POWER, None, 2),
]


async def async_setup_entry(hass, entry, async_add_entities):
    hub = hass.data[DOMAIN][entry.entry_id]
    conf = {**entry.data, **entry.options}
    entities = [LiveSensor(hub, entry, *row) for row in LIVE]
    if conf.get(CONF_FLUE):
        entities.append(LiveSensor(hub, entry, *FLUE))
    if conf.get(CONF_RETURN):
        entities += [LiveSensor(hub, entry, *row) for row in HEAT]
        entities.append(EnergySensor(hub, entry))
    entities += [
        TextSensor(hub, entry, "reason", "Pump reason", "mdi:information-outline"),
        ZoneSensor(hub, entry),
        StoveStatusSensor(hub, entry),
        LastFireSensor(hub, entry),
        LastLogsSensor(hub, entry),
        StatSensor(hub, entry, "logs_today", "Logs added today", lambda h: h.logs_today()),
        StatSensor(hub, entry, "logs_7_days", "Logs added (7 days)", lambda h: h.logs_last_days(7)),
        StatSensor(hub, entry, "burn_hours_today", "Burn time today", lambda h: round(h.stats.get("burn_min", 0) / 60, 1),
                   UnitOfTime.HOURS, "mdi:fire-circle", SensorDeviceClass.DURATION, 1),
        StatSensor(hub, entry, "pump_hours_today", "Pump runtime today", lambda h: round(h.stats.get("pump_min", 0) / 60, 1),
                   UnitOfTime.HOURS, "mdi:pump", SensorDeviceClass.DURATION, 1),
        StatSensor(hub, entry, "max_water_today", "Max water today", lambda h: h.stats.get("max_water"),
                   C, "mdi:thermometer-high", TEMP, 1),
        StatSensor(hub, entry, "fire_starts_today", "Fire starts today", lambda h: h.stats.get("starts", 0),
                   "starts", "mdi:fire"),
        StatSensor(hub, entry, "chimney_hours", "Burn hours since chimney cleaning", lambda h: round(h.chimney_min / 60, 1),
                   UnitOfTime.HOURS, "mdi:broom", SensorDeviceClass.DURATION, 1),
    ]
    if conf.get(CONF_FLUE):
        entities.append(StatSensor(hub, entry, "max_flue_today", "Max flue today", lambda h: h.stats.get("max_flue"),
                                   C, "mdi:chimney", TEMP, 1))
    async_add_entities(entities)


class _Base(SensorEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, hub, entry, suffix):
        self._hub = hub
        self._attr_unique_id = f"{entry.entry_id}_{suffix}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)}, name="Stove")

    async def async_added_to_hass(self):
        self.async_on_remove(self._hub.add_listener(self.async_write_ha_state))


class LiveSensor(_Base):
    """A number that the thermostat also shows as an attribute."""
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, hub, entry, key, name, unit, device_class, icon, precision):
        super().__init__(hub, entry, key)
        self._key = key
        self._attr_name = name
        self._attr_native_unit_of_measurement = unit
        self._attr_device_class = device_class
        self._attr_icon = icon
        self._attr_suggested_display_precision = precision

    @property
    def native_value(self):
        return self._hub.attrs.get(self._key)


class EnergySensor(_Base):
    """Estimated heat delivered to the radiators (needs the return sensor and the flow rate)."""
    _attr_name = "Heat delivered (estimate)"
    _attr_device_class = SensorDeviceClass.ENERGY
    _attr_native_unit_of_measurement = UnitOfEnergy.KILO_WATT_HOUR
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_suggested_display_precision = 1

    def __init__(self, hub, entry):
        super().__init__(hub, entry, "heat_energy")

    @property
    def native_value(self):
        return round(self._hub.energy_kwh, 3)


class StatSensor(_Base):
    def __init__(self, hub, entry, key, name, fn, unit="logs", icon="mdi:fire", device_class=None, precision=None):
        super().__init__(hub, entry, key)
        self._attr_name = name
        self._fn = fn
        self._attr_native_unit_of_measurement = unit
        self._attr_icon = icon
        self._attr_device_class = device_class
        if precision is not None:
            self._attr_suggested_display_precision = precision

    @property
    def native_value(self):
        return self._fn(self._hub)


class TextSensor(_Base):
    def __init__(self, hub, entry, key, name, icon):
        super().__init__(hub, entry, key)
        self._key = key
        self._attr_name = name
        self._attr_icon = icon

    @property
    def native_value(self):
        return self._hub.attrs.get(self._key)


class ZoneSensor(_Base):
    _attr_name = "Safety zone"
    _attr_icon = "mdi:shield-half-full"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ZONES

    def __init__(self, hub, entry):
        super().__init__(hub, entry, "safety_zone")

    @property
    def native_value(self):
        return self._hub.attrs.get("safety_zone")


class StoveStatusSensor(_Base):
    _attr_name = "Fire status"
    _attr_icon = "mdi:fireplace"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = STATES

    def __init__(self, hub, entry):
        super().__init__(hub, entry, "fire_status")

    @property
    def native_value(self):
        return self._hub.status


class LastLogsSensor(_Base):
    _attr_name = "Last logs added"
    _attr_icon = "mdi:history"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, hub, entry):
        super().__init__(hub, entry, "last_logs")

    @property
    def native_value(self):
        if not self._hub.events:
            return None
        return dt_util.parse_datetime(self._hub.events[-1]["ts"])

    @property
    def extra_state_attributes(self):
        ev = self._hub.events
        times = [dt_util.parse_datetime(e["ts"]) for e in ev]
        gaps = [(b - a).total_seconds() / 60 for a, b in zip(times, times[1:])][-5:]
        sug = self._hub.suggestions()
        return {
            "logs_added_last_24h": self._hub.logs_last_days(1),
            "average_minutes_between_logs": round(sum(gaps) / len(gaps)) if gaps else None,
            "suggested_flue_low_temp": sug.get("flue_low_temp"),
            "suggested_refuel_water_temp": sug.get("refuel_water_temp"),
            "history": ev[-5:],
        }


class LastFireSensor(_Base):
    """When the stove was last lit after being out for a while."""
    _attr_name = "Last fire started"
    _attr_icon = "mdi:fire"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, hub, entry):
        super().__init__(hub, entry, "last_fire_start")

    @property
    def native_value(self):
        return self._hub.last_fire_start
