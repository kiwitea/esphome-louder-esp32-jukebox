"""The Jukebox Tags integration."""
import logging
import os

from homeassistant.core import HomeAssistant, State
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers import event
from homeassistant.const import STATE_IDLE, STATE_OFF, STATE_PAUSED, STATE_PLAYING


from .const import (
    DOMAIN,
    CONF_TAG_SENSOR,
    CONF_MEDIA_PLAYER,
    CONF_MA_FILESYSTEM,
    CONF_FEEDBACK_ACTION,
    CONF_PAUSE_ON_TAG_REMOVAL,
    DEFAULT_MAPPING_FILE_PATH,
    LEGACY_MAPPING_FILE_PATH,
    DEFAULT_PAUSE_ON_TAG_REMOVAL,
)

_LOGGER = logging.getLogger(__name__)

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Jukebox Tags from a config entry."""
    hass.data.setdefault(DOMAIN, {})
    jukebox = JukeboxTags(hass, entry)
    hass.data[DOMAIN][entry.entry_id] = jukebox

    await jukebox.async_setup()

    await hass.config_entries.async_forward_entry_setups(entry, ["text", "button", "select"])

    entry.async_on_unload(entry.add_update_listener(update_listener))

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(
        entry, ["text", "button", "select"]
    )
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)

    return unload_ok


async def update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Handle options update."""
    await hass.config_entries.async_reload(entry.entry_id)


class JukeboxTags:
    """The main class for the Jukebox Tags integration."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry):
        """Initialize Jukebox Tags."""
        self.hass = hass
        self.entry = entry
        self.config = {**entry.data, **entry.options}
        self.mappings = {}
        self.last_tag = None
        self.tag_uid = None
        self.current_tag = None
        self.tag_uid_entity = None
        self.text_entity = None
        self.alias_entity = None
        self.media_type_entity = None
        self.last_played_playlist_name = None

    async def async_setup(self):
        """Set up the jukebox."""
        from .helpers import load_mappings

        # Load mappings
        mapping_file = self.hass.config.path(DEFAULT_MAPPING_FILE_PATH)
        mapping_file_exists = await self.hass.async_add_executor_job(
            os.path.isfile, mapping_file
        )
        if not mapping_file_exists:
            legacy_mapping_file = self.hass.config.path(LEGACY_MAPPING_FILE_PATH)
            legacy_mapping_file_exists = await self.hass.async_add_executor_job(
                os.path.isfile, legacy_mapping_file
            )
            if legacy_mapping_file_exists:
                mapping_file = legacy_mapping_file

        self.mappings = await self.hass.async_add_executor_job(
            load_mappings, self.hass, mapping_file
        )

        # Register state listener
        self.entry.async_on_unload(
            event.async_track_state_change_event(
                self.hass, self.config[CONF_TAG_SENSOR], self.async_tag_changed_handler
            )
        )

        # Register services
        self.hass.services.async_register(
            DOMAIN, "map_tag", self.async_map_tag_service
        )

    async def async_tag_changed_handler(self, event_data):
        """Handle state changes for the tag sensor."""
        new_state = event_data.data.get("new_state")
        if not new_state:
            return

        new_tag = new_state.state
        _LOGGER.debug("Tag sensor changed to: %s", new_tag)

        # Tag is presented
        if new_tag and new_tag.lower() not in ["none", "unknown", ""]:
            # Update the editable mapping fields on every presented-tag state change.
            self.last_tag = new_tag
            self.tag_uid = new_tag
            if self.tag_uid_entity:
                self.tag_uid_entity.update_value(new_tag)

            if new_tag in self.mappings:
                mapping = self.mappings[new_tag]
                if isinstance(mapping, dict):
                    alias = mapping.get("alias") or new_tag
                    media_type = mapping.get("type") or "playlist"
                    if media_type not in ("playlist", "folder"):
                        media_type = "playlist"
                    media_name = mapping.get("name") or ""
                    if self.text_entity:
                        self.text_entity.update_value(media_name)
                    if self.alias_entity:
                        self.alias_entity.update_value(alias)
                    if self.media_type_entity:
                        self.media_type_entity.update_option(media_type)
                else:  # Handle old, simple mapping format
                    if self.text_entity:
                        self.text_entity.update_value(mapping)
                    if self.alias_entity:
                        self.alias_entity.update_value(new_tag)
                    if self.media_type_entity:
                        self.media_type_entity.update_option("playlist")
            else:  # Unmapped tag, clear the fields
                if self.text_entity:
                    self.text_entity.update_value("")
                if self.alias_entity:
                    self.alias_entity.update_value("")
                if self.media_type_entity:
                    self.media_type_entity.update_option("folder")

            if new_tag not in self.mappings:
                _LOGGER.warning("Unmapped tag scanned: %s", new_tag)
                self.current_tag = new_tag
                await self.async_play_feedback(success=False)
                return

            # If it's the same tag, decide whether to resume or restart.
            if self.current_tag == new_tag:
                media_player_entity_id = self.config[CONF_MEDIA_PLAYER]
                media_player_state = self.hass.states.get(media_player_entity_id)

                if media_player_state and media_player_state.state == STATE_PAUSED:
                    await self.async_play_feedback(success=True)
                    await self.async_resume_playback()
                else:
                    # If the player is idle, off, or in any other state,
                    # treat it as a new request to play from the beginning.
                    _LOGGER.info("Player is not paused, restarting media for tag %s", new_tag)
                    if new_tag in self.mappings:
                        await self.async_play_feedback(success=True)
                        mapping = self.mappings[new_tag]
                        if isinstance(mapping, dict):
                            media_type = mapping.get("type", "playlist")
                            media_name = mapping.get("name")
                        else:
                            media_type = "playlist"
                            media_name = mapping
                        if media_name:
                            if media_type == "folder":
                                await self.async_start_new_folder(media_name)
                            else:
                                await self.async_start_new_playlist(media_name)
            # Otherwise, it's a new media.
            else:
                self.current_tag = new_tag
                await self.async_play_feedback(success=True)
                mapping = self.mappings[new_tag]
                if isinstance(mapping, dict):
                    media_type = mapping.get("type", "playlist")
                    media_name = mapping.get("name")
                else:
                    media_type = "playlist"
                    media_name = mapping

                if media_name:
                    if media_type == "folder":
                        await self.async_start_new_folder(media_name)
                    else:
                        await self.async_start_new_playlist(media_name)
                else:
                    _LOGGER.warning("No media name found for tag: %s", new_tag)
        # Tag is removed
        else:
            if not self.config.get(
                CONF_PAUSE_ON_TAG_REMOVAL, DEFAULT_PAUSE_ON_TAG_REMOVAL
            ):
                _LOGGER.debug("Tag removed; configured to keep playback running")
            elif self.current_tag:
                media_player_entity_id = self.config[CONF_MEDIA_PLAYER]
                media_player_state = self.hass.states.get(media_player_entity_id)

                # Only pause if the player is currently playing
                if media_player_state and media_player_state.state == STATE_PLAYING:
                    await self.async_pause_player()
                # We don't clear current_tag here, so we can resume it later

    async def async_start_new_playlist(self, playlist_name: str):
        """Start a new playlist from the beginning."""
        _LOGGER.info("Starting new playlist '%s'", playlist_name)
        from homeassistant.exceptions import HomeAssistantError

        try:
            service_data = {
                "entity_id": self.config[CONF_MEDIA_PLAYER],
                "media_id": playlist_name,
                "media_type": "playlist",
            }
            _LOGGER.debug("Calling music_assistant.play_media with data: %s", service_data)
            await self.hass.services.async_call(
                "music_assistant",
                "play_media",
                service_data,
                blocking=True,
            )
        except HomeAssistantError as err:
            _LOGGER.error(
                "Error playing playlist '%s': %s. Please ensure the playlist name is spelled correctly and exists in Music Assistant.",
                playlist_name,
                err,
            )

    async def async_start_new_folder(self, folder_name: str):
        """HACK: play a Music Assistant folder now (hardcoded filesystem + device)."""
        from homeassistant.exceptions import HomeAssistantError

        filesystem = self.config.get(CONF_MA_FILESYSTEM)
        if not filesystem:
            _LOGGER.error("Music Assistant filesystem ID is not configured.")
            return

        # Build "<filesystem>://folder/<path>"
        path = str(folder_name).strip().lstrip("/\\").replace("\\", "/")
        media_id = f"{filesystem}://folder/{path}"
        _LOGGER.info("Starting new folder '%s'", media_id)
        try:
            service_data = {
                "entity_id": self.config[CONF_MEDIA_PLAYER],
                "media_id": media_id,
                "media_type": "folder",
            }
            _LOGGER.debug("Calling music_assistant.play_media with data: %s", service_data)
            await self.hass.services.async_call(
                "music_assistant",
                "play_media",
                service_data,
                blocking=True,
            )
        except HomeAssistantError as err:
            _LOGGER.error("MA folder play failed (%s): %s", media_id, err)

    async def async_resume_playback(self):
        """Resume the currently paused media player."""
        _LOGGER.info("Resuming playback")
        await self.hass.services.async_call(
            "media_player",
            "media_play",
            {"entity_id": self.config[CONF_MEDIA_PLAYER]},
            blocking=True,
        )

    async def async_play_feedback(self, *, success: bool) -> None:
        """Ask the ESPHome device to play its locally stored tag feedback tone."""
        feedback_action = self.config.get(CONF_FEEDBACK_ACTION)
        if not feedback_action:
            return

        domain, separator, action = feedback_action.partition(".")
        if domain != "esphome" or not separator or not action:
            _LOGGER.error(
                "Invalid ESPHome feedback action '%s'; expected esphome.<action>",
                feedback_action,
            )
            return

        from homeassistant.exceptions import HomeAssistantError

        try:
            await self.hass.services.async_call(
                domain,
                action,
                {"success": success},
                blocking=False,
            )
        except HomeAssistantError as err:
            _LOGGER.warning(
                "Unable to play tag feedback tone via %s: %s",
                feedback_action,
                err,
            )

    async def async_pause_player(self):
        """Pause the media player."""
        _LOGGER.info("Pausing player")
        await self.hass.services.async_call(
            "media_player",
            "media_pause",
            {"entity_id": self.config[CONF_MEDIA_PLAYER]},
            blocking=True,
        )

    async def async_map_tag(
        self, tag_id: str, media_type: str, media_name: str, alias: str = None
    ) -> bool:
        """Map a tag to a media item and save it."""
        from .helpers import normalize_mappings, save_mappings

        tag_id = str(tag_id or "").strip()
        media_name = str(media_name or "").strip()
        if not tag_id or not media_name:
            _LOGGER.error(
                "Cannot map tag. Tag ID or Media Name is missing. Tag: '%s', Media: '%s'",
                tag_id,
                media_name,
            )
            return False
        if media_type not in ("playlist", "folder"):
            _LOGGER.error("Cannot map tag '%s': invalid media type '%s'", tag_id, media_type)
            return False

        _LOGGER.info("Mapping tag '%s' to %s '%s'", tag_id, media_type, media_name)
        updated_mappings = dict(self.mappings)
        updated_mappings[tag_id] = {
            "type": media_type,
            "name": media_name,
            "alias": alias or tag_id,
        }

        mapping_file = self.hass.config.path(DEFAULT_MAPPING_FILE_PATH)
        save_result = await self.hass.async_add_executor_job(
            save_mappings, self.hass, mapping_file, updated_mappings
        )
        if save_result is False:
            return False
        self.mappings = normalize_mappings(updated_mappings)
        self.tag_uid = tag_id
        self.last_tag = tag_id
        self.current_tag = None  # Clear current tag to force re-evaluation
        return True

    async def async_map_tag_service(self, service_call):
        """Handle the map_tag service call."""
        tag_id = service_call.data.get("tag_id")
        media_type = service_call.data.get("media_type", "playlist")
        media_name = service_call.data.get("media_name")
        alias = service_call.data.get("alias")
        await self.async_map_tag(tag_id, media_type, media_name, alias)


