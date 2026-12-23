"""Constants for the Előfizetés-figyelő integration."""
from __future__ import annotations

DOMAIN = "elofizetesek"
VERSION = "0.1.1"

CONF_IMAP_ENTRIES = "imap_entries"
CONF_SETUP_IMAP = "setup_imap"
CONF_RATES = "rates"
CONF_DAYS = "days"
SUBENTRY = "elofizetes"

EVENT_IMAP = "imap_content"
EVENT_SUBSCRIPTION = f"{DOMAIN}_esemeny"
CARD_URL = f"/{DOMAIN}/elofizetesek-card.js"
SERVICE_ADD = "hozzaadas"
SERVICE_REMOVE = "torles"

# Daily euro reference rates of the European Central Bank. Nothing is sent, only this file is read.
RATES_URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"

# The IMAP integration passes on only the first 2048 characters of a mail. This template
# (evaluated on the full text) cuts out the markup, so the useful part fits. It is the same
# as the one of ha-csomagfigyelo: the two can share a mailbox.
IMAP_TEMPLATE = (
    r"{{ ((text | regex_findall('(?:parcel_id=\\d+|shippingRole=\\w+)') | join(' ')) ~ ' ' ~ "
    r"(text | regex_replace('(?is)<(style|script|head)\\b.*?</\\1>', ' ') "
    r"| regex_replace('(?s)<(?![\\w.+-]+@[\\w.-]+>)[^>]+>', ' ') | regex_replace('\\s+', ' ')))[:8000] }}"
)
