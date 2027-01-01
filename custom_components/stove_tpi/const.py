DOMAIN = "stove_tpi"

CONF_INDOOR = "indoor_sensor"
CONF_OUTDOOR = "outdoor_sensor"
CONF_WATER = "water_sensor"
CONF_TREND_WINDOW = "trend_window_min"
CONF_FLUE = "flue_sensor"
CONF_LOCK = "safety_lock_sensor"
CONF_AUTO_TUNE = "auto_tune_logs"
CONF_FLUE_LOW = "flue_low_temp"
CONF_REFUEL_TREND = "refuel_trend"
CONF_REFUEL_WATER = "refuel_water_temp"
CONF_REFUEL_DELAY = "refuel_delay_min"
CONF_PUMP = "pump_switch"
CONF_CYCLE = "cycle_min"
CONF_COEF_INT = "coef_int"
CONF_COEF_EXT = "coef_ext"
CONF_MIN_WATER = "min_water_temp"
CONF_MAX_WATER = "max_water_temp"
CONF_MIN_ON = "min_on_seconds"
CONF_COOL_TREND = "cooling_trend"
CONF_COOL_WATER = "cooling_water_temp"
CONF_P_AWAY = "preset_away"
CONF_P_ECO = "preset_eco"
CONF_P_COMFORT = "preset_comfort"
CONF_P_BOOST = "preset_boost"

DEFAULTS = {
    CONF_CYCLE: 10,
    CONF_COEF_INT: 0.6,
    CONF_COEF_EXT: 0.01,
    CONF_MIN_WATER: 45,
    CONF_MAX_WATER: 65,
    CONF_MIN_ON: 60,
    CONF_TREND_WINDOW: 10,
    CONF_FLUE_LOW: 90,
    CONF_REFUEL_TREND: -5,
    CONF_REFUEL_WATER: 58,
    CONF_REFUEL_DELAY: 10,
    CONF_COOL_TREND: -20,
    CONF_COOL_WATER: 55,
    CONF_P_AWAY: 15,
    CONF_P_ECO: 18,
    CONF_P_COMFORT: 21,
    CONF_P_BOOST: 23,
}

LOGS_COOLDOWN_MIN = 10   # after "Logs added", don't ask again for this long

# key: (name, min, max, step, unit, icon)
TUNABLES = {
    CONF_COEF_INT: ("Indoor coefficient", 0, 5, 0.01, None, "mdi:home-thermometer"),
    CONF_COEF_EXT: ("Outdoor coefficient", 0, 1, 0.001, None, "mdi:weather-snowy"),
    CONF_MIN_WATER: ("Pump off below water temp", 30, 60, 1, "°C", "mdi:thermometer-low"),
    CONF_MAX_WATER: ("Pump forced on above water temp", 50, 70, 1, "°C", "mdi:thermometer-alert"),
    CONF_COOL_TREND: ("Cooling cut-off trend", -60, 0, 1, "°C/h", "mdi:trending-down"),
    CONF_COOL_WATER: ("Cooling cut-off below water temp", 40, 70, 1, "°C", "mdi:thermometer-low"),
    CONF_FLUE_LOW: ("Fire low below flue temp", 30, 300, 1, "°C", "mdi:chimney"),
    CONF_REFUEL_TREND: ("Add logs trend (no flue sensor)", -60, 0, 1, "°C/h", "mdi:trending-down"),
    CONF_REFUEL_WATER: ("Add logs below water temp (no flue sensor)", 40, 70, 1, "°C", "mdi:thermometer-low"),
    CONF_REFUEL_DELAY: ("Wait before add logs", 0, 30, 1, "min", "mdi:timer-sand"),
}

# ---- version 2.2 additions -------------------------------------------------
CONF_RETURN = "return_sensor"
CONF_STALE_MIN = "stale_minutes"
CONF_OVERHEAT_RELEASE = "overheat_release"
CONF_EXERCISE_DAYS = "exercise_days"
CONF_FLOW = "flow_lpm"
CONF_WATER_HIGH = "water_high_temp"
CONF_FLUE_HIGH = "flue_high_temp"
CONF_HIGH_REMIND = "high_remind_min"
CONF_WATER_CRITICAL = "water_critical_temp"
CONF_CRITICAL_REMIND = "critical_remind_min"
CONF_START_FLUE = "fire_start_flue_temp"
CONF_START_TREND = "fire_start_trend"
CONF_OVERHEAT_FORECAST = "overheat_forecast_min"
CONF_CHIMNEY_HOURS = "chimney_hours"
CONF_SUMMARY_ENABLED = "summary_enabled"
CONF_SUMMARY_TIME = "summary_time"
CONF_NOTIFY_SERVICE = "notify_service"
CONF_NOTIFY_EVENTS = "notify_events"
CONF_NOTIFY_PERSISTENT = "notify_persistent"
CONF_SCHEDULE_ENABLED = "schedule_enabled"
CONF_NIGHT_START = "night_start"
CONF_NIGHT_END = "night_end"
CONF_NIGHT_PRESET = "night_preset"

EVENT_NOTIFICATION = "stove_tpi_notification"
NOTIFY_KINDS = [
    "fire_started", "add_logs", "logs_soon", "overheating", "overheat_soon", "flue_high", "water_high", "water_critical",
    "esp_safe_mode", "sensor_failed", "fire_out", "daily_summary", "maintenance",
]
NIGHT_PRESETS = ["away", "eco", "comfort", "boost"]
NOTIFY_COOLDOWN_S = 1800   # same kind of message at most every 30 minutes
NOTIFY_COOLDOWN_BY_KIND = {"flue_high": 600, "water_high": 600, "water_critical": 30}   # high temperatures repeat sooner
CRITICAL_COOLING_TREND = -3   # °C/h: water falling at least this fast counts as cooling down
FIRE_OUT_FLUE = 40         # flue below this = the fire is out, even if the water is still warm
ADD_LOGS_HOT_MARGIN = 30   # the fire must have been this far above the low limit in the last 2 hours
ADD_LOGS_REARM_S = 1800    # after an add-logs alert ended, wait this long before the next one
PEAK_WINDOW_MIN = 120
OVERHEAT_SUSTAIN_S = 300   # the forecast must hold this long (5 minutes) before it is sent
OVERHEAT_REARM_BELOW = 10  # sent once per heating cycle: re-armed when the water is this far below the limit
OVERHEAT_MIN_TREND = 15    # the water must rise at least this fast (°C/h) for a forecast
FIRE_OUT_CONFIRM_S = 600   # the flue must stay cold this long before 'the fire is out' is sent
FIRE_OUT_MIN_MINUTES = 10   # the fire must have been out this long before a new start counts
FIRE_START_HYSTERESIS = 15  # flue degrees below the start temperature before the fire counts as out
HIGH_HYSTERESIS = 3        # degrees below the limit before the alert is cleared
LOGS_SOON_MIN = 10         # "logs soon" when the estimate is this close
EXERCISE_SECONDS = 60      # pump exercise run time

TUNABLES.update({
    CONF_OVERHEAT_RELEASE: ("Overheat release margin", 0, 10, 1, "°C", "mdi:thermometer-chevron-down"),
    CONF_STALE_MIN: ("Water sensor stale after", 0, 60, 1, "min", "mdi:clock-alert-outline"),
    CONF_EXERCISE_DAYS: ("Pump exercise every", 0, 30, 1, "days", "mdi:pump"),
    CONF_FLOW: ("Radiator flow rate", 0, 60, 0.5, "L/min", "mdi:water-pump"),
    CONF_WATER_HIGH: ("Water high alert", 0, 90, 1, "°C", "mdi:thermometer-alert"),
    CONF_FLUE_HIGH: ("Flue gas high alert", 0, 400, 1, "°C", "mdi:chimney"),
    CONF_HIGH_REMIND: ("Warning alert repeat", 5, 240, 5, "min", "mdi:timer-alert-outline"),
    CONF_WATER_CRITICAL: ("Critical water alert", 0, 95, 1, "°C", "mdi:alert-octagon"),
    CONF_CRITICAL_REMIND: ("Critical alert repeat", 1, 60, 1, "min", "mdi:timer-alert-outline"),
    CONF_START_FLUE: ("Fire start flue temp", 0, 200, 1, "°C", "mdi:fire"),
    CONF_START_TREND: ("Fire start water trend", 0, 60, 1, "°C/h", "mdi:trending-up"),
    CONF_OVERHEAT_FORECAST: ("Overheat forecast", 0, 60, 1, "min", "mdi:alarm-light-outline"),
    CONF_CHIMNEY_HOURS: ("Chimney cleaning every", 0, 2000, 10, "h", "mdi:broom"),
})
DEFAULTS.update({
    CONF_OVERHEAT_RELEASE: 3,
    CONF_STALE_MIN: 5,
    CONF_EXERCISE_DAYS: 3,
    CONF_FLOW: 0,
    CONF_WATER_HIGH: 65,
    CONF_HIGH_REMIND: 30,
    CONF_FLUE_HIGH: 150,
    CONF_WATER_CRITICAL: 75,
    CONF_CRITICAL_REMIND: 10,
    CONF_START_FLUE: 60,
    CONF_START_TREND: 10,
    CONF_OVERHEAT_FORECAST: 15,
    CONF_CHIMNEY_HOURS: 0,
    CONF_SUMMARY_ENABLED: False,
    CONF_SUMMARY_TIME: "22:30:00",
    CONF_NOTIFY_EVENTS: list(NOTIFY_KINDS),
    CONF_NOTIFY_PERSISTENT: False,
    CONF_SCHEDULE_ENABLED: False,
    CONF_NIGHT_START: "22:00:00",
    CONF_NIGHT_END: "06:00:00",
    CONF_NIGHT_PRESET: "eco",
})

CONF_NOTIFY_ENTITIES = "notify_entities_list"
CONF_TELEGRAM_CHATS = "telegram_chat_ids"
NOTIFY_ICONS = {
    "fire_started": "🪵",
    "overheat_soon": "🚨",
    "water_critical": "🆘",
    "daily_summary": "📊",
    "maintenance": "🧹",
    "add_logs": "🔥",
    "logs_soon": "⏳",
    "overheating": "🌡️",
    "flue_high": "🔥",
    "water_high": "♨️",
    "esp_safe_mode": "🛡️",
    "sensor_failed": "⚠️",
    "fire_out": "💨",
}

# Dashboard card: key -> (platform, unique id suffix). The thermostat publishes the real entity IDs
# (also after you renamed them) in its attribute `card_entities`.
CARD_ENTITIES = {
    "water_temperature": ("sensor", "water_temperature"),
    "flue_temperature": ("sensor", "flue_temperature"),
    "outdoor_temperature": ("sensor", "outdoor_temperature"),
    "water_trend": ("sensor", "water_trend_per_hour"),
    "pump_percent": ("sensor", "pump_on_percent"),
    "reason": ("sensor", "reason"),
    "safety_zone": ("sensor", "safety_zone"),
    "fire_status": ("sensor", "fire_status"),
    "logs_eta": ("sensor", "logs_eta_min"),
    "overheat_eta": ("sensor", "overheat_eta_min"),
    "burn_today": ("sensor", "burn_hours_today"),
    "pump_today": ("sensor", "pump_hours_today"),
    "max_water_today": ("sensor", "max_water_today"),
    "max_flue_today": ("sensor", "max_flue_today"),
    "starts_today": ("sensor", "fire_starts_today"),
    "logs_today": ("sensor", "logs_today"),
    "chimney_hours": ("sensor", "chimney_hours"),
    "last_logs": ("sensor", "last_logs"),
    "last_fire": ("sensor", "last_fire_start"),
    "return_temperature": ("sensor", "return_temperature"),
    "delta_t": ("sensor", "delta_t"),
    "heat_power": ("sensor", "heat_power_kw"),
    "pump_running": ("binary_sensor", "pump_running"),
    "add_logs": ("binary_sensor", "add_logs"),
    "water_problem": ("binary_sensor", "water_problem"),
    "water_high": ("binary_sensor", "water_high"),
    "water_critical": ("binary_sensor", "water_critical"),
    "flue_high": ("binary_sensor", "flue_high"),
    "esp_safe_mode": ("binary_sensor", "esp_safe_mode"),
    "logs_added": ("button", "logs_added"),
    "chimney_cleaned": ("button", "chimney_cleaned"),
}
CARD_BASE_URL = "/stove_tpi_static"
CARD_FILE = "stove-tpi-card.js"
