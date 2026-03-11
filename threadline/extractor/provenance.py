"""Provenance metadata parser (Tier B evidence, parse-only in Phase 1)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from threadline.graph.model import EvidenceTier, ReferenceEvidence, SourceLocation


class ProvenanceError(ValueError):
    """Raised when meta schema is invalid at parse time."""


class ProvenanceExtractor:
    """Parse meta blocks and emit tier-B declared upstream references."""

    def extract_for_entity(self, entity_block: Any, source_file: Path, source_entity: str) -> list[ReferenceEvidence]:
        """Extract provenance declarations for one entity block."""
        if not isinstance(entity_block, dict) or "meta" not in entity_block:
            return []

        meta = entity_block.get("meta")
        if not isinstance(meta, dict):
            raise ProvenanceError("META-01: meta exists but is not a mapping")

        upstreams = meta.get("upstream_sources")
        if not isinstance(upstreams, list) or not all(isinstance(v, str) for v in upstreams):
            raise ProvenanceError("META-01: meta.upstream_sources must be a list[str]")

        line, col = self._line_col_for_key(meta, "upstream_sources")
        refs: list[ReferenceEvidence] = []
        for upstream in upstreams:
            refs.append(
                ReferenceEvidence(
                    entity_id=upstream,
                    source_location=SourceLocation(
                        file_path=source_file,
                        line=(line + 1) if isinstance(line, int) else None,
                        column=(col + 1) if isinstance(col, int) else None,
                        context_type="meta.upstream_sources",
                    ),
                    extraction_method="provenance_meta",
                    evidence_tier=EvidenceTier.B,
                    raw_match=f"source={source_entity};edge=reads_state",
                )
            )
        return refs

    def _line_col_for_key(self, mapping: Any, key: str) -> tuple[int | None, int | None]:
        lc = getattr(mapping, "lc", None)
        if lc is None or not hasattr(lc, "data"):
            return (None, None)
        data = lc.data.get(key)
        if not isinstance(data, list) or len(data) < 2:
            return (None, None)
        return (data[0], data[1])
