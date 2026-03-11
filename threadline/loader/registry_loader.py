"""Entity registry loader for .storage/core.entity_registry."""

from __future__ import annotations

import json
from pathlib import Path

from threadline.graph.model import EntityNode
from threadline.util.normalization import normalize_entity_id


class RegistryLoaderError(RuntimeError):
    """Raised when registry JSON cannot be loaded safely."""


class RegistryLoader:
    """Load Home Assistant entity registry JSON into EntityNode objects."""

    def load(self, registry_path: Path) -> dict[str, EntityNode]:
        """Return a map of normalized entity_id to EntityNode."""
        resolved = registry_path.expanduser().resolve()
        if not resolved.exists():
            raise RegistryLoaderError(f"Registry file not found: {resolved}")
        if not resolved.is_file():
            raise RegistryLoaderError(f"Registry path is not a file: {resolved}")

        try:
            payload = json.loads(resolved.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise RegistryLoaderError(f"Malformed registry JSON at {resolved}: {exc}") from exc

        entities = payload.get("data", {}).get("entities")
        if not isinstance(entities, list):
            raise RegistryLoaderError("Registry JSON missing data.entities list")

        loaded: dict[str, EntityNode] = {}
        for idx, item in enumerate(entities):
            if not isinstance(item, dict):
                raise RegistryLoaderError(f"Invalid entity record at index {idx}: expected object")

            raw_entity_id = item.get("entity_id")
            if not isinstance(raw_entity_id, str):
                raise RegistryLoaderError(f"Invalid entity_id at index {idx}: {raw_entity_id!r}")

            try:
                entity_id = normalize_entity_id(raw_entity_id)
            except ValueError as exc:
                raise RegistryLoaderError(f"Invalid normalized entity_id at index {idx}: {raw_entity_id!r}") from exc

            domain = entity_id.split(".", 1)[0]
            loaded[entity_id] = EntityNode(
                entity_id=entity_id,
                domain=domain,
                platform=item.get("platform") if isinstance(item.get("platform"), str) else None,
                friendly_name=item.get("name") if isinstance(item.get("name"), str) else None,
                registered=True,
                disabled_by=item.get("disabled_by") if isinstance(item.get("disabled_by"), str) else None,
                area_id=item.get("area_id") if isinstance(item.get("area_id"), str) else None,
            )
        return loaded
