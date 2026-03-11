"""Graphviz DOT exporter for DependencyGraph."""

from __future__ import annotations

from pathlib import Path

from threadline.graph.model import DependencyGraph


def export_dot(graph: DependencyGraph, output_path: Path | None = None) -> str:
    """Serialize graph to Graphviz DOT text."""
    def esc(value: str) -> str:
        return value.replace("\\", "\\\\").replace('"', '\\"')

    lines = ["digraph threadline {"]
    lines.append('  rankdir="LR";')

    for entity_id, node in sorted(graph.entity_nodes.items()):
        lines.append(
            f'  "{esc(entity_id)}" [shape=ellipse, label="{esc(entity_id)}", color="steelblue"];'
        )

    for surface_id, node in sorted(graph.surface_nodes.items()):
        lines.append(
            f'  "{esc(surface_id)}" [shape=box, label="{esc(surface_id)}", color="darkgreen"];'
        )

    for edge in graph.edges:
        lines.append(
            f'  "{esc(edge.source)}" -> "{esc(edge.target)}" [label="{esc(edge.edge_type.value)}"];'
        )

    lines.append("}")
    dot = "\n".join(lines)
    if output_path is not None:
        output_path.write_text(dot, encoding="utf-8")
    return dot
