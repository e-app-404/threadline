"""Jinja AST extractor (authoritative Tier A when literal arguments are static)."""

from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, nodes

from threadline.graph.model import EvidenceTier, ReferenceEvidence, SourceLocation


class JinjaASTExtractor:
    """Extract entity references from parseable Jinja template AST nodes."""

    def __init__(self) -> None:
        self._env = Environment()

    def extract(
        self,
        template_text: str,
        source_file: Path,
        context_type: str,
        source_entity: str,
        edge_type: str = "reads_state",
    ) -> list[ReferenceEvidence]:
        """Extract references from template AST."""
        try:
            ast = self._env.parse(template_text)
        except Exception:
            return []

        refs: list[ReferenceEvidence] = []
        for call in ast.find_all(nodes.Call):
            name = self._call_name(call)
            if name not in {"states", "is_state", "state_attr", "is_state_attr", "expand"}:
                continue
            entity_arg = call.args[0] if call.args else None
            if not isinstance(entity_arg, nodes.Const) or not isinstance(entity_arg.value, str):
                continue
            refs.append(
                ReferenceEvidence(
                    entity_id=entity_arg.value,
                    source_location=SourceLocation(
                        file_path=source_file,
                        line=getattr(call, "lineno", None),
                        column=None,
                        context_type=context_type,
                    ),
                    extraction_method="jinja_ast",
                    evidence_tier=EvidenceTier.A,
                    raw_match=f"source={source_entity};edge={edge_type}",
                )
            )

        for attr in ast.find_all(nodes.Getattr):
            entity_id = self._states_attr_entity_id(attr)
            if entity_id is None:
                continue
            refs.append(
                ReferenceEvidence(
                    entity_id=entity_id,
                    source_location=SourceLocation(
                        file_path=source_file,
                        line=getattr(attr, "lineno", None),
                        column=None,
                        context_type=context_type,
                    ),
                    extraction_method="jinja_ast",
                    evidence_tier=EvidenceTier.A,
                    raw_match=f"source={source_entity};edge={edge_type}",
                )
            )

        return refs

    def _call_name(self, call: nodes.Call) -> str | None:
        if isinstance(call.node, nodes.Name):
            return call.node.name
        return None

    def _states_attr_entity_id(self, attr: nodes.Getattr) -> str | None:
        if not isinstance(attr, nodes.Getattr):
            return None
        object_id = attr.attr
        parent = attr.node
        if not isinstance(parent, nodes.Getattr):
            return None
        domain = parent.attr
        root = parent.node
        if not isinstance(root, nodes.Name) or root.name != "states":
            return None
        if not isinstance(domain, str) or not isinstance(object_id, str):
            return None
        return f"{domain}.{object_id}"
