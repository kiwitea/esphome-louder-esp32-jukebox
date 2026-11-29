"""Button platform for Jukebox Tags."""
import logging

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the button platform from a config entry."""
    jukebox = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([MapTagButton(jukebox)])


class MapTagButton(ButtonEntity):
    """Representation of a Button entity for mapping tags."""

    def __init__(self, jukebox):
        """Initialize the button entity."""
        self._jukebox = jukebox
        self._attr_name = "Map Scanned Tag to Media"
        self._attr_unique_id = f"{DOMAIN}_map_tag_button"
        self._attr_translation_key = "map_tag_button"
        self._attr_icon = "mdi:tag-plus"

    async def async_press(self) -> None:
        """Handle the button press."""
        _LOGGER.debug("Map tag button pressed")

        media_type = (
            self._jukebox.media_type_entity.current_option
            if self._jukebox.media_type_entity
            else "folder"
        )
        media_name = (
            self._jukebox.text_entity.native_value
            if self._jukebox.text_entity
            else ""
        )
        alias = (
            self._jukebox.alias_entity.native_value
            if self._jukebox.alias_entity
            else ""
        )
        tag_id = (
            self._jukebox.tag_uid_entity.native_value
            if self._jukebox.tag_uid_entity
            else self._jukebox.tag_uid
        )
        tag_id = str(tag_id or "").strip()
        media_name = str(media_name or "").strip()
        alias = str(alias or "").strip()

        await self._jukebox.async_map_tag(tag_id, media_type, media_name, alias)