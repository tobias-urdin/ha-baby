"""Config flow for the HA Baby integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_NAME
from homeassistant.helpers.selector import TextSelector

from .const import DOMAIN


class BabyConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a baby."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the baby's name."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if name := user_input[CONF_NAME].strip():
                self._async_abort_entries_match({CONF_NAME: name})
                return self.async_create_entry(title=name, data={CONF_NAME: name})
            errors[CONF_NAME] = "name_required"

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {vol.Required(CONF_NAME, default="Baby"): TextSelector()}
            ),
            errors=errors,
        )
