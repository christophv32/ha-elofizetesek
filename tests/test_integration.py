"""Config flow, subscriptions by hand, mails through the IMAP event, calendar."""
from datetime import datetime
from types import MappingProxyType
from zoneinfo import ZoneInfo

import pytest
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.elofizetesek.const import CARD_URL, DOMAIN, EVENT_SUBSCRIPTION, IMAP_TEMPLATE, RATES_URL

from .mails import MAILS

TZ = ZoneInfo("Europe/Budapest")
XML = "<Cube><Cube currency='USD' rate='1.25'/><Cube currency='HUF' rate='400'/></Cube>"


@pytest.fixture
async def imap(hass: HomeAssistant, freezer, aioclient_mock):
    hass.config.currency = "HUF"
    aioclient_mock.get(RATES_URL, text=XML)
    await hass.config.async_set_time_zone("Europe/Budapest")
    freezer.move_to(datetime(2027, 1, 15, 8, 0, tzinfo=TZ))
    entry = MockConfigEntry(domain="imap", title="minta@example.com", data={"server": "imap.example.com"})
    entry.add_to_hass(hass)
    return entry


async def setup(hass, *accounts, **extra):
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"imap_entries": [a.entry_id for a in accounts], "setup_imap": False, "rates": True, "days": 3, **extra}
    )
    await hass.async_block_till_done(wait_background_tasks=True)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    return hass.config_entries.async_entries(DOMAIN)[0]


def state(hass, key):
    return hass.states.get(next(e.entity_id for e in er.async_get(hass).entities.values() if e.platform == DOMAIN and e.translation_key == key))


async def mail(hass, imap, name, **extra):
    sender, subject, text = MAILS[name]
    hass.bus.async_fire("imap_content", {"entry_id": imap.entry_id, "sender": sender, "subject": subject, "text": text, "date": datetime.now(TZ), **extra})
    await hass.async_block_till_done()


async def test_mails_to_sum(hass: HomeAssistant, imap):
    events = []
    hass.bus.async_listen(EVENT_SUBSCRIPTION, callback(lambda e: events.append(e.data)))
    await setup(hass, imap)
    assert state(hass, "monthly").state == "0"
    await mail(hass, imap, "stripe")
    await mail(hass, imap, "apple_raise")
    assert float(state(hass, "monthly").state) == 9144 + 1990
    assert float(state(hass, "yearly").state) == (9144 + 1990) * 12
    assert state(hass, "monthly").attributes["unit_of_measurement"] == "HUF"
    assert state(hass, "count").state == "2" and state(hass, "next").state == "2027-01-19"
    assert [(e["nev"], e["tortent"]) for e in events] == [("Minta Pro", "uj"), ("Minta Music Individual", "dragul")]
    await mail(hass, imap, "alza", entry_id="masik")
    assert state(hass, "count").state == "2"


async def test_reminder(hass: HomeAssistant, imap, freezer):
    events = []
    await setup(hass, imap)
    await mail(hass, imap, "apple_raise")
    hass.bus.async_listen(EVENT_SUBSCRIPTION, callback(lambda e: events.append((e.data["tortent"], e.data["nap"]))))
    for day in (15, 16, 17):
        freezer.move_to(datetime(2027, 1, day, 9, 0, 0, 500000, tzinfo=TZ))
        async_fire_time_changed(hass, datetime(2027, 1, day, 9, 0, 0, 500000, tzinfo=TZ))
        await hass.async_block_till_done()
    assert events == [("megujul", 3)]  # once, three days ahead


async def test_by_hand(hass: HomeAssistant, imap):
    entry = await setup(hass)
    flow = await hass.config_entries.subentries.async_init((entry.entry_id, "elofizetes"), context={"source": config_entries.SOURCE_USER})
    assert flow["type"] is FlowResultType.FORM
    data = {"nev": "Minta TV", "osszeg": 10.0, "penznem": "EUR", "ciklus": "ho", "megujul": "2026-11-20"}
    result = await hass.config_entries.subentries.async_configure(flow["flow_id"], data)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert float(state(hass, "monthly").state) == 4000 and state(hass, "next").state == "2027-01-20"
    (key,) = entry.subentries
    flow = await hass.config_entries.subentries.async_init((entry.entry_id, "elofizetes"), context={"source": "reconfigure", "subentry_id": key})
    await hass.config_entries.subentries.async_configure(flow["flow_id"], data | {"osszeg": 12.0})
    await hass.async_block_till_done(wait_background_tasks=True)
    assert float(state(hass, "monthly").state) == 4800
    # the form on the card
    await hass.services.async_call(DOMAIN, "hozzaadas", {"nev": "Klub", "osszeg": 1200, "ciklus": "ev", "megujul": "2027-03-01"}, blocking=True)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert float(state(hass, "monthly").state) == 4900
    with pytest.raises(vol.Invalid):
        await hass.services.async_call(DOMAIN, "hozzaadas", {"nev": "", "osszeg": 1, "megujul": "2027-03-01"}, blocking=True)
    await hass.services.async_call(DOMAIN, "torles", {"id": key}, blocking=True)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert state(hass, "count").state == "1"
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "torles", {"id": "nincs"}, blocking=True)


async def test_calendar(hass: HomeAssistant, imap):
    await setup(hass, imap)
    await mail(hass, imap, "apple_raise")
    calendar = state(hass, "calendar").entity_id
    answer = await hass.services.async_call(
        "calendar", "get_events", {"entity_id": calendar, "start_date_time": "2027-01-01 00:00:00", "end_date_time": "2027-04-01 00:00:00"},
        blocking=True, return_response=True,
    )
    assert [(e["start"], e["description"]) for e in answer[calendar]["events"]] == [("2027-01-19", "2190 HUF"), ("2027-02-19", "2190 HUF"), ("2027-03-19", "2190 HUF")]


async def test_without_rates(hass: HomeAssistant, freezer, aioclient_mock):
    hass.config.currency = "HUF"
    aioclient_mock.get(RATES_URL, status=503)
    entry = await setup(hass)
    hass.config_entries.async_add_subentry(entry, config_entries.ConfigSubentry(
        data=MappingProxyType({"nev": "A", "osszeg": 5, "penznem": "USD", "ciklus": "ho", "megujul": "2026-01-01"}), subentry_type="elofizetes", title="A", unique_id=None))
    await hass.async_block_till_done(wait_background_tasks=True)
    assert state(hass, "monthly").state == "0" and state(hass, "monthly").attributes["atvaltas_nelkul"] == 1


async def test_options_card_and_early_mail(hass: HomeAssistant, imap, hass_client):
    from homeassistant.setup import async_setup_component

    assert await async_setup_component(hass, DOMAIN, {})
    await mail(hass, imap, "zwift")
    entry = await setup(hass, imap)
    assert state(hass, "count").state == "1"
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(flow["flow_id"], {"imap_entries": [imap.entry_id], "setup_imap": True, "rates": False, "days": 7})
    await hass.async_block_till_done(wait_background_tasks=True)
    assert imap.data["custom_event_data_template"] == IMAP_TEMPLATE
    assert (await (await hass_client()).get(CARD_URL)).status == 200
