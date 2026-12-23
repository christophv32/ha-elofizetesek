"""The list of subscriptions: merges the updates, rolls the renewals on, and adds them up."""
from __future__ import annotations

from datetime import date, timedelta
import re
from typing import Any

from .parser import AKTIV, CYCLES, LEJAR, LEMONDVA, add_months, slug

NEW, RAISED, ENDING, CANCELLED, RENEWS = "uj", "dragul", "lejar", "lemondva", "megujul"
UNSURE = "bizonytalan"  # a receipt was due but did not come
STATUS_TEXT = {AKTIV: "Aktív", LEJAR: "Lejár", LEMONDVA: "Lemondva", UNSURE: "Nem jött új számla"}
CYCLE_TEXT = {"ho": "havonta", "negyedev": "negyedévente", "felev": "félévente", "ev": "évente", "ketev": "kétévente"}
SHOW_RAISE = timedelta(days=60)
_FILLER = {"the", "a", "az", "premium", "subscription", "plan", "monthly", "annual", "yearly", "havi", "eves", "individual"}


def _same(one: dict[str, Any], other: dict[str, Any]) -> bool:
    """The same service can be written in two ways in two mails."""
    if one["id"] == other["id"]:
        return True
    a, b = (set(re.split("-", x["id"])) - _FILLER for x in (one, other))
    return bool(a and b) and len(a & b) / len(a | b) >= 0.75


class SubscriptionBook:
    """Subscriptions by id. ``items`` and ``removed`` are plain JSON data, ready to be stored."""

    def __init__(self, items: dict[str, dict[str, Any]] | None = None, removed: dict[str, str] | None = None) -> None:
        self.items = items or {}
        self.removed = removed or {}  # id: day when the user took it off

    def apply(self, update: dict[str, Any], when: date) -> tuple[str, dict[str, Any]] | None:
        """Merge an update. Returns what happened, and the subscription, if it is news."""
        update = {k: v.isoformat() if isinstance(v, date) else v for k, v in update.items()}
        stamp = when.isoformat()
        old = next((i for i in self.items.values() if _same(i, update)), None)
        if update["allapot"] == LEMONDVA and "osszeg" not in update and old is None:
            return None  # nothing is known about it, and it is over
        if any(_same({"id": key}, update) and stamp <= day for key, day in self.removed.items()):
            return None
        if old is None:
            if "osszeg" not in update or (update.get("megujul") or stamp) < stamp:
                return None
            self.items[update["id"]] = new = update | {"utolso_level": stamp}
            self._anchor(new)
            if new["allapot"] == LEJAR:
                return ENDING, new
            return (RAISED if "uj_osszeg" in new else NEW), new
        if stamp < old["utolso_level"]:
            for key, value in update.items():
                old.setdefault(key, value)
            return None
        news = None
        same_terms = update.get("penznem") == old.get("penznem") and update.get("ciklus") == old.get("ciklus")
        if update["allapot"] in (LEJAR, LEMONDVA):
            if old["allapot"] != update["allapot"]:
                news = ENDING if update["allapot"] == LEJAR else CANCELLED
        elif update.get("uj_osszeg", 0) and update["uj_osszeg"] != old.get("uj_osszeg"):
            news = RAISED
        elif same_terms and not old.get("valtozo") and update["osszeg"] > old["osszeg"] * 1.005:
            if update["osszeg"] != old.get("uj_osszeg"):  # not yet told
                news = RAISED
            update |= {"regi_osszeg": old["osszeg"], "dragult": stamp}
        for key in ("nev", "id", "szolgaltato"):  # the first name stays
            update.pop(key, None)
        if "osszeg" in update and update["osszeg"] == old.get("uj_osszeg"):
            old.pop("uj_osszeg"), old.pop("uj_ettol", None)
        old.update(update)
        old["utolso_level"] = stamp
        self._anchor(old)
        return (news, old) if news else None

    @staticmethod
    def _anchor(item: dict[str, Any]) -> None:
        if item.get("megujul"):
            item["nap"] = int(item["megujul"][8:])

    def remove(self, key: str, today: date) -> bool:
        if self.items.pop(key, None) is None:
            return False
        self.removed[key] = today.isoformat()
        return True

    def roll(self, today: date) -> None:
        """Move the past renewals on, bring in the announced prices, forget what has ended."""
        now = today.isoformat()
        for key, item in list(self.items.items()):
            if item.get("uj_ettol") and item["uj_ettol"] <= now and item.get("uj_osszeg"):
                item |= {"regi_osszeg": item["osszeg"], "osszeg": item.pop("uj_osszeg"), "dragult": item.pop("uj_ettol")}
            ends = item.get("megujul") or item["utolso_level"]
            if item["allapot"] == LEMONDVA and item["utolso_level"] < (today - timedelta(days=3)).isoformat():
                del self.items[key]
            elif item["allapot"] == LEJAR and ends < now and item["utolso_level"] < (today - timedelta(days=3)).isoformat():
                del self.items[key]
            elif item["allapot"] in (AKTIV, UNSURE):
                self._roll_one(item, today)
        for key, day in list(self.removed.items()):
            if day < (today - timedelta(days=800)).isoformat():
                del self.removed[key]

    @staticmethod
    def _roll_one(item: dict[str, Any], today: date) -> None:
        if not item.get("megujul"):
            return
        months, renews = CYCLES[item["ciklus"]], date.fromisoformat(item["megujul"])
        while renews < today:
            renews = add_months(renews, months, item.get("nap"))
        item["megujul"] = renews.isoformat()
        if item.get("rendszeres"):
            # a receipt comes in every period: if it does not, it is probably over
            due = add_months(date.fromisoformat(item["utolso_level"]), months) + timedelta(days=12)
            item["allapot"] = UNSURE if due < today else AKTIV


def manual_item(key: str, data: dict[str, Any], today: date) -> dict[str, Any]:
    """A subscription entered by hand, in the form of the others."""
    item = {
        "id": key, "kezi": True, "nev": data["nev"], "osszeg": float(data["osszeg"]), "penznem": data["penznem"], "ciklus": data["ciklus"],
        "megujul": data["megujul"], "nap": int(data["megujul"][8:]), "allapot": AKTIV,
    }
    SubscriptionBook._roll_one(item, today)
    return item


def listing(items: list[dict[str, Any]], rates: dict[str, float], currency: str, today: date) -> list[dict[str, Any]]:
    """What to show, the next renewal first, with the monthly price in the home currency."""
    out = []
    for item in items:
        monthly = None
        if item.get("osszeg") is not None and item.get("ciklus"):
            rate = convert(1, item["penznem"], currency, rates)
            monthly = round(item["osszeg"] * rate / CYCLES[item["ciklus"]], 2) if rate else None
        shown = {k: item[k] for k in ("id", "nev", "szolgaltato", "osszeg", "penznem", "ciklus", "megujul", "allapot", "uj_osszeg", "uj_ettol", "kezi") if item.get(k)}
        if item.get("dragult") and item["dragult"] >= (today - SHOW_RAISE).isoformat():
            shown |= {"regi_osszeg": item["regi_osszeg"], "dragult": item["dragult"]}
        shown |= {
            "allapot_szoveg": STATUS_TEXT[item["allapot"]], "ciklus_szoveg": CYCLE_TEXT.get(item.get("ciklus", ""), ""),
            "havonta": monthly, "szamit": item["allapot"] == AKTIV and monthly is not None,
        }
        out.append(shown)
    out.sort(key=lambda i: (i["allapot"] in (UNSURE, LEMONDVA), i.get("megujul") or "9", i["nev"]))
    return out


def merge(manual: list[dict[str, Any]], mailed: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """What was entered by hand wins, but the news from the mails is kept."""
    out = []
    left = list(mailed)
    for item in manual:
        named = {"id": slug(item["nev"])}
        if twin := next((m for m in left if _same(named, m)), None):
            left.remove(twin)
            if twin["allapot"] in (LEJAR, LEMONDVA):
                item = item | {"allapot": twin["allapot"]}
            if twin.get("uj_osszeg") and twin.get("penznem") == item["penznem"]:
                item = item | {"uj_osszeg": twin["uj_osszeg"], "uj_ettol": twin.get("uj_ettol")}
        out.append(item)
    return out + left


def convert(amount: float, source: str, target: str, rates: dict[str, float]) -> float | None:
    """Through the euro; None if a rate is not known."""
    if source == target:
        return amount
    known = {"EUR": 1.0, **rates}
    return amount / known[source] * known[target] if source in known and target in known else None


def total(items: list[dict[str, Any]]) -> float:
    return round(sum(i["havonta"] for i in items if i["szamit"]), 2)
