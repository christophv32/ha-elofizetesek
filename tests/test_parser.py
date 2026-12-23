"""Recognition, merging and sums, without Home Assistant."""
from datetime import date

import pytest

from custom_components.elofizetesek.book import CANCELLED, ENDING, NEW, RAISED, SubscriptionBook, convert, listing, manual_item, merge, total
from custom_components.elofizetesek.parser import add_months, amounts, find_date, parse_mail
from custom_components.elofizetesek.rates import parse_rates

from .mails import MAILS

TODAY = date(2027, 1, 15)
RATES = {"HUF": 400.0, "USD": 1.25}


def parse(name, when=TODAY):
    return parse_mail(*MAILS[name], when)


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("apple_raise", ("Minta Music Individual", 1990, "HUF", "ho", "2027-01-19", "aktiv")),
        ("apple_after", ("Minta Music Individual", 2190, "HUF", "ho", "2027-02-19", "aktiv")),
        ("apple_end", ("Minta360 Premium 200GB Annual", 13990, "HUF", "ev", "2027-01-25", "lejar")),
        ("google", ("Minta Tárhely", 6900, "HUF", "ev", "2027-02-04", "aktiv")),
        ("stripe", ("Minta Pro", 22.86, "EUR", "ho", "2027-02-14", "aktiv")),
        ("stripe_promo", ("Minta Labs Starter", 7.62, "USD", "ho", "2027-02-06", "aktiv")),
        ("chatgpt", ("ChatGPT Plus", 25.4, "USD", "ho", "2027-02-15", "aktiv")),
        ("telekom", ("Telekom otthoni", 8759, "HUF", "ho", "2027-01-29", "aktiv")),
        ("alza", ("AlzaPlus+", 5990, "HUF", "ev", "2027-01-22", "aktiv")),
        ("prime_end", ("Amazon Prime", None, None, None, "2027-02-12", "lejar")),
        ("tractive", ("Tractive", 39600, "HUF", "ketev", "2029-01-14", "aktiv")),
        ("zwift", ("Zwift", 19.99, "EUR", "ho", "2027-02-15", "aktiv")),
        ("zwift_end", ("Zwift", None, None, None, None, "lemondva")),
        ("paddle_end", ("MintaJáték", None, None, None, None, "lemondva")),
        ("generic_hu", ("Mintatv", 3990, "HUF", "ho", "2027-02-01", "aktiv")),
    ],
)
def test_recognised(name, expected):
    (u,) = parse(name)
    day = u.get("megujul")
    assert (u["nev"], u.get("osszeg"), u.get("penznem"), u.get("ciklus"), day.isoformat() if day else None, u["allapot"]) == expected


@pytest.mark.parametrize("name", ["apple_app", "stripe_once", "failed", "newsletter", "shop"])
def test_ignored(name):
    assert parse(name) == []


def test_forwarded():
    sender, subject, text = MAILS["google"]
    body = f"---------- Továbbított levél --------- Feladó: Google Play <{sender}> Dátum: 2027. jan. 3., V, 17:48 Tárgy: {subject} Címzett: <x@example.com> {text}"
    assert parse_mail("x@example.com", f"Fwd: {subject}", body, TODAY) == parse("google")


def test_amounts():
    text = "Ft 39,600.00 · 2 890,00 HUF · HUF1,490.00 · $20.00 · 19,99 € · 6 900 Ft/év · 5990 Ft-ért · 1.234,50 EUR"
    assert [(a, c) for a, c, _ in amounts(text)] == [
        (39600, "HUF"), (2890, "HUF"), (1490, "HUF"), (20, "USD"), (19.99, "EUR"), (6900, "HUF"), (5990, "HUF"), (1234.5, "EUR")]


def test_dates():
    assert add_months(date(2027, 1, 31), 1) == date(2027, 2, 28)
    assert add_months(date(2027, 2, 28), 1, 31) == date(2027, 3, 31)
    assert find_date("expires on 5 January", date(2026, 12, 20)) == date(2027, 1, 5)


def run(*steps):
    book, news = SubscriptionBook(), []
    for name, when in steps:
        book.roll(when)
        news += [r[0] for u in parse(name, when) if (r := book.apply(u, when))]
    return book, news


def test_announced_raise_is_told_once():
    book, news = run(("apple_raise", TODAY), ("apple_after", date(2027, 1, 19)))
    assert news == [RAISED]
    (item,) = listing(list(book.items.values()), {}, "HUF", date(2027, 1, 20))
    assert (item["osszeg"], item["regi_osszeg"], item["megujul"]) == (2190, 1990, "2027-02-19") and "uj_osszeg" not in item
    (later,) = listing(list(book.items.values()), {}, "HUF", date(2027, 6, 1))
    assert "regi_osszeg" not in later


def test_silent_raise():
    book, _ = run(("stripe", TODAY))
    update = parse("stripe", date(2027, 2, 14))[0] | {"osszeg": 25.4, "megujul": date(2027, 3, 14)}
    assert book.apply(update, date(2027, 2, 14))[0] == RAISED


def test_bill_that_varies_is_not_a_raise():
    assert run(("telekom", TODAY), ("telekom_more", date(2027, 2, 12)))[1] == [NEW]


def test_end_and_cancel():
    book, news = run(("zwift", TODAY), ("zwift_end", date(2027, 1, 20)), ("zwift_end", date(2027, 1, 21)))
    assert news == [NEW, CANCELLED]
    book.roll(date(2027, 1, 30))
    assert book.items == {}
    book, news = run(("apple_end", TODAY))
    assert news == [ENDING]
    assert total(listing(list(book.items.values()), {}, "HUF", TODAY)) == 0
    book.roll(date(2027, 1, 27))
    assert book.items == {}
    assert run(("paddle_end", TODAY), ("prime_end", TODAY)) [1] == []


def test_renewals_roll_on():
    book, _ = run(("chatgpt", TODAY))
    book.roll(date(2027, 5, 20))
    (item,) = book.items.values()
    assert item["megujul"] == "2027-06-15" and item["allapot"] == "aktiv"
    # a receipt was due every month
    book, _ = run(("stripe", TODAY))
    book.roll(date(2027, 2, 20))
    assert next(iter(book.items.values()))["allapot"] == "aktiv"
    book.roll(date(2027, 3, 5))
    (item,) = listing(list(book.items.values()), RATES, "HUF", date(2027, 3, 5))
    assert item["allapot"] == "bizonytalan" and not item["szamit"]


def test_sum_in_forint():
    book, _ = run(("stripe", TODAY), ("chatgpt", TODAY), ("alza", TODAY))
    items = listing(list(book.items.values()), RATES, "HUF", TODAY)
    assert {i["nev"]: i["havonta"] for i in items} == {"Minta Pro": 9144.0, "ChatGPT Plus": 8128.0, "AlzaPlus+": 499.17}
    assert total(items) == 17771.17
    assert [i["nev"] for i in items][0] == "AlzaPlus+"
    assert convert(1, "GBP", "HUF", RATES) is None and total(listing(list(book.items.values()), {}, "HUF", TODAY)) == 499.17


def test_removed_stays_away_until_a_new_mail():
    book, _ = run(("zwift", TODAY))
    assert book.remove("zwift", TODAY) and not book.remove("zwift", TODAY)
    assert book.apply(parse("zwift")[0], TODAY) is None
    assert book.apply(parse("zwift", date(2027, 2, 15))[0], date(2027, 2, 15))[0] == NEW


def test_by_hand_wins():
    manual = manual_item("abc", {"nev": "Minta Music", "osszeg": 1990, "penznem": "HUF", "ciklus": "ho", "megujul": "2026-10-31"}, TODAY)
    assert manual["megujul"] == "2027-01-31"
    book, _ = run(("apple_raise", TODAY), ("alza", TODAY))
    merged = merge([manual], list(book.items.values()))
    assert [(i["nev"], i.get("uj_osszeg")) for i in merged] == [("Minta Music", 2190), ("AlzaPlus+", None)]


def test_rates():
    xml = "<Cube><Cube time='2027-01-15'><Cube currency='USD' rate='1.0707'/><Cube currency=\"HUF\" rate=\"365.40\"/></Cube></Cube>"
    assert parse_rates(xml) == {"USD": 1.0707, "HUF": 365.4}
    assert parse_rates("<html>hiba</html>") == {}
