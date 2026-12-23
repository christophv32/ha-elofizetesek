"""Előfizetés-figyelő: what the subscriptions cost and when they renew."""
from __future__ import annotations

from pathlib import Path
from types import MappingProxyType

import voluptuous as vol

from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry, ConfigEntryState, ConfigSubentry
from homeassistant.const import Platform
from homeassistant.core import Event, HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .card import async_add_card, async_remove_card
from .const import CARD_URL, DOMAIN, EVENT_IMAP, SERVICE_ADD, SERVICE_REMOVE, SUBENTRY, VERSION
from .manager import SubscriptionManager
from .parser import CYCLES

PLATFORMS: list[Platform] = [Platform.CALENDAR, Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
MONEY = ["HUF", "EUR", "USD", "GBP", "CHF", "CZK", "PLN", "RON"]
ADD_SCHEMA = vol.Schema(
    {
        vol.Required("nev"): vol.All(cv.string, vol.Length(min=1, max=80)),
        vol.Required("osszeg"): vol.All(vol.Coerce(float), vol.Range(min=0)),
        vol.Optional("penznem", default="HUF"): vol.In(MONEY),
        vol.Optional("ciklus", default="ho"): vol.In(CYCLES),
        vol.Required("megujul"): cv.date,
    }
)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the bundled card and register the actions."""
    # IMAP may deliver its first mail while the entry is still loading: keep those until it is ready
    early: list[Event] = []

    @callback
    def keep(event: Event) -> None:
        early.append(event)

    hass.data[DOMAIN] = early, hass.bus.async_listen(EVENT_IMAP, keep)

    card = Path(__file__).parent / "frontend" / "elofizetesek-card.js"
    await hass.http.async_register_static_paths([StaticPathConfig(CARD_URL, str(card), True)])

    async def add(call: ServiceCall) -> None:
        """The same as the button on the page of the integration."""
        for entry in hass.config_entries.async_entries(DOMAIN):
            if entry.state is ConfigEntryState.LOADED:
                data = {**call.data, "megujul": call.data["megujul"].isoformat()}
                hass.config_entries.async_add_subentry(
                    entry, ConfigSubentry(data=MappingProxyType(data), subentry_type=SUBENTRY, title=data["nev"], unique_id=None)
                )
                return
        raise ServiceValidationError("Az Előfizetés-figyelő nincs beállítva.")

    async def remove(call: ServiceCall) -> None:
        for entry in hass.config_entries.async_entries(DOMAIN):
            if entry.state is ConfigEntryState.LOADED and entry.runtime_data.async_remove(call.data["id"]):
                return
        raise ServiceValidationError(f"Nincs ilyen előfizetés: {call.data['id']}")

    hass.services.async_register(DOMAIN, SERVICE_ADD, add, ADD_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_REMOVE, remove, vol.Schema({vol.Required("id"): cv.string}))
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    await async_add_card(hass, CARD_URL, VERSION)
    manager = SubscriptionManager(hass, entry)
    await manager.async_start()
    entry.runtime_data = manager
    if early := hass.data.pop(DOMAIN, None):
        mails, unsubscribe = early
        unsubscribe()
        for event in mails:
            manager.async_handle_mail(event)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    # also called when a subscription is added, changed or deleted by hand
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Deleted by the user: the card goes with the last entry."""
    if not any(e.entry_id != entry.entry_id for e in hass.config_entries.async_entries(DOMAIN)):
        await async_remove_card(hass, CARD_URL)


async def _async_reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
