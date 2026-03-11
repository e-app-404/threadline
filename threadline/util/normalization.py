"""
normalization.py

Entity ID normalization for threadline.
All entity IDs must pass through normalize_entity_id() before graph insertion.
The graph model must never store mixed-case or unstripped entity IDs.
"""

import re

ENTITY_ID_PATTERN = re.compile(r"^[a-z_][a-z0-9_]*\.[a-z0-9_]+$")
NON_OBJECT_ID_CHARS = re.compile(r"[^a-z0-9_]+")


def normalize_entity_id(entity_id: str) -> str:
    """
    Normalize a Home Assistant entity ID.

    Rules:
    - Strip leading/trailing whitespace
    - Convert to lowercase
    - Validate domain.object_id format

    Raises:
        ValueError: If the result does not match the canonical HA entity ID format.
    """
    normalized = entity_id.strip().lower()
    if not ENTITY_ID_PATTERN.match(normalized):
        raise ValueError(
            f"Invalid entity ID after normalization: {normalized!r} "
            f"(original: {entity_id!r}). "
            f"Expected format: domain.object_id (e.g. binary_sensor.sleeping or sensor.0xabc123)"
        )
    return normalized


def automation_entity_id_from_id(automation_id: str) -> str:
    """Map automation YAML id values to canonical automation entity_id strings.

    Home Assistant automation IDs can contain characters that are not valid in
    entity object_ids (for example UUID dashes). Convert to a deterministic
    object_id shape and then normalize.
    """
    object_id = NON_OBJECT_ID_CHARS.sub("_", automation_id.strip().lower()).strip("_")
    if not object_id:
        raise ValueError(f"Invalid automation id for entity conversion: {automation_id!r}")
    return normalize_entity_id(f"automation.{object_id}")


def automation_entity_id_from_alias(alias: str) -> str:
    """Map automation alias values to canonical automation entity_id strings.

    This is a fallback for manual automations that do not define an explicit id.
    """
    object_id = NON_OBJECT_ID_CHARS.sub("_", alias.strip().lower()).strip("_")
    if not object_id:
        raise ValueError(f"Invalid automation alias for entity conversion: {alias!r}")
    return normalize_entity_id(f"automation.{object_id}")
