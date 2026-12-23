"""Config flow: the mailboxes, and the subscriptions entered by hand."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry, ConfigFlow, ConfigFlowResult, ConfigSubentryFlow, OptionsFlow, SubentryFlowResult,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector
from homeassistant.util import dt as dt_util

from . import MONEY
from .const import CONF_DAYS, CONF_IMAP_ENTRIES, CONF_RATES, CONF_SETUP_IMAP, DOMAIN, IMAP_TEMPLATE, SUBENTRY
from .parser import CYCLES

IMAP_TEMPLATE_KEY = "custom_event_data_template"


def _schema(hass: HomeAssistant, d: dict[str, Any]) -> vol.Schema:
    accounts = hass.config_entries.async_entries("imap")
    return vol.Schema(
        {
            vol.Optional(
                CONF_IMAP_ENTRIES, default=d.get(CONF_IMAP_ENTRIES, [a.entry_id for a in accounts])
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[selector.SelectOptionDict(value=a.entry_id, label=a.title) for a in accounts],
                    multiple=True,
                    mode=selector.SelectSelectorMode.LIST,
                )
            ),
            vol.Required(CONF_SETUP_IMAP, default=d.get(CONF_SETUP_IMAP, True)): selector.BooleanSelector(),
            vol.Required(CONF_RATES, default=d.get(CONF_RATES, True)): selector.BooleanSelector(),
            vol.Required(CONF_DAYS, default=d.get(CONF_DAYS, 3)): selector.NumberSelector(
                selector.NumberSelectorConfig(min=0, max=30, mode=selector.NumberSelectorMode.BOX)
            ),
        }
    )


@callback
def _finish(hass: HomeAssistant, user_input: dict[str, Any]) -> dict[str, Any]:
    """Give the mailboxes the template that passes on the whole mail (an existing template is left alone)."""
    accounts = user_input.setdefault(CONF_IMAP_ENTRIES, [])
    user_input[CONF_DAYS] = int(user_input[CONF_DAYS])
    if user_input[CONF_SETUP_IMAP]:
        for entry_id in accounts:
            entry = hass.config_entries.async_get_entry(entry_id)
            if entry and entry.domain == "imap" and not entry.data.get(IMAP_TEMPLATE_KEY):
                hass.config_entries.async_update_entry(entry, data={**entry.data, IMAP_TEMPLATE_KEY: IMAP_TEMPLATE})
                hass.config_entries.async_schedule_reload(entry_id)
    return user_input


class SubscriptionConfigFlow(ConfigFlow, domain=DOMAIN):
    """Works without a mailbox too: then the subscriptions are added by hand."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title="Előfizetések", data={}, options=_finish(self.hass, user_input))
        return self.async_show_form(step_id="user", data_schema=_schema(self.hass, {}))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return SubscriptionOptionsFlow()

    @classmethod
    @callback
    def async_get_supported_subentry_types(cls, config_entry: ConfigEntry) -> dict[str, type[ConfigSubentryFlow]]:
        return {SUBENTRY: ManualSubscriptionFlow}


class SubscriptionOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=_finish(self.hass, user_input))
        return self.async_show_form(step_id="init", data_schema=_schema(self.hass, dict(self.config_entry.options)))


def _manual_schema(d: dict[str, Any], currency: str) -> vol.Schema:
    choice = lambda options, key: selector.SelectSelector(  # noqa: E731
        selector.SelectSelectorConfig(options=options, translation_key=key, mode=selector.SelectSelectorMode.DROPDOWN)
    )
    amount = {"default": d["osszeg"]} if "osszeg" in d else {}
    name = {"default": d["nev"]} if "nev" in d else {}
    return vol.Schema(
        {
            vol.Required("nev", **name): selector.TextSelector(),
            vol.Required("osszeg", **amount): selector.NumberSelector(
                selector.NumberSelectorConfig(min=0, step="any", mode=selector.NumberSelectorMode.BOX)
            ),
            vol.Required("penznem", default=d.get("penznem", currency if currency in MONEY else "EUR")): choice(MONEY, "penznem"),
            vol.Required("ciklus", default=d.get("ciklus", "ho")): choice(list(CYCLES), "ciklus"),
            vol.Required("megujul", default=d.get("megujul", dt_util.now().date().isoformat())): selector.DateSelector(),
        }
    )


class ManualSubscriptionFlow(ConfigSubentryFlow):
    """Add or change one subscription."""

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        if user_input is not None:
            return self.async_create_entry(title=user_input["nev"], data=user_input)
        return self.async_show_form(step_id="user", data_schema=_manual_schema({}, self.hass.config.currency))

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        subentry = self._get_reconfigure_subentry()
        if user_input is not None:
            return self.async_update_and_abort(self._get_entry(), subentry, title=user_input["nev"], data=user_input)
        return self.async_show_form(step_id="reconfigure", data_schema=_manual_schema(dict(subentry.data), self.hass.config.currency))
