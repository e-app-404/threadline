"""Rich terminal renderers for threadline CLI output."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.table import Table
from rich.tree import Tree

from threadline.graph.model import EdgeType
from threadline.graph.model import DependencyGraph
from threadline.graph.queries import find_orphans


_CONSOLE = Console()


def render_scan_summary(graph: DependencyGraph) -> None:
    """Render compact scan summary."""
    tier_counts = defaultdict(int)
    type_counts = defaultdict(int)
    for edge in graph.edges:
        tier_counts[edge.evidence_tier.value] += 1
        type_counts[edge.edge_type.value] += 1

    table = Table(title="Threadline Scan Summary")
    table.add_column("Metric")
    table.add_column("Value", justify="right")

    table.add_row("Config dir", str(graph.scan_metadata.get("config_dir", "")))
    table.add_row("Files scanned", str(graph.scan_metadata.get("loaded_document_count", 0)))
    table.add_row("Entity nodes", str(len(graph.entity_nodes)))
    table.add_row("Config surface nodes", str(len(graph.surface_nodes)))
    table.add_row("Edges", str(len(graph.edges)))
    table.add_row(
        "Edge tiers",
        f"A={tier_counts.get('A', 0)} B={tier_counts.get('B', 0)} "
        f"C={tier_counts.get('C', 0)} D={tier_counts.get('D', 0)}",
    )
    table.add_row(
        "Edge types",
        ", ".join(f"{k}={v}" for k, v in sorted(type_counts.items())) or "(none)",
    )
    table.add_row("Orphans", str(len(find_orphans(graph))))
    _CONSOLE.print(table)


def _compact_provenance(relation: dict[str, Any], max_items: int = 3) -> str:
    records = relation.get("provenance", [])
    if not records:
        return "-"

    formatted: list[str] = []
    for record in records[:max_items]:
        file_path = str(record.get("file_path") or "-")
        file_name = Path(file_path).name if file_path != "-" else "-"
        line = record.get("line")
        line_text = str(line) if line is not None else "-"
        method = str(record.get("extraction_method") or "-")
        formatted.append(f"{file_name}:{line_text} ({file_path}) ({method})")

    if len(records) > max_items:
        formatted.append(f"+{len(records) - max_items} more")
    return "\n".join(formatted)


def _render_relation_table(title: str, relations: list[dict[str, Any]]) -> None:
    table = Table(title=title)
    table.add_column("Related Entity")
    table.add_column("Relation", overflow="fold")
    table.add_column("Edge")
    table.add_column("Tier", justify="center")
    table.add_column("Provenance", overflow="fold")

    if not relations:
        table.add_row("(none)", "-", "-", "-", "-")
        _CONSOLE.print(table)
        return

    for relation in relations:
        table.add_row(
            str(relation.get("related_entity_id") or "-"),
            f"{relation.get('source_entity_id', '-')} -> {relation.get('target_entity_id', '-')}",
            str(relation.get("edge_type") or "-"),
            str(relation.get("evidence_tier") or "-"),
            _compact_provenance(relation),
        )

    _CONSOLE.print(table)


def render_impact(
    _graph: DependencyGraph,
    entity_id: str,
    upstream: list[str],
    downstream: list[str],
    impacted_files: list[str],
    upstream_relations: list[dict[str, Any]],
    downstream_relations: list[dict[str, Any]],
) -> None:
    """Render upstream/downstream impact view with relation provenance."""

    _CONSOLE.print(f"Target entity: {entity_id}")
    _CONSOLE.print(f"Upstream count: {len(upstream)}  Downstream count: {len(downstream)}  File impact: {len(impacted_files)}")

    upstream_table = Table(title="Upstream Entities")
    upstream_table.add_column("Entity ID")
    for item in upstream:
        upstream_table.add_row(item)
    if not upstream:
        upstream_table.add_row("(none)")
    _CONSOLE.print(upstream_table)

    downstream_table = Table(title="Downstream Entities")
    downstream_table.add_column("Entity ID")
    for item in downstream:
        downstream_table.add_row(item)
    if not downstream:
        downstream_table.add_row("(none)")
    _CONSOLE.print(downstream_table)

    _render_relation_table("Upstream Relations", upstream_relations)
    _render_relation_table("Downstream Relations", downstream_relations)

    files_table = Table(title="Impacted Config Surfaces")
    files_table.add_column("Path")
    for path in impacted_files:
        files_table.add_row(str(path))
    if not impacted_files:
        files_table.add_row("(none)")
    _CONSOLE.print(files_table)


def render_orphans(graph: DependencyGraph, orphan_records: list[dict[str, Any]] | None = None) -> None:
    """Render orphan reference report grouped by source file."""
    records = orphan_records if orphan_records is not None else []
    if orphan_records is None:
        orphan_ids = {node.entity_id for node in find_orphans(graph)}
        grouped_records: list[dict[str, Any]] = []
        for edge in graph.edges:
            if edge.edge_type in {EdgeType.DEFINES, EdgeType.CONTAINS_ENTITY, EdgeType.DEFINED_IN}:
                continue
            if edge.target not in orphan_ids:
                continue
            for ref in edge.references:
                grouped_records.append(
                    {
                        "entity_id": edge.target,
                        "source_file": str(ref.source_location.file_path),
                        "line": ref.source_location.line,
                        "column": ref.source_location.column,
                        "evidence_tier": ref.evidence_tier.value,
                    }
                )
        records = grouped_records

    if not records:
        _CONSOLE.print("No orphan references found.")
        return

    limit = 50
    shown = records[:limit]
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in shown:
        grouped[str(record.get("source_file", "(unknown)"))].append(record)

    tree = Tree(f"Orphan References ({len(records)} total)")
    for source_file in sorted(grouped):
        branch = tree.add(source_file)
        table = Table(show_header=True, header_style="bold", box=None)
        table.add_column("Entity ID")
        table.add_column("Line", justify="right")
        table.add_column("Tier", justify="center")
        rows = sorted(
            grouped[source_file],
            key=lambda item: (str(item.get("entity_id")), item.get("line") or 0),
        )
        for row in rows:
            table.add_row(
                str(row.get("entity_id")),
                str(row.get("line") if row.get("line") is not None else "-"),
                str(row.get("evidence_tier") or "-"),
            )
        branch.add(table)

    _CONSOLE.print(tree)
    if len(records) > limit:
        _CONSOLE.print(
            f"Showing first {limit} orphan references of {len(records)}. "
            "Use --output-format json for complete results."
        )


def render_diff(
    graph: DependencyGraph,
    referenced_but_unregistered: list[str],
    registered_but_unreferenced: list[str],
) -> None:
    """Render registry-vs-config diff report."""
    left = Table(title=f"Referenced but not registered ({len(referenced_but_unregistered)})")
    left.add_column("Entity ID")
    for entity_id in referenced_but_unregistered:
        left.add_row(entity_id)
    if not referenced_but_unregistered:
        left.add_row("(none)")

    domain_counts: dict[str, int] = defaultdict(int)
    for entity_id in registered_but_unreferenced:
        domain = entity_id.split(".", 1)[0] if "." in entity_id else "unknown"
        domain_counts[domain] += 1

    right = Table(title=f"Registered but not referenced ({len(registered_but_unreferenced)})")
    right.add_column("Domain")
    right.add_column("Count", justify="right")
    for domain, count in sorted(domain_counts.items(), key=lambda kv: (-kv[1], kv[0])):
        right.add_row(domain, str(count))
    if not domain_counts:
        right.add_row("(none)", "0")

    _CONSOLE.print(left)
    _CONSOLE.print(right)
    _CONSOLE.print("Use --output-format json for complete entity lists.")
