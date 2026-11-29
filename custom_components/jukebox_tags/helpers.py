"""Helper functions for the Jukebox Tags integration."""
import logging
from typing import Dict

import yaml
from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)


def load_mappings(hass: HomeAssistant, file_path: str) -> Dict[str, Dict[str, str]]:
    """Load tag mappings from a YAML file."""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            mappings = yaml.safe_load(f)
            if isinstance(mappings, dict):
                _LOGGER.info("Loaded %d mappings from %s", len(mappings), file_path)
                return mappings
            _LOGGER.warning("Mapping file %s is not a valid dictionary.", file_path)
            return {}
    except FileNotFoundError:
        _LOGGER.debug("Mapping file not found at %s, starting with empty map.", file_path)
        return {}
    except yaml.YAMLError as e:
        _LOGGER.error("Error reading mapping file %s: %s", file_path, e)
        return {}


def normalize_mappings(mappings: Dict) -> Dict[str, Dict[str, str]]:
    """Convert legacy simple mappings to the normalized dict format."""
    normalized = {}
    for tag_id, mapping in mappings.items():
        if isinstance(mapping, dict):
            normalized[tag_id] = {
                "type": mapping.get("type") or "playlist",
                "name": mapping.get("name") or "",
                "alias": mapping.get("alias") or tag_id,
            }
        else:
            normalized[tag_id] = {
                "type": "playlist",
                "name": str(mapping),
                "alias": tag_id,
            }
    return normalized


def save_mappings(hass: HomeAssistant, file_path: str, mappings: Dict) -> bool:
    """Save tag mappings to a YAML file."""
    try:
        normalized = normalize_mappings(mappings)
        with open(file_path, "w", encoding="utf-8") as f:
            yaml.safe_dump(normalized, f, default_flow_style=False, sort_keys=False)
            _LOGGER.info("Saved %d mappings to %s", len(normalized), file_path)
        return True
    except Exception as e:
        _LOGGER.error("Error saving mapping file %s: %s", file_path, e)
        return False