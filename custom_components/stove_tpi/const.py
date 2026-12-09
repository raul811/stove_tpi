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
    CONF_REFUEL_DELAY: 3,
    CONF_COOL_TREND: -10,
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
CONF_START_FLUE = "fire_start_flue_temp"
CONF_START_TREND = "fire_start_trend"
CONF_NOTIFY_SERVICE = "notify_service"
CONF_NOTIFY_EVENTS = "notify_events"
CONF_NOTIFY_PERSISTENT = "notify_persistent"
CONF_SCHEDULE_ENABLED = "schedule_enabled"
CONF_NIGHT_START = "night_start"
CONF_NIGHT_END = "night_end"
CONF_NIGHT_PRESET = "night_preset"

EVENT_NOTIFICATION = "stove_tpi_notification"
NOTIFY_KINDS = [
    "fire_started", "add_logs", "logs_soon", "overheating", "flue_high", "water_high",
    "esp_safe_mode", "sensor_failed", "fire_out",
]
NIGHT_PRESETS = ["away", "eco", "comfort", "boost"]
NOTIFY_COOLDOWN_S = 1800   # same kind of message at most every 30 minutes
NOTIFY_COOLDOWN_BY_KIND = {"flue_high": 600, "water_high": 600}   # high temperatures repeat sooner
HIGH_REMIND_S = 600        # while a temperature stays high, remind every 10 minutes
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
    CONF_START_FLUE: ("Fire start flue temp", 0, 200, 1, "°C", "mdi:fire"),
    CONF_START_TREND: ("Fire start water trend", 0, 60, 1, "°C/h", "mdi:trending-up"),
})
DEFAULTS.update({
    CONF_OVERHEAT_RELEASE: 3,
    CONF_STALE_MIN: 5,
    CONF_EXERCISE_DAYS: 3,
    CONF_FLOW: 0,
    CONF_WATER_HIGH: 60,
    CONF_FLUE_HIGH: 150,
    CONF_START_FLUE: 60,
    CONF_START_TREND: 10,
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
    "add_logs": "🔥",
    "logs_soon": "⏳",
    "overheating": "🌡️",
    "flue_high": "🔥",
    "water_high": "♨️",
    "esp_safe_mode": "🛡️",
    "sensor_failed": "⚠️",
    "fire_out": "💨",
}
