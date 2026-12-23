"""Listens to the mails of the IMAP integration and keeps the list of subscriptions."""
from __future__ import annotations

from datetime import date, datetime, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .book import RENEWS, SubscriptionBook, listing, manual_item, merge, total
from .const import CONF_DAYS, CONF_IMAP_ENTRIES, CONF_RATES, DOMAIN, EVENT_IMAP, EVENT_SUBSCRIPTION, SUBENTRY
from .parser import AKTIV, parse_mail
from .rates import async_fetch_rates

_LOGGER = logging.getLogger(__name__)


class SubscriptionManager:
    """One instance per Home Assistant."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.currency: str = hass.config.currency
        self._accounts: list[str] = entry.options.get(CONF_IMAP_ENTRIES) or []
        self._days = int(entry.options.get(CONF_DAYS, 3))
        self._store: Store[dict[str, Any]] = Store(hass, 1, DOMAIN)
        self._listeners: list = []
        self._told: dict[str, str] = {}  # id: renewal that was already announced
        self.rates: dict[str, float] = {}
        self.book = SubscriptionBook()
        self.items: list[dict[str, Any]] = []

    async def async_start(self) -> None:
        data = await self._store.async_load() or {}
        self.book = SubscriptionBook(data.get("items"), data.get("removed"))
        self.rates, self._told = data.get("rates") or {}, data.get("told") or {}
        self.refresh()
        self.entry.async_on_unload(self.hass.bus.async_listen(EVENT_IMAP, self.async_handle_mail))
        self.entry.async_on_unload(async_track_time_change(self.hass, self._midnight, hour=0, minute=0, second=10))
        self.entry.async_on_unload(async_track_time_change(self.hass, self._morning, hour=9, minute=0, second=0))
        if self.entry.options.get(CONF_RATES, True):
            self.entry.async_create_background_task(self.hass, self._update_rates(), "exchange rates")
            # the bank publishes the day's rates at about 16:00
            self.entry.async_on_unload(async_track_time_change(self.hass, self._update_rates, hour=17, minute=self._minute, second=0))

    @property
    def _minute(self) -> int:
        """Not everybody at the same time."""
        return sum(self.entry.entry_id.encode()) % 60

    async def _update_rates(self, _now: datetime | None = None) -> None:
        if rates := await async_fetch_rates(self.hass):
            self.rates = rates
            self._changed()

    @callback
    def async_add_listener(self, listener) -> Any:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    @callback
    def _midnight(self, _now: datetime) -> None:
        self._changed()

    @callback
    def _morning(self, _now: datetime) -> None:
        """Tell about the renewals a few days ahead."""
        today = dt_util.now().date()
        for item in self.items:
            renews = item.get("megujul")
            if item["allapot"] != AKTIV or not renews or self._told.get(item["id"]) == renews:
                continue
            days = (date.fromisoformat(renews) - today).days
            if 0 <= days <= self._days:
                self._told[item["id"]] = renews
                self.hass.bus.async_fire(EVENT_SUBSCRIPTION, item | {"tortent": RENEWS, "nap": days})
        self._save()

    @callback
    def refresh(self) -> None:
        today = dt_util.now().date()
        self.book.roll(today)
        manual = [
            manual_item(sub.subentry_id, dict(sub.data), today) for sub in self.entry.subentries.values() if sub.subentry_type == SUBENTRY
        ]
        self.items = listing(merge(manual, list(self.book.items.values())), self.rates, self.currency, today)
        for listener in list(self._listeners):
            listener()

    @callback
    def _save(self) -> None:
        self._store.async_delay_save(
            lambda: {"items": self.book.items, "removed": self.book.removed, "rates": self.rates, "told": self._told}, 2
        )

    @callback
    def _changed(self) -> None:
        self.refresh()
        self._save()

    @callback
    def async_handle_mail(self, event: Event) -> None:
        data = event.data
        if data.get("entry_id") not in self._accounts:
            return
        custom = data.get("custom")
        text = custom if isinstance(custom, str) and custom.strip() else data.get("text") or ""
        when = _when(data.get("date"))
        news = []
        for update in parse_mail(data.get("sender") or "", data.get("subject") or "", text, when.date()):
            _LOGGER.debug("Subscription mail: %s", update["allapot"])
            if result := self.book.apply(update, when.date()):
                news.append(result)
        self._changed()
        # a mail read again after a restart, or an old one, is not news
        if dt_util.now() - when > timedelta(hours=12):
            return
        for what, item in news:
            shown = next((i for i in self.items if i["id"] == item["id"]), None) or {k: item[k] for k in ("id", "nev") if k in item}
            self.hass.bus.async_fire(EVENT_SUBSCRIPTION, shown | {"tortent": what})

    @callback
    def async_remove(self, key: str) -> bool:
        if key in self.entry.subentries:
            return self.hass.config_entries.async_remove_subentry(self.entry, key)
        done = self.book.remove(key, dt_util.now().date())
        if done:
            self._changed()
        return done

    @property
    def monthly(self) -> float:
        return total(self.items)


def _when(value: Any) -> datetime:
    """Local time of the mail (the event has a datetime, or a string if it was fired by hand)."""
    if isinstance(value, str):
        value = dt_util.parse_datetime(value)
    if not isinstance(value, datetime):
        return dt_util.now()
    if value.tzinfo is None:
        value = value.replace(tzinfo=dt_util.UTC)
    return dt_util.as_local(value)
