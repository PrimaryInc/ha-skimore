"""Config and options flow: pick the destinations."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult, OptionsFlow
import homeassistant.helpers.config_validation as cv
import voluptuous as vol

from .const import CONF_DESTINATIONS, DESTINATIONS, DOMAIN


def _schema(default: list[str]) -> vol.Schema:
    return vol.Schema({vol.Required(CONF_DESTINATIONS, default=default): cv.multi_select(DESTINATIONS)})


class SkimoreConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            if user_input[CONF_DESTINATIONS]:
                return self.async_create_entry(title="Skimore (DEV)", data=user_input)
            errors["base"] = "none_selected"
        return self.async_show_form(step_id="user", data_schema=_schema(list(DESTINATIONS)), errors=errors)

    @staticmethod
    def async_get_options_flow(config_entry) -> OptionsFlow:
        return SkimoreOptionsFlow()


class SkimoreOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            if user_input[CONF_DESTINATIONS]:
                return self.async_create_entry(data=user_input)
            errors["base"] = "none_selected"
        current = self.config_entry.options.get(CONF_DESTINATIONS) or self.config_entry.data[CONF_DESTINATIONS]
        return self.async_show_form(step_id="init", data_schema=_schema(current), errors=errors)
