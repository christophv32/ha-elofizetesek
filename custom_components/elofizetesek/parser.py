"""Recognise mails about subscriptions (no Home Assistant imports, so it is easy to test).

``parse_mail`` returns updates: which subscription, how much it is, and when it renews.
"""
from __future__ import annotations

import calendar
from datetime import date, datetime, timedelta
import html
import re
from typing import Any
import unicodedata

AKTIV, LEJAR, LEMONDVA = "aktiv", "lejar", "lemondva"
CYCLES: dict[str, int] = {"ho": 1, "negyedev": 3, "felev": 6, "ev": 12, "ketev": 24}  # months

_ADDRESS = r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"
_FORWARDED = re.compile(r"^\s*(?:(?:fwd?|fw|továbbítva|továbbítás|továbbítom|tov|vs|tr|wg)\s*:\s*)+", re.I)
_ORIGINAL_SENDER = re.compile(r"\b(?:feladó|from|küldő|von)\s*:[^@]{0,120}?(" + _ADDRESS + ")", re.I)

# names for the senders whose mails do not say it well
NAMES = {
    "netflix.com": "Netflix", "spotify.com": "Spotify", "youtube.com": "YouTube Premium", "disneyplus.com": "Disney+", "hbomax.com": "HBO Max", "max.com": "Max",
    "skyshowtime.com": "SkyShowtime", "primevideo.com": "Prime Video", "microsoft.com": "Microsoft 365", "adobe.com": "Adobe", "dropbox.com": "Dropbox",
    "openai.com": "ChatGPT", "patreon.com": "Patreon", "strava.com": "Strava", "duolingo.com": "Duolingo", "nordvpn.com": "NordVPN", "nordaccount.com": "NordVPN",
    "canva.com": "Canva", "github.com": "GitHub", "playstation.com": "PlayStation Plus", "xbox.com": "Xbox Game Pass", "nintendo.com": "Nintendo Switch Online",
    "tidal.com": "Tidal", "deezer.com": "Deezer", "audible.com": "Audible", "storytel.com": "Storytel", "nabucasa.com": "Home Assistant Cloud", "zwift.com": "Zwift",
    "tractive.com": "Tractive", "notion.so": "Notion", "evernote.com": "Evernote", "1password.com": "1Password", "bitwarden.com": "Bitwarden", "tinder.com": "Tinder",
}
CURRENCIES = {"ft": "HUF", "huf": "HUF", "€": "EUR", "eur": "EUR", "$": "USD", "usd": "USD", "us$": "USD", "£": "GBP", "gbp": "GBP", "czk": "CZK", "kč": "CZK",
              "pln": "PLN", "zł": "PLN", "ron": "RON", "lei": "RON", "chf": "CHF"}
_CUR = r"US\$|HUF|EUR|USD|GBP|CZK|PLN|RON|CHF|Kč|zł|lei|Ft|€|\$|£"
_NUM = r"\d{1,3}(?:[ .,\u00a0]\d{3})+(?:[.,]\d{1,2})?|\d+(?:[.,]\d{1,2})?"
AMOUNT = re.compile(rf"(?:(?<![A-Za-z])(?P<c1>{_CUR})\s?(?P<n1>{_NUM})(?!\d)|(?<![\d.,])(?P<n2>{_NUM})\s?(?P<c2>{_CUR})(?![a-z]))", re.I)

_MONTHS = {
    **dict(zip("január február március április május június július augusztus szeptember október november december".split(), range(1, 13))),
    **dict(zip("jan feb mar apr may jun jul aug sep oct nov dec".split(), range(1, 13))),
    **dict(zip("january february march april may june july august september october november december".split(), range(1, 13))),
    "febr": 2, "márc": 3, "ápr": 4, "máj": 5, "jún": 6, "júl": 7, "szept": 9, "okt": 10, "sept": 9,
}
_M = "|".join(sorted(_MONTHS, key=len, reverse=True))
_DATES = tuple(
    re.compile(p, re.I)
    for p in (
        r"(?P<y>20\d\d)[.\-/]\s?(?P<m>\d{1,2})[.\-/]\s?(?P<d>\d{1,2})\b",
        rf"(?P<y>20\d\d)\.?\s(?P<mn>{_M})\.?\s(?P<d>\d{{1,2}})\b",
        rf"\b(?P<mn>{_M})\.?\s(?P<d>\d{{1,2}})(?:st|nd|rd|th)?(?:,?\s(?P<y>20\d\d))?\b",
        rf"\b(?P<d>\d{{1,2}})(?:st|nd|rd|th)?\.?\s(?P<mn>{_M})\b\.?(?:,?\s(?P<y>20\d\d))?",
        r"\b(?P<d>\d{1,2})[./](?P<m>\d{1,2})[./](?P<y>20\d\d)\b",
    )
)


def unwrap(sender: str, subject: str, text: str) -> tuple[str, str, str]:
    """Original sender, subject and text of a mail that the user forwarded from another mailbox."""
    if not (prefix := _FORWARDED.match(subject or "")):
        return sender, subject, text
    plain = html.unescape(text or "")
    subject = subject[prefix.end():]
    if not (match := _ORIGINAL_SENDER.search(plain[:4000])):
        return sender, subject, text
    rest = plain[match.end():]
    at = rest[:600].find(subject.strip()) if subject.strip() else -1
    return match[1], subject, rest[at + len(subject.strip()):] if at >= 0 else rest


def clean_text(text: str) -> str:
    """Plain text on one line, from plain text, HTML or Markdown-like mail bodies."""
    text = re.sub(r"(?is)<(style|script|head)\b.*?</\1>", " ", text or "")
    text = html.unescape(re.sub(rf"(?s)<(?!{_ADDRESS}>)[^>]+>", " ", text))
    text = re.sub(r"\]\(\S*?\)", " ", text)
    text = re.sub(r"[\u200b-\u200f\u034f\u00ad\ufeff]", "", text)
    return re.sub(r"[\s|*#\[\]]+", " ", text).strip()


def slug(text: str) -> str:
    plain = unicodedata.normalize("NFKD", text.replace("+", " plus")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", plain).strip("-")[:60]


def _number(text: str) -> float:
    text = re.sub(r"[ \u00a0]", "", text)
    if match := re.search(r"[.,](\d{1,2})$", text):
        return float(re.sub(r"[.,]", "", text[: match.start()]) + "." + match[1])
    return float(re.sub(r"[.,]", "", text))


def amounts(text: str) -> list[tuple[float, str, int]]:
    """(amount, currency, position) of the prices in the text."""
    return [
        (_number(m["n1"] or m["n2"]), CURRENCIES[(m["c1"] or m["c2"]).lower()], m.start()) for m in AMOUNT.finditer(text)
    ]


def find_date(text: str, when: date) -> date | None:
    """The first date in the text. Without a year it is the next such day."""
    found = []
    for pattern in _DATES:
        for m in pattern.finditer(text):
            g = m.groupdict()
            month = int(g["m"]) if g.get("m") else _MONTHS[g["mn"].lower()]
            try:
                day = date(int(g.get("y") or when.year), month, int(g["d"]))
                if not g.get("y") and day < when - timedelta(days=7):
                    day = day.replace(year=when.year + 1)
            except ValueError:
                continue
            found.append((m.start(), day))
            break
    return min(found)[1] if found else None


def add_months(day: date, months: int, anchor: int | None = None) -> date:
    """Same day some months later; ``anchor`` is the original day (the 31st stays the 31st)."""
    index = day.year * 12 + day.month - 1 + months
    year, month = divmod(index, 12)
    return date(year, month + 1, min(anchor or day.day, calendar.monthrange(year, month + 1)[1]))


def cycle_of(text: str) -> str:
    """Length of the period from words."""
    for cycle, pattern in (
        ("ketev", r"\b2[- ]years?\b|2 év|kétéves"),
        ("negyedev", r"quarter|3 months?|negyedév|3 hónap"),
        ("felev", r"6 months?|half.year|félév|6 hónap"),
        ("ev", r"year|annual|/ ?yr|\bév|évente|évvel|/év|éves|12 months"),
        ("ho", r"month|/ ?mo\b|\bhó|hónap|/hó|havi|havonta"),
    ):
        if re.search(pattern, text, re.I):
            return cycle
    return ""


def _cycle_of_days(days: int) -> str:
    return min(CYCLES, key=lambda c: abs(CYCLES[c] * 30.44 - days))


def _tidy(name: str) -> str:
    """Drop the repeated words of ``App App+ App Premium``."""
    seen: set[str] = set()
    out = []
    for word in re.sub(r"\b(?:iPhone|iPad|In-App) Subscriptions?\b|\bAuto-?renew\w*\b", " ", name).split():
        key = word.lower().rstrip("+")
        if len(key) > 3 and key in seen:
            continue
        seen.add(key)
        out.append(word)
    return " ".join(out).strip(" -–:,.")[:80]


# --- senders with a rule of their own -------------------------------------------------


def _apple(subject: str, text: str, when: date) -> list[dict[str, Any]]:
    period = r"\((?P<c>[^()]{3,20})\)"
    if re.search(r"price increase|áremelés", subject, re.I):
        match = re.search(rf"Price Increase (?P<n>.{{3,120}}?) {period} New (?P<new>.{{3,20}}?) [—–-] Old (?P<old>.{{3,20}}?) Starting (?P<d>.{{6,24}}?) Dear", text)
        if not match or not (new := amounts(match["new"])) or not (old := amounts(match["old"])):
            return []
        start = find_date(match["d"], when)
        return [{"nev": _tidy(match["n"]), "osszeg": old[0][0], "penznem": old[0][1], "ciklus": cycle_of(match["c"]) or "ho", "megujul": start,
                 "uj_osszeg": new[0][0], "uj_ettol": start}]
    if re.search(r"expiring|expired", subject, re.I):
        match = re.search(rf"Expir\w+ (?P<n>.{{3,160}}?) {period} (?P<p>.{{3,20}}?)/", text)
        until = re.search(r"expires? on (.{4,24}?)[.\s]*(?:To renew|$)", text)
        if not match or not (price := amounts(match["p"])):
            return []
        return [{"nev": _tidy(match["n"]), "osszeg": price[0][0], "penznem": price[0][1], "ciklus": cycle_of(match["c"]) or "ho",
                 "allapot": LEJAR, "megujul": find_date(until[1], when) if until else None}]
    out = []
    for match in re.finditer(rf"(?P<n>[^@]{{3,120}}?) {period} Renews (?P<rest>.{{10,120}})", text):
        name = re.sub(r"^\S*\.\w{2,6} ", "", match["n"])  # the end of the account's address
        price = amounts(match["rest"])
        if price:
            out.append({"nev": _tidy(name), "osszeg": price[0][0], "penznem": price[0][1], "ciklus": cycle_of(match["c"]) or "ho",
                        "megujul": find_date(match["rest"], when)})
    return out


def _google_play(subject: str, text: str, when: date) -> list[dict[str, Any]]:
    name = re.search(r"A\(z\) (.{2,80}?)(?: szolgáltatáshoz tartozó előfizetésed|-előfizetésed)", text) or re.search(r"(?:your|a\(z\)) (.{2,80}?)[- ](?:subscription|előfizetés)", subject, re.I)
    price = re.search(r"(?:Következő kifizetés|Next payment|Fizetendő)\s*:?\s*(.{3,30}?/ ?\w+)", text)
    if not name or not price or not (value := amounts(price[1])):
        return []
    day = re.search(r"(?:Fizetés dátuma|következő napon:|Payment date|renew\w* on)\s*:?\s*(.{6,24})", text)
    return [{"nev": _tidy(name[1]), "osszeg": value[0][0], "penznem": value[0][1], "ciklus": cycle_of(price[1]) or "ho",
             "megujul": find_date(day[1], when) if day else None}]


_COMPANY = re.compile(r",? (?:Inc|Ltd|Limited|LLC|GmbH|Kft|Zrt|S\.?A|B\.?V|PBC|Ireland|International)\b\.?,?", re.I)


def _stripe(subject: str, text: str, when: date) -> list[dict[str, Any]]:
    """Receipts: only those with a period belong to a subscription."""
    provider = re.search(r"Receipt from (.{2,60}?) (?=" + AMOUNT.pattern.replace("?P<c1>", "?:").replace("?P<n1>", "?:").replace("?P<n2>", "?:").replace("?P<c2>", "?:") + ")", text, re.I)
    company = provider[1] if provider else re.sub(r"^.*?from (.*?)(?: #.*)?$", r"\1", subject)
    company = _COMPANY.sub("", company).strip(" ,.")
    lines = [
        m for m in re.finditer(
            rf"(?P<a>(?:{_M}) \d{{1,2}}(?:, \d{{4}})?)\s?[–-]\s?(?P<b>(?:{_M}) \d{{1,2}}, \d{{4}}) (?P<n>.{{2,80}}?) Qty \d+ (?P<p>.{{2,14}}?)(?= [A-Z]|$)", text, re.I)
        if not re.match(r"Remaining|Unused", m["n"], re.I)
    ]
    if not lines:
        return []
    line = lines[-1]
    price, end = amounts(line["p"]), find_date(line["b"], when)
    if not price or not end:
        return []
    value, currency, _ = price[0]
    start = find_date(line["a"] if re.search(r"\d{4}", line["a"]) else f"{line['a']}, {end.year}", when)
    # the line is without tax if the tax is added at the end
    tax, subtotal, net = (re.search(p, text) for p in (r"\((\d{1,2}(?:\.\d+)?)%\)", r"Subtotal (\S+)", r"Total excluding tax (\S+)"))
    discounted = " off)" in text
    if tax and (discounted or (subtotal and net and subtotal[1] == net[1])):
        value = round(value * (1 + float(tax[1]) / 100), 2)
    name = re.sub(r"\s*\(per .*?\)|\s*\(at .*?\)", "", line["n"]).strip()
    if len(name.split()) < 2:
        name = f"{company} {name}"
    return [{"nev": name, "szolgaltato": company, "osszeg": value, "penznem": currency, "ciklus": _cycle_of_days((end - start).days) if start else "ho",
             "megujul": end, "rendszeres": True}]


def _openai(subject: str, text: str, when: date) -> list[dict[str, Any]]:
    name = re.search(r"\b(ChatGPT \w+) Subscription", text)
    total = re.search(r"(?:Összes|Total)\s*:?\s*(\S+)", text)
    if not name or not total or not (value := amounts(total[1])):
        return []
    cycle = "ev" if re.search(r"yearly|annual", text, re.I) else "ho"
    return [{"nev": name[1], "osszeg": value[0][0], "penznem": value[0][1], "ciklus": cycle, "megujul": add_months(when, CYCLES[cycle])}]


def _telekom(subject: str, text: str, when: date) -> list[dict[str, Any]]:
    total = re.search(r"Számlázott összeg[ -]*(.{1,14}?Ft)", text)
    due = re.search(r"(?:Beérkezési|Fizetési) határidő[ -]*(\d{4}\.\d{2}\.\d{2})", text)
    if not total or not due or not (value := amounts(total[1])):
        return []
    kind = re.search(r"\b(Otthoni|Mobil\w*|Üzleti)\b[ \w]{0,12} számla\b|\b(Otthoni|Mobil\w*) számla", text)
    return [{"nev": f"Telekom {(kind[1] or kind[2]).lower()}" if kind else "Telekom", "osszeg": value[0][0], "penznem": "HUF", "ciklus": "ho",
             "megujul": find_date(due[1], when), "rendszeres": True, "valtozo": True}]


def _alza(subject: str, text: str, when: date) -> list[dict[str, Any]]:
    match = re.search(r"(20\d\d\.\d\d\.\d\d)\.? dátummal .{0,20}tagságod automatikusan megújul (.{3,12}?) (\d[\d ]*) ?Ft", text)
    if not match:
        return []
    return [{"nev": "AlzaPlus+", "osszeg": _number(match[3]), "penznem": "HUF", "ciklus": cycle_of(match[2]) or "ev", "megujul": find_date(match[1], when)}]


def _amazon(subject: str, text: str, when: date) -> list[dict[str, Any]]:
    until = re.search(r"(?:benefits will end on|membership period ends on) (.{6,24})", text)
    if "prime" in subject.lower() and until:
        return [{"nev": "Amazon Prime", "allapot": LEJAR, "megujul": find_date(until[1], when)}]
    return []


_RULES = (
    (("email.apple.com",), _apple),
    (("google.com",), _google_play),
    (("stripe.com",), _stripe),
    (("openai.com",), _openai),
    (("telekom.hu",), _telekom),
    (("alza.hu",), _alza),
    (("amazon.de", "amazon.com", "amazon.co.uk"), _amazon),
)
# senders that only pass on the mails of many services
_AGENTS = ("stripe.com", "paddle.com", "apple.com", "google.com", "paypal.com", "paypal.hu", "gmail.com", "fastspring.com")

_ABOUT = r"(?:subscription|membership|előfizetés\w*|tagság\w*)"
_ENDED = re.compile(rf"{_ABOUT}.{{0,60}}\b(?:cancel\w*|ended|expired|lemond\w*|megszűnt|megszüntet\w*|töröl\w*)|(?:cancel\w*|lemond\w*).{{0,30}}{_ABOUT}", re.I)
_RENEWS = re.compile(
    r"(?:automatically|auto)[- ]?renew\w*|will renew|renews on|next (?:billing|payment|charge)|automatikusan megújul|megújul\w* (?:ekkor|a következő)"
    r"|következő (?:számlázás|fizetés|terhelés)\w*|membership .{0,30}is confirmed|subscription .{0,30}(?:is confirmed|is (?:now )?active)",
    re.I,
)


def _domain(sender: str) -> str:
    return (sender or "").rsplit("@", 1)[-1].strip(" >").lower()


def _service(sender: str) -> str:
    domain = _domain(sender)
    for known, name in NAMES.items():
        if domain == known or domain.endswith("." + known):
            return name
    if any(domain == a or domain.endswith("." + a) for a in _AGENTS):
        return ""
    parts = domain.split(".")
    main = parts[-3] if len(parts) > 2 and parts[-2] in ("co", "com") else parts[-2] if len(parts) > 1 else domain
    return main.capitalize()


def _generic(sender: str, subject: str, text: str, when: date) -> list[dict[str, Any]]:
    """Renewals and cancellations of any service, in Hungarian or English."""
    if re.search(r"newsletter|hírlevél|confirm your|couldn't process|failed|sikertelen", subject, re.I):
        return []
    name = _service(sender)
    named = re.search(r"(?:subscription (?:for|to)|membership (?:for|to)) (.{2,60}?) (?:has|is|was|will)\b", subject, re.I)
    if _ENDED.search(subject):
        name = named[1] if named else name
        return [{"nev": name, "allapot": LEMONDVA}] if name else []
    if change := re.search(r"(?:from|jelenlegi|eddigi)\s+(.{2,24}?)\s+(?:to|helyett|új)\s+(.{2,24}?)(?=[\s.,]|$)", text[:3000], re.I):
        old, new = amounts(change[1] + " "), amounts(change[2] + " " + text[change.end():change.end() + 6])
        if name and old and new and new[0][0] > old[0][0] and re.search(r"price|ár(?:a|unk|emel|vált)|díj", f"{subject} {text[:600]}", re.I):
            start = find_date(text[change.end():change.end() + 200], when)
            return [{"nev": name, "osszeg": old[0][0], "penznem": old[0][1], "ciklus": cycle_of(text[change.start():change.end() + 60]) or "ho",
                     "uj_osszeg": new[0][0], "uj_ettol": start, "megujul": start}]
    if not (renews := _RENEWS.search(text[:5000]) or _RENEWS.search(subject)):
        return []
    at = max(0, renews.start() - 150)
    near = text[at:renews.end() + 600]
    prices = [p for p in amounts(near) if p[0] > 0]
    cycle = cycle_of(near)
    if not name or not prices or not cycle:
        return []
    day = find_date(text[renews.start():renews.end() + 120], when)
    total = re.search(r"\b(?:Total|Összes(?:en)?)\s*:?\s*(.{2,20})", near)
    value = (amounts(total[1]) if total else []) or prices
    return [{"nev": name, "osszeg": value[0][0], "penznem": value[0][1], "ciklus": cycle, "megujul": day if day and day > when else add_months(when, CYCLES[cycle])}]


INTERESTING = re.compile(
    r"előfizet|tagság|megújul|számlaértesítő|csomagod|subscri|member|renew|receipt|invoice|billing|payment|price|plan|fizetés|díj|áremel|prime|számla", re.I
)


def parse_mail(sender: str, subject: str, text: str, when: date) -> list[dict[str, Any]]:
    """Updates from one mail. ``when`` is the day of the mail."""
    sender, subject, text = unwrap(sender, subject, text)
    subject, text = clean_text(subject), clean_text(text)
    domain = _domain(sender)
    if not INTERESTING.search(subject):
        return []
    rule = next((r for domains, r in _RULES if any(domain == d or domain.endswith("." + d) for d in domains)), None)
    updates = (rule(subject, text, when) if rule else []) or _generic(sender, subject, text, when)
    out = []
    for update in updates:
        if not update.get("nev"):
            continue
        update.setdefault("allapot", AKTIV)
        update["id"] = slug(update["nev"])
        out.append({k: v for k, v in update.items() if v not in ("", None, False)})
    return out
