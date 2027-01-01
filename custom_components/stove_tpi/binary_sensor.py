from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.helpers.device_registry import DeviceInfo

from .const import CONF_FLUE, CONF_LOCK, DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    hub = hass.data[DOMAIN][entry.entry_id]
    entities = [
        AddLogsSensor(hub, entry), PumpRunningSensor(hub, entry), WaterProblemSensor(hub, entry),
        HighTempSensor(hub, entry, "water_high", "Water temperature high"),
        HighTempSensor(hub, entry, "water_critical", "Water temperature critical"),
    ]
    if {**entry.data, **entry.options}.get(CONF_FLUE):
        entities.append(HighTempSensor(hub, entry, "flue_high", "Flue gas temperature high"))
    if {**entry.data, **entry.options}.get(CONF_LOCK):
        entities.append(EspSafeModeSensor(hub, entry))
    async_add_entities(entities)


class _Base(BinarySensorEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, hub, entry, suffix):
        self._hub = hub
        self._attr_unique_id = f"{entry.entry_id}_{suffix}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)}, name="Stove")

    async def async_added_to_hass(self):
        self.async_on_remove(self._hub.add_listener(self.async_write_ha_state))


class AddLogsSensor(_Base):
    """ON when the fire is dying and the house still needs heat."""
    _attr_name = "Add logs"
    _attr_icon = "mdi:fire-alert"

    def __init__(self, hub, entry):
        super().__init__(hub, entry, "add_logs")

    @property
    def is_on(self):
        return self._hub.add_logs


class PumpRunningSensor(_Base):
    _attr_name = "Pump running"
    _attr_device_class = BinarySensorDeviceClass.RUNNING

    def __init__(self, hub, entry):
        super().__init__(hub, entry, "pump_running")

    @property
    def is_on(self):
        return self._hub.attrs.get("pump_running")


class EspSafeModeSensor(_Base):
    """ON while the ESP controller's own safety lock is forcing the pump on."""
    _attr_name = "ESP safe mode"
    _attr_icon = "mdi:shield-alert"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, hub, entry):
        super().__init__(hub, entry, "esp_safe_mode")

    @property
    def is_on(self):
        return self._hub.attrs.get("esp_safe_mode")


class WaterProblemSensor(_Base):
    """ON when the water temperature sensor is unavailable or has stopped reporting."""
    _attr_name = "Water sensor problem"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, hub, entry):
        super().__init__(hub, entry, "water_problem")

    @property
    def is_on(self):
        return self._hub.attrs.get("water_problem")


class HighTempSensor(_Base):
    """ON while a temperature is above its alert limit (set in the Settings)."""
    _attr_device_class = BinarySensorDeviceClass.HEAT

    def __init__(self, hub, entry, key, name):
        super().__init__(hub, entry, key)
        self._key = key
        self._attr_name = name

    @property
    def is_on(self):
        return self._hub.attrs.get(self._key)
