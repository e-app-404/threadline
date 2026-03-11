"""Regex fallback extractor (Tier C evidence)."""

from __future__ import annotations

import re
from pathlib import Path

from threadline.graph.model import EvidenceTier, ReferenceEvidence, SourceLocation


QUOTED_ENTITY_PATTERN = re.compile(r"['\"]([a-z_][a-z0-9_]*\.[a-z0-9_]+)['\"]")


class JinjaRegexExtractor:
    """Extract references not captured by AST parser using regex heuristics."""

    def extract(
        self,
        template_text: str,
        source_file: Path,
        context_type: str,
        source_entity: str,
        edge_type: str = "reads_state",
        ast_evidence: list[ReferenceEvidence] | None = None,
    ) -> list[ReferenceEvidence]:
        """Extract fallback references and deduplicate against ast_evidence."""
        existing = {e.entity_id for e in (ast_evidence or [])}
        refs: list[ReferenceEvidence] = []
        for match in QUOTED_ENTITY_PATTERN.finditer(template_text):
            entity_id = match.group(1)
            if entity_id in existing:
                continue
            refs.append(
                ReferenceEvidence(
                    entity_id=entity_id,
                    source_location=SourceLocation(
                        file_path=source_file,
                        line=None,
                        column=None,
                        context_type=context_type,
                    ),
                    extraction_method="regex",
                    evidence_tier=EvidenceTier.C,
                    raw_match=f"source={source_entity};edge={edge_type}",
                )
            )
        return refs
