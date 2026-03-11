"""DependencyGraph assembly from loaded surfaces, registry nodes, and extracted evidence."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from threadline.graph.model import (
    CONFIDENCE_SCORE,
    ConfigSurfaceNode,
    DependencyGraph,
    EdgeType,
    EntityNode,
    EvidenceTier,
    GraphEdge,
    ReferenceEvidence,
    SourceLocation,
)
from threadline.loader.yaml_loader import LoadedDocument
from threadline.util.normalization import (
    automation_entity_id_from_alias,
    automation_entity_id_from_id,
    normalize_entity_id,
)

# Import side-effect binds DependencyGraph helper methods.
from threadline.graph import queries as _queries  # noqa: F401


class GraphBuilderError(RuntimeError):
    """Raised when graph assembly inputs are invalid."""


class GraphBuilder:
    """Build and merge graph nodes and edges according to merge policy."""

    def __init__(
        self,
        config_dir: Path,
        loaded_documents: list[LoadedDocument],
        registry_entities: dict[str, EntityNode],
        references: list[ReferenceEvidence],
    ) -> None:
        self._config_dir = config_dir.expanduser().resolve()
        self._loaded_documents = loaded_documents
        self._registry_entities = registry_entities
        self._references = references

    def build(self) -> DependencyGraph:
        """Construct a DependencyGraph."""
        graph = DependencyGraph()

        for entity_id, node in self._registry_entities.items():
            graph.entity_nodes[entity_id] = node

        edge_refs: dict[tuple[str, str, EdgeType], set[ReferenceEvidence]] = {}

        for doc in self._loaded_documents:
            rel = self._relative_surface_id(doc.source_file)
            surface = ConfigSurfaceNode(
                surface_id=rel,
                surface_type=self._surface_type(rel),
                file_path=doc.source_file,
            )
            graph.surface_nodes[rel] = surface

            defined = self._defined_entities_for_doc(doc)
            for entity_id in sorted(defined):
                if entity_id not in graph.entity_nodes:
                    graph.entity_nodes[entity_id] = EntityNode(
                        entity_id=entity_id,
                        domain=entity_id.split(".", 1)[0],
                        registered=False,
                    )
                surface.defines_entities.append(entity_id)
                define_ref = ReferenceEvidence(
                    entity_id=entity_id,
                    source_location=SourceLocation(
                        file_path=doc.source_file,
                        line=1,
                        column=1,
                        context_type="definition",
                    ),
                    extraction_method="surface_define",
                    evidence_tier=EvidenceTier.A,
                    raw_match=f"source={rel};edge={EdgeType.DEFINES.value}",
                )
                self._accumulate(edge_refs, rel, entity_id, EdgeType.DEFINES, define_ref)
                self._accumulate(edge_refs, rel, entity_id, EdgeType.CONTAINS_ENTITY, define_ref)

        for ref in self._references:
            source, edge_type = self._decode_ref_meta(ref.raw_match)
            if not source or not edge_type:
                continue
            target = normalize_entity_id(ref.entity_id)
            if source not in graph.entity_nodes:
                graph.entity_nodes[source] = EntityNode(
                    entity_id=source,
                    domain=source.split(".", 1)[0],
                    registered=False,
                )
            if target not in graph.entity_nodes:
                graph.entity_nodes[target] = EntityNode(
                    entity_id=target,
                    domain=target.split(".", 1)[0],
                    registered=False,
                )
            self._accumulate(edge_refs, source, target, edge_type, ref)

            # Add surface -> entity references for file impact queries.
            surface_id = self._relative_surface_id(ref.source_location.file_path)
            if surface_id in graph.surface_nodes and ref.evidence_tier != EvidenceTier.B:
                self._accumulate(edge_refs, surface_id, target, EdgeType.REFERENCES, ref)

        graph.edges = self._finalize_edges(edge_refs)
        graph.scan_metadata = {
            "config_dir": str(self._config_dir),
            "loaded_document_count": len(self._loaded_documents),
            "reference_count": len(self._references),
        }
        return graph

    def _relative_surface_id(self, path: Path) -> str:
        try:
            return str(path.resolve().relative_to(self._config_dir).as_posix())
        except ValueError as exc:
            raise GraphBuilderError(f"File {path} is outside config_dir {self._config_dir}") from exc

    def _surface_type(self, rel: str) -> str:
        if rel == "configuration.yaml":
            return "root_config"
        if rel == "automations.yaml":
            return "ui_automation_file"
        if rel.startswith("domain/templates/"):
            return "template_file"
        if rel.startswith("domain/automations/"):
            return "automation_file"
        if rel.startswith("domain/helpers/"):
            return "helper_file"
        return "yaml_file"

    def _defined_entities_for_doc(self, doc: LoadedDocument) -> set[str]:
        rel = self._relative_surface_id(doc.source_file)
        parsed = doc.parsed
        defined: set[str] = set()

        if rel.startswith("domain/templates/") and isinstance(parsed, list):
            for block in parsed:
                if not isinstance(block, dict):
                    continue
                for domain, entities in block.items():
                    if domain not in {"binary_sensor", "sensor"} or not isinstance(entities, list):
                        continue
                    for entity in entities:
                        unique_id = entity.get("unique_id") if isinstance(entity, dict) else None
                        if isinstance(unique_id, str):
                            defined.add(normalize_entity_id(f"{domain}.{unique_id}"))

        if rel in {"automations.yaml"} or rel.startswith("domain/automations/"):
            if isinstance(parsed, list):
                for item in parsed:
                    aid = item.get("id") if isinstance(item, dict) else None
                    if isinstance(aid, str):
                        defined.add(automation_entity_id_from_id(aid))
                        continue
                    alias = item.get("alias") if isinstance(item, dict) else None
                    if isinstance(alias, str):
                        defined.add(automation_entity_id_from_alias(alias))

        if rel.startswith("domain/helpers/") and isinstance(parsed, dict):
            domain = rel.split("/")[-1].split(".")[0]
            for key in parsed.keys():
                if isinstance(key, str):
                    defined.add(normalize_entity_id(f"{domain}.{key}"))

        return defined

    def _decode_ref_meta(self, raw_match: str | None) -> tuple[str | None, EdgeType | None]:
        if not raw_match:
            return (None, None)
        parts = dict(
            item.split("=", 1)
            for item in raw_match.split(";")
            if "=" in item
        )
        source = parts.get("source")
        edge = parts.get("edge")
        if not source or not edge:
            return (None, None)
        if self._looks_like_entity_id(source):
            try:
                source = normalize_entity_id(source)
            except ValueError:
                return (None, None)
        try:
            return (source, EdgeType(edge))
        except ValueError:
            return (None, None)

    def _looks_like_entity_id(self, value: str) -> bool:
        return "/" not in value and "." in value

    def _accumulate(
        self,
        edge_refs: dict[tuple[str, str, EdgeType], set[ReferenceEvidence]],
        source: str,
        target: str,
        edge_type: EdgeType,
        ref: ReferenceEvidence,
    ) -> None:
        key = (source, target, edge_type)
        if key not in edge_refs:
            edge_refs[key] = set()
        edge_refs[key].add(ref)

    def _finalize_edges(self, edge_refs: dict[tuple[str, str, EdgeType], set[ReferenceEvidence]]) -> list[GraphEdge]:
        edges: list[GraphEdge] = []
        for (source, target, edge_type), refs in edge_refs.items():
            ordered = tuple(sorted(refs, key=lambda r: (r.entity_id, r.extraction_method, str(r.source_location.file_path))))
            best_tier = max((r.evidence_tier for r in ordered), key=lambda t: CONFIDENCE_SCORE[t])
            confidence = max(CONFIDENCE_SCORE[r.evidence_tier] for r in ordered)
            edges.append(
                GraphEdge(
                    source=source,
                    target=target,
                    edge_type=edge_type,
                    evidence_tier=best_tier,
                    confidence_score=confidence,
                    references=ordered,
                )
            )
        return sorted(edges, key=lambda e: (e.source, e.target, e.edge_type.value))
