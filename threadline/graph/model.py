"""
model.py

Canonical data model for the threadline dependency graph.
All entity IDs stored here must already be normalized (lowercase, stripped).
networkx is not imported in this module — graph topology lives in plain Python structures.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Literal


class EvidenceTier(str, Enum):
    A = "A"  # Structural YAML key or AST-extracted literal
    B = "B"  # Declared provenance metadata (meta: block)
    C = "C"  # Regex fallback extraction
    D = "D"  # Runtime-only annotation (Phase 3)


CONFIDENCE_SCORE: dict[EvidenceTier, float] = {
    EvidenceTier.A: 1.00,
    EvidenceTier.B: 0.85,
    EvidenceTier.C: 0.60,
    EvidenceTier.D: 0.40,
}


@dataclass(frozen=True)
class SourceLocation:
    file_path: Path
    line: int | None
    column: int | None
    context_type: str  # e.g. "value_template", "trigger.entity_id", "meta.upstream_sources"


@dataclass(frozen=True)
class ReferenceEvidence:
    entity_id: str
    source_location: SourceLocation
    extraction_method: str  # e.g. "jinja_ast", "yaml_key", "regex", "provenance_meta"
    evidence_tier: EvidenceTier
    raw_match: str | None = None


@dataclass
class EntityNode:
    node_type: Literal["entity"] = "entity"
    entity_id: str = ""
    domain: str = ""
    platform: str | None = None
    friendly_name: str | None = None
    registered: bool = True
    disabled_by: str | None = None
    area_id: str | None = None
    declared_upstreams: list[str] = field(default_factory=list)
    declared_downstreams: list[str] = field(default_factory=list)
    runtime_state: str | None = None  # Phase 3 — None in Phase 1
    last_seen: str | None = None  # Phase 3 — None in Phase 1


@dataclass
class ConfigSurfaceNode:
    node_type: Literal["config_surface"] = "config_surface"
    surface_id: str = ""  # Relative path from config root (e.g. "domain/templates/sleep_state.yaml")
    surface_type: str = ""  # e.g. "template_file", "automation_file", "helper_file"
    file_path: Path | None = None
    defines_entities: list[str] = field(default_factory=list)


class EdgeType(str, Enum):
    # Entity -> Entity
    READS_STATE = "reads_state"
    TRIGGERS_ON = "triggers_on"
    CALLS_SERVICE = "calls_service"
    MEMBER_OF = "member_of"

    # ConfigSurface -> Entity
    DEFINES = "defines"
    CONTAINS_ENTITY = "contains_entity"
    REFERENCES = "references"

    # Entity -> ConfigSurface
    DEFINED_IN = "defined_in"


@dataclass(frozen=True)
class GraphEdge:
    source: str
    target: str
    edge_type: EdgeType
    evidence_tier: EvidenceTier  # Highest tier among all evidence records
    confidence_score: float  # Derived from evidence_tier via CONFIDENCE_SCORE map
    references: tuple[ReferenceEvidence, ...]  # All contributing evidence records


@dataclass
class DependencyGraph:
    entity_nodes: dict[str, EntityNode] = field(default_factory=dict)
    surface_nodes: dict[str, ConfigSurfaceNode] = field(default_factory=dict)
    edges: list[GraphEdge] = field(default_factory=list)
    scan_metadata: dict = field(default_factory=dict)

    # Required helper method signatures — implement in queries.py, exposed here as stubs
    def entity_subgraph(self) -> Any: ...
    def upstream_entities(self, entity_id: str) -> list[str]: ...
    def downstream_entities(self, entity_id: str) -> list[str]: ...
    def defining_surfaces(self, entity_id: str) -> list[ConfigSurfaceNode]: ...
    def referencing_surfaces(self, entity_id: str) -> list[ConfigSurfaceNode]: ...
    def file_impact(self, entity_id: str) -> list[Path]: ...
