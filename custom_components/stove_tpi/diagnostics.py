"""Download diagnostics from the integration page, useful for bug reports."""
from homeassistant.components.diagnostics import async_redact_data

from .const import CONF_NOTIFY_SERVICE, DOMAIN

REDACT = {CONF_NOTIFY_SERVICE}


async def async_get_config_entry_diagnostics(hass, entry):
    hub = hass.data[DOMAIN][entry.entry_id]
    return {
        "entry": {
            "data": async_redact_data(dict(entry.data), REDACT),
            "options": async_redact_data(dict(entry.options), REDACT),
        },
        "settings": hub.settings,
        "fire_status": hub.status,
        "live_values": hub.attrs,
        "logs_added_history": hub.events[-20:],
        "last_pump_on": hub.last_pump_on.isoformat() if hub.last_pump_on else None,
        "energy_kwh": round(hub.energy_kwh, 3),
        "today": hub.stats,
        "yesterday": hub.yesterday,
        "chimney_burn_hours": round(hub.chimney_min / 60, 1),
    }
