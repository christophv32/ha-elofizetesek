"""Monthly and yearly cost, the next renewal and the number of subscriptions."""
from __future__ import annotations

from datetime import date
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import SubscriptionEntity
from .manager import SubscriptionManager
from .parser import AKTIV


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    manager: SubscriptionManager = entry.runtime_data
    async_add_entities(
        [
            MonthlyCost(manager, entry, "monthly", "mdi:cash-sync"),
            YearlyCost(manager, entry, "yearly", "mdi:cash-multiple"),
            NextRenewal(manager, entry, "next", "mdi:calendar-refresh"),
            ActiveCount(manager, entry, "count", "mdi:playlist-check"),
        ]
    )


class _Cost(SubscriptionEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_suggested_display_precision = 0

    def __init__(self, manager: SubscriptionManager, entry: ConfigEntry, key: str, icon: str) -> None:
        super().__init__(manager, entry, key, icon)
        self._attr_native_unit_of_measurement = manager.currency


class MonthlyCost(_Cost):
    @property
    def native_value(self) -> float:
        return self.manager.monthly

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        items = self.manager.items
        # without a rate a price cannot be added: say so instead of a silently wrong sum
        return {"elofizetesek": items, "atvaltas_nelkul": sum(1 for i in items if i["allapot"] == AKTIV and i["havonta"] is None)}


class YearlyCost(_Cost):
    @property
    def native_value(self) -> float:
        return round(self.manager.monthly * 12, 2)


class NextRenewal(SubscriptionEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.DATE

    @property
    def _next(self) -> dict[str, Any] | None:
        return next((i for i in self.manager.items if i["allapot"] == AKTIV and i.get("megujul")), None)

    @property
    def native_value(self) -> date | None:
        return date.fromisoformat(self._next["megujul"]) if self._next else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {k: self._next[k] for k in ("nev", "osszeg", "penznem")} if self._next else {}


class ActiveCount(SubscriptionEntity, SensorEntity):
    _attr_native_unit_of_measurement = "db"

    @property
    def native_value(self) -> int:
        return sum(1 for i in self.manager.items if i["allapot"] == AKTIV)
