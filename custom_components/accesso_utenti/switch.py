"""Interruttore Attivo/Bloccato per ogni utente scelto."""
import logging
from typing import Any

from homeassistant.auth import EVENT_USER_REMOVED, EVENT_USER_UPDATED
from homeassistant.auth.models import User
from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry, ConfigEntryDisabler
from homeassistant.core import Event, HomeAssistant
from homeassistant.exceptions import HomeAssistantError, Unauthorized
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_USERS

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    entities = []
    for user_id in entry.data[CONF_USERS]:
        if (user := await hass.auth.async_get_user(user_id)) is None:
            _LOGGER.warning("Utente %s non trovato", user_id)
            continue
        entities.append(UserAccessSwitch(user))
    async_add_entities(entities)


class UserAccessSwitch(SwitchEntity):
    """Acceso = può entrare in Home Assistant, spento = bloccato."""

    _attr_should_poll = False

    def __init__(self, user: User) -> None:
        self._user_id = user.id
        self._attr_unique_id = user.id
        self._attr_name = f"Accesso {user.name}"
        self._attr_is_on = user.is_active

    @property
    def icon(self) -> str:
        return "mdi:account-check" if self.is_on else "mdi:account-cancel"

    async def async_added_to_hass(self) -> None:
        for event in (EVENT_USER_UPDATED, EVENT_USER_REMOVED):
            self.async_on_remove(self.hass.bus.async_listen(event, self._changed))

    async def _changed(self, event: Event) -> None:
        """Segue anche le modifiche fatte a mano da Impostazioni > Persone."""
        if event.data["user_id"] != self._user_id:
            return
        user = await self.hass.auth.async_get_user(self._user_id)
        self._attr_available = user is not None
        if user is not None:
            self._attr_is_on = user.is_active
        self.async_write_ha_state()

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._set_active(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._set_active(False)

    async def _set_active(self, active: bool) -> None:
        auth = self.hass.auth
        # Le automazioni non hanno utente; una persona deve essere amministratore.
        if self._context and self._context.user_id:
            caller = await auth.async_get_user(self._context.user_id)
            if caller is None or not caller.is_admin:
                raise Unauthorized(context=self._context)

        user = await auth.async_get_user(self._user_id)
        if user is None:
            raise HomeAssistantError("Utente non trovato")
        if not active and (user.is_owner or user.is_admin):
            raise HomeAssistantError("Non si può bloccare un amministratore")

        # La disattivazione revoca i token e chiude le sessioni aperte.
        if user.is_active != active:
            await auth.async_update_user(user, is_active=active)
        await self._set_phones(active)
        self._attr_is_on = active
        self.async_write_ha_state()

    async def _set_phones(self, active: bool) -> None:
        """L'app usa anche un webhook che non controlla se l'utente è attivo."""
        entries = self.hass.config_entries
        for entry in entries.async_entries("mobile_app"):
            if entry.data.get("user_id") != self._user_id:
                continue
            if active and entry.disabled_by is ConfigEntryDisabler.USER:
                await entries.async_set_disabled_by(entry.entry_id, None)
            elif not active and entry.disabled_by is None:
                await entries.async_set_disabled_by(
                    entry.entry_id, ConfigEntryDisabler.USER
                )
