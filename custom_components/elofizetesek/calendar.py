"""The renewals as a calendar."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .entity import SubscriptionEntity
from .parser import AKTIV, CYCLES, LEJAR, add_months


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([RenewalCalendar(entry.runtime_data, entry, "calendar", "mdi:calendar-refresh-outline")])


class RenewalCalendar(SubscriptionEntity, CalendarEntity):
    @property
    def event(self) -> CalendarEvent | None:
        today = dt_util.now().date()
        return next(iter(self._between(today, today + timedelta(days=800))), None)

    async def async_get_events(self, hass: HomeAssistant, start_date: datetime, end_date: datetime) -> list[CalendarEvent]:
        return self._between(dt_util.as_local(start_date).date(), dt_util.as_local(end_date).date())

    def _between(self, start: date, end: date) -> list[CalendarEvent]:
        out = []
        for item in self.manager.items:
            if not item.get("megujul") or item["allapot"] not in (AKTIV, LEJAR):
                continue
            first = day = date.fromisoformat(item["megujul"])
            count = 0
            while day < end:
                if day >= start:
                    out.append(_event(item, day))
                if item["allapot"] == LEJAR:
                    break
                count += 1
                day = add_months(first, CYCLES[item["ciklus"]] * count)
        return sorted(out, key=lambda e: (e.start, e.summary))


def _event(item: dict[str, Any], day: date) -> CalendarEvent:
    what = "lejár" if item["allapot"] == LEJAR else "megújul"
    amount = item["uj_osszeg"] if item.get("uj_osszeg") and day.isoformat() >= (item.get("uj_ettol") or "9") else item.get("osszeg")
    return CalendarEvent(
        start=day, end=day + timedelta(days=1), summary=f"{item['nev']} {what}", uid=f"{item['id']}-{day}",
        description=f"{amount:g} {item['penznem']}" if amount and what == "megújul" else None,
    )
