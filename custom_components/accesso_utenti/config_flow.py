"""Scelta degli utenti da gestire."""
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
)

from .const import CONF_USERS, DOMAIN


class AccessoUtentiConfigFlow(ConfigFlow, domain=DOMAIN):
    """Config flow."""

    VERSION = 1

    async def _schema(self, default: list[str]) -> vol.Schema | None:
        # Proprietario e amministratori esclusi: non ci si può chiudere fuori.
        users = [
            u
            for u in await self.hass.auth.async_get_users()
            if not (u.system_generated or u.is_owner)
            and not any(g.id == "system-admin" for g in u.groups)
        ]
        if not users:
            return None
        ids = {u.id for u in users}
        options = [SelectOptionDict(value=u.id, label=u.name or u.id) for u in users]
        return vol.Schema(
            {
                vol.Required(
                    CONF_USERS, default=[i for i in default if i in ids]
                ): SelectSelector(SelectSelectorConfig(options=options, multiple=True))
            }
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title="Accesso Utenti", data=user_input)
        if (schema := await self._schema([])) is None:
            return self.async_abort(reason="no_users")
        return self.async_show_form(step_id="user", data_schema=schema)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            return self.async_update_reload_and_abort(entry, data=user_input)
        if (schema := await self._schema(entry.data[CONF_USERS])) is None:
            return self.async_abort(reason="no_users")
        return self.async_show_form(step_id="reconfigure", data_schema=schema)
