from pathlib import Path

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.storage import Store
from homeassistant.loader import async_get_integration
from homeassistant.helpers.typing import ConfigType

from .const import *
from .hub import Hub

PLATFORMS = [Platform.CLIMATE, Platform.BINARY_SENSOR, Platform.SENSOR, Platform.BUTTON]

# Changing these needs a reload. Everything else (thresholds, notifications, schedule) applies live.
STRUCT_KEYS = [
    CONF_INDOOR, CONF_OUTDOOR, CONF_WATER, CONF_FLUE, CONF_PUMP, CONF_LOCK, CONF_RETURN,
    CONF_CYCLE, CONF_TREND_WINDOW, CONF_MIN_ON,
    CONF_P_AWAY, CONF_P_ECO, CONF_P_COMFORT, CONF_P_BOOST,
]


CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the dashboard card that ships with the integration and load it in the frontend."""
    from homeassistant.components.frontend import add_extra_js_url
    from homeassistant.components.http import StaticPathConfig

    integration = await async_get_integration(hass, DOMAIN)
    www = Path(__file__).parent / "www"
    await hass.http.async_register_static_paths([StaticPathConfig(CARD_BASE_URL, str(www), False)])
    add_extra_js_url(hass, f"{CARD_BASE_URL}/{CARD_FILE}?v={integration.version}")
    return True


def _struct(entry):
    conf = {**entry.data, **entry.options}
    return tuple(conf.get(k) or None for k in STRUCT_KEYS)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    hub = Hub(hass, entry, Store(hass, 1, f"{DOMAIN}_{entry.entry_id}_events"))
    hub.struct = _struct(entry)
    await hub.async_load()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = hub
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_updated))
    return True


async def _updated(hass: HomeAssistant, entry: ConfigEntry) -> None:
    hub = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    if hub is None or hub.struct != _struct(entry):
        await hass.config_entries.async_reload(entry.entry_id)
    else:
        hub.apply_options({**entry.data, **entry.options})


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    hub = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    if hub is not None:
        await hub.async_save()
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return ok
