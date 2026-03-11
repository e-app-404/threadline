"""Graph traversal and query helpers.

This module is the only location where networkx traversal should be used.
"""

from __future__ import annotations

from pathlib import Path

import networkx as nx

from threadline.graph.model import DependencyGraph, EntityNode
from threadline.util.normalization import normalize_entity_id


class GraphQueries:
    """Traversal adapter for DependencyGraph helper methods."""

    def entity_subgraph(self, graph: DependencyGraph):
        digraph = nx.DiGraph()
        for entity_id in graph.entity_nodes:
            digraph.add_node(entity_id)
        for edge in graph.edges:
            if edge.source in graph.entity_nodes and edge.target in graph.entity_nodes:
                digraph.add_edge(edge.source, edge.target, edge_type=edge.edge_type.value)
        return digraph

    def upstream_entities(self, graph: DependencyGraph, entity_id: str) -> list[str]:
        entity_id = normalize_entity_id(entity_id)
        digraph = self.entity_subgraph(graph)
        return sorted(nx.descendants(digraph, entity_id)) if entity_id in digraph else []

    def downstream_entities(self, graph: DependencyGraph, entity_id: str) -> list[str]:
        entity_id = normalize_entity_id(entity_id)
        digraph = self.entity_subgraph(graph)
        return sorted(nx.ancestors(digraph, entity_id)) if entity_id in digraph else []

    def defining_surfaces(self, graph: DependencyGraph, entity_id: str):
        entity_id = normalize_entity_id(entity_id)
        surfaces = []
        for edge in graph.edges:
            if edge.target == entity_id and edge.edge_type.value == "defines" and edge.source in graph.surface_nodes:
                surfaces.append(graph.surface_nodes[edge.source])
        return sorted(surfaces, key=lambda s: s.surface_id)

    def referencing_surfaces(self, graph: DependencyGraph, entity_id: str):
        entity_id = normalize_entity_id(entity_id)
        surfaces = []
        for edge in graph.edges:
            if edge.target == entity_id and edge.edge_type.value == "references" and edge.source in graph.surface_nodes:
                surfaces.append(graph.surface_nodes[edge.source])
        return sorted(surfaces, key=lambda s: s.surface_id)

    def file_impact(self, graph: DependencyGraph, entity_id: str):
        impacted: set[Path] = set()
        targets = self.downstream_entities(graph, entity_id)
        for target in targets:
            for surface in self.defining_surfaces(graph, target):
                if surface.file_path is not None:
                    impacted.add(surface.file_path)
            for surface in self.referencing_surfaces(graph, target):
                if surface.file_path is not None:
                    impacted.add(surface.file_path)
        return sorted(impacted)


def find_orphans(graph: DependencyGraph) -> list[EntityNode]:
    """Return entities referenced by edges that are not registered in registry."""
    referenced: set[str] = set()
    for edge in graph.edges:
        if edge.target in graph.entity_nodes:
            referenced.add(edge.target)
    orphans = [graph.entity_nodes[eid] for eid in sorted(referenced) if not graph.entity_nodes[eid].registered]
    return orphans


_queries = GraphQueries()


def _entity_subgraph(self: DependencyGraph):
    return _queries.entity_subgraph(self)


def _upstream_entities(self: DependencyGraph, entity_id: str) -> list[str]:
    return _queries.upstream_entities(self, entity_id)


def _downstream_entities(self: DependencyGraph, entity_id: str) -> list[str]:
    return _queries.downstream_entities(self, entity_id)


def _defining_surfaces(self: DependencyGraph, entity_id: str):
    return _queries.defining_surfaces(self, entity_id)


def _referencing_surfaces(self: DependencyGraph, entity_id: str):
    return _queries.referencing_surfaces(self, entity_id)


def _file_impact(self: DependencyGraph, entity_id: str):
    return _queries.file_impact(self, entity_id)


DependencyGraph.entity_subgraph = _entity_subgraph
DependencyGraph.upstream_entities = _upstream_entities
DependencyGraph.downstream_entities = _downstream_entities
DependencyGraph.defining_surfaces = _defining_surfaces
DependencyGraph.referencing_surfaces = _referencing_surfaces
DependencyGraph.file_impact = _file_impact
