"""JSON exporter for DependencyGraph."""

from __future__ import annotations

import json
from pathlib import Path

from threadline.graph.model import DependencyGraph


def export_json(graph: DependencyGraph, output_path: Path | None = None) -> str:
    """Serialize graph to JSON and optionally write to output_path."""
    payload = {
        "entity_nodes": {
            entity_id: {
                "node_type": node.node_type,
                "entity_id": node.entity_id,
                "domain": node.domain,
                "platform": node.platform,
                "friendly_name": node.friendly_name,
                "registered": node.registered,
                "disabled_by": node.disabled_by,
                "area_id": node.area_id,
                "declared_upstreams": node.declared_upstreams,
                "declared_downstreams": node.declared_downstreams,
                "runtime_state": node.runtime_state,
                "last_seen": node.last_seen,
            }
            for entity_id, node in graph.entity_nodes.items()
        },
        "surface_nodes": {
            surface_id: {
                "node_type": node.node_type,
                "surface_id": node.surface_id,
                "surface_type": node.surface_type,
                "file_path": str(node.file_path) if node.file_path is not None else None,
                "defines_entities": node.defines_entities,
            }
            for surface_id, node in graph.surface_nodes.items()
        },
        "edges": [
            {
                "source": edge.source,
                "target": edge.target,
                "edge_type": edge.edge_type.value,
                "evidence_tier": edge.evidence_tier.value,
                "confidence_score": edge.confidence_score,
                "references": [
                    {
                        "entity_id": ref.entity_id,
                        "source_location": {
                            "file_path": str(ref.source_location.file_path),
                            "line": ref.source_location.line,
                            "column": ref.source_location.column,
                            "context_type": ref.source_location.context_type,
                        },
                        "extraction_method": ref.extraction_method,
                        "evidence_tier": ref.evidence_tier.value,
                        "raw_match": ref.raw_match,
                    }
                    for ref in edge.references
                ],
            }
            for edge in graph.edges
        ],
        "scan_metadata": graph.scan_metadata,
    }
    text = json.dumps(payload, indent=2, sort_keys=True)
    if output_path is not None:
        output_path.write_text(text, encoding="utf-8")
    return text
