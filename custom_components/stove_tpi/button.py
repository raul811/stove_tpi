from homeassistant.components.button import ButtonEntity
from homeassistant.helpers.device_registry import DeviceInfo

from .const import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    hub = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([LogsAddedButton(hub, entry), ChimneyCleanedButton(hub, entry)])


class LogsAddedButton(ButtonEntity):
    """Press it when you put logs on the fire."""
    _attr_has_entity_name = True
    _attr_name = "Logs added"
    _attr_icon = "mdi:fire-circle"

    def __init__(self, hub, entry):
        self._hub = hub
        self._attr_unique_id = f"{entry.entry_id}_logs_added"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)}, name="Stove")

    async def async_press(self):
        await self._hub.async_logs_added()


class ChimneyCleanedButton(ButtonEntity):
    """Press it after you cleaned the chimney: the burning hours start again from zero."""
    _attr_has_entity_name = True
    _attr_name = "Chimney cleaned"
    _attr_icon = "mdi:broom"

    def __init__(self, hub, entry):
        self._hub = hub
        self._attr_unique_id = f"{entry.entry_id}_chimney_cleaned"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)}, name="Stove")

    async def async_press(self):
        self._hub.reset_chimney()
        await self._hub.async_save()
