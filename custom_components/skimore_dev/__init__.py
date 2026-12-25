"""Skimore: lift, slope, map and opening-hour status from Skimore's public pages (DEV build)."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components import websocket_api
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
import homeassistant.helpers.config_validation as cv
from homeassistant.helpers.typing import ConfigType
import voluptuous as vol

from .const import DESTINATIONS, DOMAIN, SHOP_URL
from .coordinator import SkimoreConfigEntry, SkimoreCoordinator

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = [Platform.SENSOR]
CARD_URL = f"/{DOMAIN}_static/skimore-card-dev.js"
CARD_VERSION = "0.3.0-dev1"


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the dashboard card and register its data command."""
    card = Path(__file__).parent / "frontend" / "skimore-card-dev.js"
    await hass.http.async_register_static_paths([StaticPathConfig(CARD_URL, str(card), False)])
    add_extra_js_url(hass, f"{CARD_URL}?v={CARD_VERSION}")
    websocket_api.async_register_command(hass, ws_data)
    return True


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/data"})
@callback
def ws_data(hass: HomeAssistant, connection, msg: dict) -> None:
    """Return all selected destinations to the card."""
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    if not entries:
        connection.send_error(msg["id"], "not_found", "Skimore is not set up")
        return
    coordinator: SkimoreCoordinator = entries[0].runtime_data
    connection.send_result(
        msg["id"],
        {
            "shop_url": SHOP_URL,
            "destinations": [
                {**coordinator.data[slug], "name": DESTINATIONS[slug]}
                for slug in coordinator.slugs
                if slug in (coordinator.data or {})
            ],
        },
    )


async def async_setup_entry(hass: HomeAssistant, entry: SkimoreConfigEntry) -> bool:
    coordinator = SkimoreCoordinator(hass, entry)
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_reload))
    # The first fetch runs in the background so it never delays Home Assistant's startup.
    entry.async_create_background_task(hass, coordinator.async_refresh(), f"{DOMAIN}_first_refresh")
    return True


async def _reload(hass: HomeAssistant, entry: SkimoreConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: SkimoreConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
