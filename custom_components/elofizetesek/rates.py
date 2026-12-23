"""Daily exchange rates of the European Central Bank."""
from __future__ import annotations

import logging
import re

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import RATES_URL

_LOGGER = logging.getLogger(__name__)


def parse_rates(text: str) -> dict[str, float]:
    """Currency: units for one euro."""
    return {c: float(r) for c, r in re.findall(r"currency=['\"]([A-Z]{3})['\"]\s+rate=['\"]([\d.]+)['\"]", text) if float(r) > 0}


async def async_fetch_rates(hass: HomeAssistant) -> dict[str, float]:
    """Empty if the bank cannot be reached: the last known rates stay in use."""
    try:
        async with async_get_clientsession(hass).get(RATES_URL, timeout=aiohttp.ClientTimeout(total=20)) as response:
            response.raise_for_status()
            return parse_rates(await response.text())
    except (aiohttp.ClientError, TimeoutError, ValueError) as err:
        _LOGGER.debug("Exchange rates are not available: %s", err)
        return {}
