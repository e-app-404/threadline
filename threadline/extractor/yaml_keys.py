"""Structural YAML key extractor (Tier A evidence)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from threadline.graph.model import EvidenceTier, ReferenceEvidence, SourceLocation


class YAMLKeyExtractor:
    """Extract entity references from known Home Assistant YAML key patterns."""

    def extract(
        self,
        parsed_document: Any,
        source_file: Path,
        source_entity: str,
    ) -> list[ReferenceEvidence]:
        """Extract structural key references for one owning source entity."""
        refs: list[ReferenceEvidence] = []

        triggers = None
        if isinstance(parsed_document, dict):
            triggers = parsed_document.get("trigger", parsed_document.get("triggers"))
        refs.extend(self._extract_entity_field(triggers, source_file, source_entity, "trigger.entity_id", "triggers_on"))

        conditions = None
        if isinstance(parsed_document, dict):
            conditions = parsed_document.get("condition", parsed_document.get("conditions"))
        refs.extend(self._extract_entity_field(conditions, source_file, source_entity, "condition.entity_id", "reads_state"))

        actions = None
        if isinstance(parsed_document, dict):
            actions = parsed_document.get("action", parsed_document.get("actions"))
        refs.extend(self._extract_action_targets(actions, source_file, source_entity))
        refs.extend(self._extract_entities_lists(parsed_document, source_file, source_entity))
        return refs

    def _extract_action_targets(self, actions: Any, source_file: Path, source_entity: str) -> list[ReferenceEvidence]:
        if actions is None:
            return []
        refs: list[ReferenceEvidence] = []
        items = actions if isinstance(actions, list) else [actions]
        for action in items:
            refs.extend(self._walk_action_node(action, source_file, source_entity))
        return refs

    def _walk_action_node(self, node: Any, source_file: Path, source_entity: str) -> list[ReferenceEvidence]:
        refs: list[ReferenceEvidence] = []
        if isinstance(node, list):
            for item in node:
                refs.extend(self._walk_action_node(item, source_file, source_entity))
            return refs

        if not isinstance(node, dict):
            return refs

        # Service targets in actions.
        refs.extend(
            self._extract_entity_field(
                node.get("target"),
                source_file,
                source_entity,
                "action.target.entity_id",
                "calls_service",
            )
        )
        refs.extend(
            self._extract_entity_field(
                node.get("entity_id"),
                source_file,
                source_entity,
                "action.entity_id",
                "calls_service",
            )
        )
        for data_key in ("data", "data_template", "service_data", "service_data_template"):
            if data_key in node:
                refs.extend(
                    self._extract_entity_field(
                        node.get(data_key),
                        source_file,
                        source_entity,
                        f"action.{data_key}.entity_id",
                        "calls_service",
                    )
                )

        # Nested choose/if blocks frequently embed condition entity_id references.
        refs.extend(
            self._extract_entity_field(
                node.get("condition", node.get("conditions")),
                source_file,
                source_entity,
                "condition.entity_id",
                "reads_state",
            )
        )

        # Recurse through nested action containers.
        for key in ("action", "actions", "sequence", "default", "then", "else", "choose", "parallel"):
            if key in node:
                refs.extend(self._walk_action_node(node.get(key), source_file, source_entity))

        # choose entries are typically dicts with conditions/sequence keys.
        choose = node.get("choose")
        if isinstance(choose, list):
            for branch in choose:
                if isinstance(branch, dict):
                    refs.extend(
                        self._extract_entity_field(
                            branch.get("condition", branch.get("conditions")),
                            source_file,
                            source_entity,
                            "condition.entity_id",
                            "reads_state",
                        )
                    )
                    refs.extend(self._walk_action_node(branch.get("sequence"), source_file, source_entity))

        return refs

    def _extract_entities_lists(self, node: Any, source_file: Path, source_entity: str) -> list[ReferenceEvidence]:
        refs: list[ReferenceEvidence] = []
        if isinstance(node, dict):
            for key, value in node.items():
                if key == "entities":
                    refs.extend(
                        self._evidence_for_values(
                            values=self._coerce_entity_values(value),
                            source_file=source_file,
                            context_type="entities",
                            source_entity=source_entity,
                            edge_type="member_of",
                            line_col=self._line_col_for_key(node, key),
                        )
                    )
                else:
                    refs.extend(self._extract_entities_lists(value, source_file, source_entity))
        elif isinstance(node, list):
            for item in node:
                refs.extend(self._extract_entities_lists(item, source_file, source_entity))
        return refs

    def _extract_entity_field(
        self,
        node: Any,
        source_file: Path,
        source_entity: str,
        context_type: str,
        edge_type: str,
    ) -> list[ReferenceEvidence]:
        values: list[str] = []
        line = None
        col = None

        if isinstance(node, dict) and "entity_id" in node:
            line, col = self._line_col_for_key(node, "entity_id")
            values = self._coerce_entity_values(node.get("entity_id"))
        elif context_type == "condition.entity_id":
            values = self._collect_condition_entity_ids(node)
        elif context_type == "trigger.entity_id":
            values = self._collect_trigger_entity_ids(node)
        else:
            values = self._coerce_entity_values(node)

        refs: list[ReferenceEvidence] = []
        return self._evidence_for_values(
            values=values,
            source_file=source_file,
            context_type=context_type,
            source_entity=source_entity,
            edge_type=edge_type,
            line_col=(line, col),
        )

    def _evidence_for_values(
        self,
        values: list[str],
        source_file: Path,
        context_type: str,
        source_entity: str,
        edge_type: str,
        line_col: tuple[int | None, int | None],
    ) -> list[ReferenceEvidence]:
        line, col = line_col
        refs: list[ReferenceEvidence] = []
        for value in values:
            refs.append(
                ReferenceEvidence(
                    entity_id=value,
                    source_location=SourceLocation(
                        file_path=source_file,
                        line=(line + 1) if isinstance(line, int) else None,
                        column=(col + 1) if isinstance(col, int) else None,
                        context_type=context_type,
                    ),
                    extraction_method="yaml_key",
                    evidence_tier=EvidenceTier.A,
                    raw_match=f"source={source_entity};edge={edge_type}",
                )
            )
        return refs

    def _collect_trigger_entity_ids(self, node: Any) -> list[str]:
        items = node if isinstance(node, list) else [node]
        values: list[str] = []
        for item in items:
            if isinstance(item, dict):
                values.extend(self._coerce_entity_values(item.get("entity_id")))
        return values

    def _collect_condition_entity_ids(self, node: Any) -> list[str]:
        items = node if isinstance(node, list) else [node]
        values: list[str] = []
        for item in items:
            if isinstance(item, dict):
                values.extend(self._coerce_entity_values(item.get("entity_id")))
        return values

    def _coerce_entity_values(self, value: Any) -> list[str]:
        if isinstance(value, str):
            return [value]
        if isinstance(value, list):
            return [v for v in value if isinstance(v, str)]
        return []

    def _line_col_for_key(self, mapping: Any, key: str) -> tuple[int | None, int | None]:
        lc = getattr(mapping, "lc", None)
        if lc is None or not hasattr(lc, "data"):
            return (None, None)
        data = lc.data.get(key)
        if not isinstance(data, list) or len(data) < 2:
            return (None, None)
        return (data[0], data[1])
