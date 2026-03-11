"""Command-line interface for threadline."""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from io import StringIO
from pathlib import Path
from typing import Literal, NamedTuple, cast

import click

from threadline.config import ScanConfig
from threadline.extractor.entity_ref import extract_references
from threadline.graph.builder import GraphBuilder, GraphBuilderError
from threadline.graph.model import DependencyGraph, EdgeType
from threadline.loader.registry_loader import RegistryLoader, RegistryLoaderError
from threadline.loader.yaml_loader import YAMLLoader, YAMLLoaderError
from threadline.output.dot_export import export_dot
from threadline.output.json_export import export_json
from threadline.output.terminal import render_diff, render_impact, render_orphans, render_scan_summary
from threadline.util.normalization import normalize_entity_id


class BuildResult(NamedTuple):
    graph: DependencyGraph
    config_dir: Path
    registry_path: Path


@click.group()
@click.option(
    "--config-dir",
    default=".",
    show_default=True,
    help="Path to Home Assistant config root.",
)
@click.option(
    "--registry",
    default=None,
    help=(
        "Override path to core.entity_registry. "
        "Defaults to <config-dir>/.storage/core.entity_registry"
    ),
)
@click.option("--verbose", "-v", is_flag=True, default=False)
@click.option("--quiet", "-q", is_flag=True, default=False)
@click.option(
    "--output-format",
    "output_format",
    type=click.Choice(["terminal", "json", "csv"]),
    default="terminal",
    show_default=True,
    help="Output format for scan/impact/orphans/diff commands.",
)
@click.pass_context
def main(
    ctx: click.Context,
    config_dir: str,
    registry: str | None,
    verbose: bool,
    quiet: bool,
    output_format: str,
) -> None:
    """Threadline CLI entrypoint."""
    registry_path = Path(registry) if registry else None
    ctx.obj = ScanConfig(
        config_dir=Path(config_dir),
        registry_path=registry_path,
        verbose=verbose,
        quiet=quiet,
        output_format=cast(Literal["terminal", "json", "csv"], output_format),
    )


def _emit_json(payload: dict) -> None:
    click.echo(json.dumps(payload, indent=2, sort_keys=True))


def _emit_csv(headers: list[str], rows: list[list[str]]) -> None:
    buffer = StringIO()
    writer = csv.writer(buffer)
    writer.writerow(headers)
    writer.writerows(rows)
    click.echo(buffer.getvalue().rstrip("\n"))


def _orphan_records(graph: DependencyGraph) -> list[dict]:
    orphan_ids = {node.entity_id for node in graph.entity_nodes.values() if not node.registered}
    records: list[dict] = []
    seen: set[tuple[str, str, int | None, int | None, str, str, str]] = set()
    for edge in graph.edges:
        if edge.edge_type in {EdgeType.DEFINES, EdgeType.CONTAINS_ENTITY, EdgeType.DEFINED_IN}:
            continue
        if edge.target not in orphan_ids:
            continue
        for ref in edge.references:
            key = (
                edge.target,
                str(ref.source_location.file_path),
                ref.source_location.line,
                ref.source_location.column,
                ref.source_location.context_type,
                ref.extraction_method,
                ref.evidence_tier.value,
            )
            if key in seen:
                continue
            seen.add(key)
            records.append(
                {
                    "entity_id": edge.target,
                    "source_file": str(ref.source_location.file_path),
                    "line": ref.source_location.line,
                    "column": ref.source_location.column,
                    "context_type": ref.source_location.context_type,
                    "extraction_method": ref.extraction_method,
                    "evidence_tier": ref.evidence_tier.value,
                }
            )
    records.sort(key=lambda item: (item["source_file"], item["entity_id"], item["line"] or 0, item["column"] or 0))
    return records


def _scan_summary_payload(graph: DependencyGraph, config_dir: Path, registry_path: Path) -> dict:
    tier_counts: dict[str, int] = defaultdict(int)
    type_counts: dict[str, int] = defaultdict(int)
    for edge in graph.edges:
        tier_counts[edge.evidence_tier.value] += 1
        type_counts[edge.edge_type.value] += 1

    orphan_count = sum(1 for node in graph.entity_nodes.values() if not node.registered)
    return {
        "config_dir": str(config_dir),
        "registry_path": str(registry_path),
        "files_scanned": graph.scan_metadata.get("loaded_document_count", 0),
        "entity_nodes": len(graph.entity_nodes),
        "config_surface_nodes": len(graph.surface_nodes),
        "edges": len(graph.edges),
        "orphans": orphan_count,
        "edge_tiers": {
            "A": tier_counts.get("A", 0),
            "B": tier_counts.get("B", 0),
            "C": tier_counts.get("C", 0),
            "D": tier_counts.get("D", 0),
        },
        "edge_types": dict(sorted(type_counts.items())),
    }


def _is_entity_to_entity_edge(graph: DependencyGraph, edge_source: str, edge_target: str, edge_type: EdgeType) -> bool:
    if edge_type not in {
        EdgeType.READS_STATE,
        EdgeType.TRIGGERS_ON,
        EdgeType.CALLS_SERVICE,
        EdgeType.MEMBER_OF,
    }:
        return False
    return edge_source in graph.entity_nodes and edge_target in graph.entity_nodes


def _impact_relations(graph: DependencyGraph, entity_id: str) -> tuple[list[dict], list[dict]]:
    upstream_set = set(graph.upstream_entities(entity_id))
    downstream_set = set(graph.downstream_entities(entity_id))

    upstream_scope = upstream_set | {entity_id}
    downstream_scope = downstream_set | {entity_id}

    upstream_relations: list[dict] = []
    downstream_relations: list[dict] = []

    for edge in graph.edges:
        if not _is_entity_to_entity_edge(graph, edge.source, edge.target, edge.edge_type):
            continue

        provenance = [
            {
                "file_path": str(ref.source_location.file_path),
                "line": ref.source_location.line,
                "column": ref.source_location.column,
                "context_type": ref.source_location.context_type,
                "extraction_method": ref.extraction_method,
                "evidence_tier": ref.evidence_tier.value,
            }
            for ref in edge.references
        ]

        if edge.source in upstream_scope and edge.target in upstream_scope and (edge.source in upstream_set or edge.target in upstream_set):
            upstream_relations.append(
                {
                    "relation_kind": "upstream",
                    "related_entity_id": edge.target,
                    "source_entity_id": edge.source,
                    "target_entity_id": edge.target,
                    "edge_type": edge.edge_type.value,
                    "evidence_tier": edge.evidence_tier.value,
                    "provenance": provenance,
                }
            )

        if edge.source in downstream_scope and edge.target in downstream_scope and (
            edge.source in downstream_set or edge.target in downstream_set
        ):
            downstream_relations.append(
                {
                    "relation_kind": "downstream",
                    "related_entity_id": edge.source,
                    "source_entity_id": edge.source,
                    "target_entity_id": edge.target,
                    "edge_type": edge.edge_type.value,
                    "evidence_tier": edge.evidence_tier.value,
                    "provenance": provenance,
                }
            )

    upstream_relations.sort(
        key=lambda item: (
            item["related_entity_id"],
            item["source_entity_id"],
            item["target_entity_id"],
            item["edge_type"],
        )
    )
    downstream_relations.sort(
        key=lambda item: (
            item["related_entity_id"],
            item["source_entity_id"],
            item["target_entity_id"],
            item["edge_type"],
        )
    )

    return upstream_relations, downstream_relations


def _build_graph_from_scan_config(scan_config: ScanConfig) -> BuildResult:
    config_dir = scan_config.resolved_config_dir()
    registry_path = scan_config.resolved_registry_path()

    if not config_dir.exists() or not config_dir.is_dir():
        raise click.ClickException(f"Config directory not found: {config_dir}")
    if not registry_path.exists() or not registry_path.is_file():
        raise click.ClickException(f"Registry file not found: {registry_path}")

    try:
        documents = YAMLLoader().load(config_dir)
        registry_entities = RegistryLoader().load(registry_path)
    except (YAMLLoaderError, RegistryLoaderError) as exc:
        raise click.ClickException(str(exc)) from exc

    references = []
    for document in documents:
        if document.source_file.name == "configuration.yaml":
            continue
        references.extend(extract_references(document.parsed, document.source_file))

    try:
        graph = GraphBuilder(
            config_dir=config_dir,
            loaded_documents=documents,
            registry_entities=registry_entities,
            references=references,
        ).build()
    except (GraphBuilderError, ValueError) as exc:
        raise click.ClickException(f"Failed to build dependency graph: {exc}") from exc

    return BuildResult(graph=graph, config_dir=config_dir, registry_path=registry_path)


def _referenced_entity_targets(graph: DependencyGraph) -> set[str]:
    entity_edge_types = {
        EdgeType.READS_STATE,
        EdgeType.TRIGGERS_ON,
        EdgeType.CALLS_SERVICE,
        EdgeType.MEMBER_OF,
    }
    return {
        edge.target
        for edge in graph.edges
        if edge.edge_type in entity_edge_types
        and edge.source in graph.entity_nodes
        and edge.target in graph.entity_nodes
    }


@main.command()
@click.pass_context
def scan(ctx: click.Context) -> None:
    """Scan config directory and print summary."""
    result = _build_graph_from_scan_config(ctx.obj)
    if ctx.obj.output_format == "terminal":
        render_scan_summary(result.graph)
        return

    payload = _scan_summary_payload(result.graph, result.config_dir, result.registry_path)
    if ctx.obj.output_format == "json":
        _emit_json(payload)
        return

    _emit_csv(
        [
            "config_dir",
            "registry_path",
            "files_scanned",
            "entity_nodes",
            "config_surface_nodes",
            "edges",
            "orphans",
            "tier_A",
            "tier_B",
            "tier_C",
            "tier_D",
        ],
        [
            [
                payload["config_dir"],
                payload["registry_path"],
                str(payload["files_scanned"]),
                str(payload["entity_nodes"]),
                str(payload["config_surface_nodes"]),
                str(payload["edges"]),
                str(payload["orphans"]),
                str(payload["edge_tiers"]["A"]),
                str(payload["edge_tiers"]["B"]),
                str(payload["edge_tiers"]["C"]),
                str(payload["edge_tiers"]["D"]),
            ]
        ],
    )


@main.command()
@click.argument("entity_id")
@click.pass_context
def impact(ctx: click.Context, entity_id: str) -> None:
    """Show upstream and downstream impact for ENTITY_ID."""
    try:
        normalized = normalize_entity_id(entity_id)
    except ValueError as exc:
        raise click.ClickException(f"Invalid entity ID: {entity_id}. {exc}") from exc

    result = _build_graph_from_scan_config(ctx.obj)
    if normalized not in result.graph.entity_nodes:
        raise click.ClickException(f"Entity not found in graph: {normalized}")

    upstream = result.graph.upstream_entities(normalized)
    downstream = result.graph.downstream_entities(normalized)
    impacted_files = [str(path) for path in result.graph.file_impact(normalized)]
    upstream_relations, downstream_relations = _impact_relations(result.graph, normalized)

    if ctx.obj.output_format == "terminal":
        render_impact(
            result.graph,
            normalized,
            upstream,
            downstream,
            impacted_files,
            upstream_relations,
            downstream_relations,
        )
        return

    payload = {
        "entity_id": normalized,
        "upstream": upstream,
        "downstream": downstream,
        "upstream_relations": upstream_relations,
        "downstream_relations": downstream_relations,
        "impacted_files": impacted_files,
    }
    if ctx.obj.output_format == "json":
        _emit_json(payload)
        return

    rows: list[list[str]] = []
    for relation in upstream_relations + downstream_relations:
        provenance = relation.get("provenance", [])
        if not provenance:
            provenance = [
                {
                    "file_path": "",
                    "line": None,
                    "column": None,
                    "context_type": "",
                    "extraction_method": "",
                }
            ]
        for record in provenance:
            rows.append(
                [
                    normalized,
                    str(relation["relation_kind"]),
                    str(relation["related_entity_id"]),
                    str(relation["source_entity_id"]),
                    str(relation["target_entity_id"]),
                    str(relation["edge_type"]),
                    str(relation["evidence_tier"]),
                    str(record.get("file_path") or ""),
                    str(record.get("line") if record.get("line") is not None else ""),
                    str(record.get("column") if record.get("column") is not None else ""),
                    str(record.get("context_type") or ""),
                    str(record.get("extraction_method") or ""),
                ]
            )

    _emit_csv(
        [
            "target_entity_id",
            "relation_kind",
            "related_entity_id",
            "source_entity_id",
            "target_entity_endpoint",
            "edge_type",
            "evidence_tier",
            "provenance_file",
            "provenance_line",
            "provenance_column",
            "provenance_context_type",
            "extraction_method",
        ],
        rows,
    )


@main.command()
@click.pass_context
def orphans(ctx: click.Context) -> None:
    """List entity references that cannot be resolved in the registry."""
    result = _build_graph_from_scan_config(ctx.obj)
    records = _orphan_records(result.graph)

    if ctx.obj.output_format == "terminal":
        render_orphans(result.graph, records)
        return

    payload = {
        "total": len(records),
        "orphans": records,
    }
    if ctx.obj.output_format == "json":
        _emit_json(payload)
        return

    _emit_csv(
        ["entity_id", "source_file", "line", "column", "context_type", "extraction_method", "evidence_tier"],
        [
            [
                str(row["entity_id"]),
                str(row["source_file"]),
                str(row["line"] if row["line"] is not None else ""),
                str(row["column"] if row["column"] is not None else ""),
                str(row["context_type"]),
                str(row["extraction_method"]),
                str(row["evidence_tier"]),
            ]
            for row in records
        ],
    )


@main.command()
@click.pass_context
def diff(ctx: click.Context) -> None:
    """Report registry vs config delta.

    Shows:
      - Entities referenced in config but absent from registry (phantom references)
      - Entities present in registry but never referenced in config (unreferenced entities)
    """
    result = _build_graph_from_scan_config(ctx.obj)
    referenced_targets = _referenced_entity_targets(result.graph)

    referenced_but_unregistered = sorted(
        entity_id
        for entity_id in referenced_targets
        if entity_id in result.graph.entity_nodes and not result.graph.entity_nodes[entity_id].registered
    )
    registered_entities = sorted(
        entity_id for entity_id, node in result.graph.entity_nodes.items() if node.registered
    )
    registered_but_unreferenced = sorted(set(registered_entities) - set(referenced_targets))

    if ctx.obj.output_format == "terminal":
        render_diff(result.graph, referenced_but_unregistered, registered_but_unreferenced)
        return

    payload = {
        "referenced_but_unregistered": referenced_but_unregistered,
        "registered_but_unreferenced": registered_but_unreferenced,
        "counts": {
            "referenced_but_unregistered": len(referenced_but_unregistered),
            "registered_but_unreferenced": len(registered_but_unreferenced),
        },
    }
    if ctx.obj.output_format == "json":
        _emit_json(payload)
        return

    rows = [["referenced_but_unregistered", entity_id] for entity_id in referenced_but_unregistered]
    rows.extend([["registered_but_unreferenced", entity_id] for entity_id in registered_but_unreferenced])
    _emit_csv(["category", "entity_id"], rows)


@main.command("graph")
@click.option(
    "--format",
    "fmt",
    type=click.Choice(["json", "dot"]),
    default="json",
    show_default=True,
)
@click.option("--output", "-o", default=None, help="Output file path. Defaults to stdout.")
@click.pass_context
def graph_export(ctx: click.Context, fmt: str, output: str | None) -> None:
    """Export the full dependency graph."""
    result = _build_graph_from_scan_config(ctx.obj)
    output_path = Path(output).expanduser().resolve() if output else None

    if fmt == "json":
        text = export_json(result.graph, output_path)
    else:
        text = export_dot(result.graph, output_path)

    if output_path is None:
        click.echo(text)
        return

    click.echo(f"Wrote {fmt} graph to {output_path}", err=True)
