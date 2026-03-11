"""Reference extraction coordinator.

Responsibilities:
- Coordinate YAML key, Jinja AST, regex fallback, and provenance extraction.
- Normalize all extracted entity IDs before returning evidence.
- Keep scanning resilient: warn and continue on extraction errors.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

from threadline.graph.model import ReferenceEvidence
from threadline.graph.model import EvidenceTier, SourceLocation
from threadline.util.normalization import (
    automation_entity_id_from_alias,
    automation_entity_id_from_id,
    normalize_entity_id,
)

from threadline.extractor.jinja_ast import JinjaASTExtractor
from threadline.extractor.jinja_regex import JinjaRegexExtractor
from threadline.extractor.provenance import ProvenanceError, ProvenanceExtractor
from threadline.extractor.yaml_keys import YAMLKeyExtractor


LOGGER = logging.getLogger(__name__)
SLUG_PATTERN = re.compile(r"[^a-z0-9_]+")


def extract_references(parsed_document: Any, source_file: Path) -> list[ReferenceEvidence]:
    """Extract all reference evidence records from a parsed YAML document."""
    yaml_keys = YAMLKeyExtractor()
    jinja_ast = JinjaASTExtractor()
    jinja_regex = JinjaRegexExtractor()
    provenance = ProvenanceExtractor()

    refs: list[ReferenceEvidence] = []
    refs.extend(_extract_template_entities(parsed_document, source_file, jinja_ast, jinja_regex, provenance))
    refs.extend(_extract_automation_entities(parsed_document, source_file, yaml_keys, jinja_ast, jinja_regex))
    refs.extend(_extract_trend_entities(parsed_document, source_file))

    normalized: list[ReferenceEvidence] = []
    seen: set[ReferenceEvidence] = set()
    for ref in refs:
        try:
            entity_id = normalize_entity_id(ref.entity_id)
        except ValueError:
            LOGGER.warning("Skipping invalid entity reference %r in %s", ref.entity_id, source_file)
            continue
        normalized_ref = ReferenceEvidence(
            entity_id=entity_id,
            source_location=ref.source_location,
            extraction_method=ref.extraction_method,
            evidence_tier=ref.evidence_tier,
            raw_match=ref.raw_match,
        )
        if normalized_ref in seen:
            continue
        seen.add(normalized_ref)
        normalized.append(normalized_ref)
    return normalized


def _extract_template_entities(
    parsed_document: Any,
    source_file: Path,
    jinja_ast: JinjaASTExtractor,
    jinja_regex: JinjaRegexExtractor,
    provenance: ProvenanceExtractor,
) -> list[ReferenceEvidence]:
    refs: list[ReferenceEvidence] = []
    if not isinstance(parsed_document, list):
        return refs

    for block in parsed_document:
        if not isinstance(block, dict):
            continue
        for domain, entities in block.items():
            if domain not in {"binary_sensor", "sensor"}:
                continue
            if not isinstance(entities, list):
                continue
            for entity in entities:
                if not isinstance(entity, dict):
                    continue
                source_entity = _template_source_entity(domain, entity)
                if source_entity is None:
                    continue

                for template_text, context in _find_jinja_strings(entity):
                    ast_refs = jinja_ast.extract(
                        template_text=template_text,
                        source_file=source_file,
                        context_type=context,
                        source_entity=source_entity,
                        edge_type="reads_state",
                    )
                    refs.extend(ast_refs)
                    refs.extend(
                        jinja_regex.extract(
                            template_text=template_text,
                            source_file=source_file,
                            context_type=context,
                            source_entity=source_entity,
                            edge_type="reads_state",
                            ast_evidence=ast_refs,
                        )
                    )

                try:
                    refs.extend(provenance.extract_for_entity(entity, source_file, source_entity))
                except ProvenanceError as exc:
                    LOGGER.error("%s in %s", exc, source_file)
    return refs


def _extract_automation_entities(
    parsed_document: Any,
    source_file: Path,
    yaml_keys: YAMLKeyExtractor,
    jinja_ast: JinjaASTExtractor,
    jinja_regex: JinjaRegexExtractor,
) -> list[ReferenceEvidence]:
    refs: list[ReferenceEvidence] = []
    if not isinstance(parsed_document, list):
        return refs

    for entry in parsed_document:
        if not isinstance(entry, dict):
            continue
        automation_id = entry.get("id")
        alias = entry.get("alias")
        source_entity: str | None = None
        if isinstance(automation_id, str):
            try:
                source_entity = automation_entity_id_from_id(automation_id)
            except ValueError:
                LOGGER.warning("Skipping automation entry with non-canonical id %r in %s", automation_id, source_file)
        if source_entity is None and isinstance(alias, str):
            try:
                source_entity = automation_entity_id_from_alias(alias)
            except ValueError:
                LOGGER.warning("Skipping automation entry with non-canonical alias %r in %s", alias, source_file)
        if source_entity is None:
            continue
        refs.extend(yaml_keys.extract(entry, source_file, source_entity))

        for value_template, context in _find_templates(entry):
            ast_refs = jinja_ast.extract(
                template_text=value_template,
                source_file=source_file,
                context_type=context,
                source_entity=source_entity,
                edge_type="reads_state",
            )
            refs.extend(ast_refs)
            refs.extend(
                jinja_regex.extract(
                    template_text=value_template,
                    source_file=source_file,
                    context_type=context,
                    source_entity=source_entity,
                    edge_type="reads_state",
                    ast_evidence=ast_refs,
                )
            )
    return refs


def _template_source_entity(domain: str, entity: dict[str, Any]) -> str | None:
    unique_id = entity.get("unique_id")
    if isinstance(unique_id, str) and unique_id.strip():
        return f"{domain}.{unique_id.strip()}"
    name = entity.get("name")
    if isinstance(name, str) and name.strip():
        slug = SLUG_PATTERN.sub("_", name.strip().lower()).strip("_")
        if slug:
            return f"{domain}.{slug}"
    return None


def _find_templates(node: Any) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    if isinstance(node, dict):
        for key, value in node.items():
            if key in {"value_template", "state", "template"} and isinstance(value, str):
                found.append((value, key))
            else:
                found.extend(_find_templates(value))
    elif isinstance(node, list):
        for item in node:
            found.extend(_find_templates(item))
    return found


def _find_jinja_strings(node: Any, path: str = "") -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    if isinstance(node, dict):
        for key, value in node.items():
            key_path = f"{path}.{key}" if path else str(key)
            if isinstance(value, str) and ("{{" in value or "{%" in value):
                found.append((value, key_path))
            else:
                found.extend(_find_jinja_strings(value, key_path))
    elif isinstance(node, list):
        for index, item in enumerate(node):
            item_path = f"{path}[{index}]" if path else f"[{index}]"
            found.extend(_find_jinja_strings(item, item_path))
    return found


def _extract_trend_entities(parsed_document: Any, source_file: Path) -> list[ReferenceEvidence]:
    refs: list[ReferenceEvidence] = []
    if not isinstance(parsed_document, list):
        return refs

    for item in parsed_document:
        if not isinstance(item, dict):
            continue
        if str(item.get("platform", "")).strip().lower() != "trend":
            continue
        sensors = item.get("sensors")
        if not isinstance(sensors, dict):
            continue
        for object_id, sensor_cfg in sensors.items():
            if not isinstance(object_id, str) or not isinstance(sensor_cfg, dict):
                continue
            entity_id = sensor_cfg.get("entity_id")
            if not isinstance(entity_id, str):
                continue
            source_entity = f"binary_sensor.{object_id}"
            refs.append(
                ReferenceEvidence(
                    entity_id=entity_id,
                    source_location=SourceLocation(
                        file_path=source_file,
                        line=None,
                        column=None,
                        context_type="trend.sensors.entity_id",
                    ),
                    extraction_method="yaml_key",
                    evidence_tier=EvidenceTier.A,
                    raw_match=f"source={source_entity};edge=reads_state",
                )
            )
    return refs
