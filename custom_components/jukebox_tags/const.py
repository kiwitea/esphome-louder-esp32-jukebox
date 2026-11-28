"""Constants for the Jukebox Tags integration."""

DOMAIN = "jukebox_tags"

# Configuration keys
CONF_TAG_SENSOR = "tag_sensor"
CONF_MEDIA_PLAYER = "media_player"
CONF_MA_FILESYSTEM = "ma_filesystem"
CONF_FEEDBACK_ACTION = "feedback_action"
CONF_PAUSE_ON_TAG_REMOVAL = "pause_on_tag_removal"
CONF_MAPPING_FILE_PATH = "mapping_file_path"

# Default values
DEFAULT_MAPPING_FILE_PATH = "jukebox_mappings.yaml"
LEGACY_MAPPING_FILE_PATH = "rfid_mappings.yaml"
DEFAULT_PAUSE_ON_TAG_REMOVAL = True