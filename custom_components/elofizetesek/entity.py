"""Common parts of the entities."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN
from .manager import SubscriptionManager


class SubscriptionEntity(Entity):
    """Follows the list of subscriptions."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    # personal data: shown, but not written into the history database
    _unrecorded_attributes = frozenset({"elofizetesek", "nev", "osszeg", "message", "description"})

    def __init__(self, manager: SubscriptionManager, entry: ConfigEntry, key: str, icon: str) -> None:
        self.manager = manager
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_icon = icon
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name=entry.title, entry_type=DeviceEntryType.SERVICE
        )

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.manager.async_add_listener(self.async_write_ha_state))
