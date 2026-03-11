"""CLI wiring tests for Phase 1 command pipeline."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

import pytest
from click.testing import CliRunner

pytest.importorskip("ruamel.yaml")
pytest.importorskip("networkx")

from threadline.cli import main

FIXTURE_ROOT = Path(__file__).parent / "fixtures" / "golden"


def test_scan_renders_summary() -> None:
    runner = CliRunner()
    result = runner.invoke(main, ["--config-dir", str(FIXTURE_ROOT), "scan"])

    assert result.exit_code == 0
    assert "Threadline Scan Summary" in result.output
    assert "Entity nodes" in result.output
    assert "Config surface nodes" in result.output


def test_scan_json_output_is_parseable() -> None:
    runner = CliRunner()
    result = runner.invoke(main, ["--config-dir", str(FIXTURE_ROOT), "--output-format", "json", "scan"])

    assert result.exit_code == 0
    payload = json.loads(result.output)
    assert "entity_nodes" in payload
    assert "edge_tiers" in payload


def test_scan_csv_output_has_header() -> None:
    runner = CliRunner()
    result = runner.invoke(main, ["--config-dir", str(FIXTURE_ROOT), "--output-format", "csv", "scan"])

    assert result.exit_code == 0
    header = result.output.splitlines()[0]
    assert header.startswith("config_dir,registry_path,files_scanned")


def test_graph_json_export_writes_file(tmp_path: Path) -> None:
    runner = CliRunner()
    output_path = tmp_path / "graph.json"
    result = runner.invoke(
        main,
        [
            "--config-dir",
            str(FIXTURE_ROOT),
            "graph",
            "--format",
            "json",
            "--output",
            str(output_path),
        ],
    )

    assert result.exit_code == 0
    assert output_path.exists()
    payload = json.loads(output_path.read_text(encoding="utf-8"))
    assert "entity_nodes" in payload
    assert "edges" in payload


def test_impact_invalid_entity_reports_clean_error() -> None:
    runner = CliRunner()
    result = runner.invoke(main, ["--config-dir", str(FIXTURE_ROOT), "impact", "Not.An.Entity"])

    assert result.exit_code != 0
    assert "Invalid entity ID" in result.output


def test_impact_json_output_is_parseable() -> None:
    runner = CliRunner()
    result = runner.invoke(
        main,
        [
            "--config-dir",
            str(FIXTURE_ROOT),
            "--output-format",
            "json",
            "impact",
            "sensor.evert_sleep_state",
        ],
    )

    assert result.exit_code == 0
    payload = json.loads(result.output)
    assert payload["entity_id"] == "sensor.evert_sleep_state"
    assert "upstream" in payload
    assert "downstream" in payload


def test_impact_terminal_output_includes_provenance_details() -> None:
    runner = CliRunner()
    result = runner.invoke(
        main,
        ["--config-dir", str(FIXTURE_ROOT), "impact", "sensor.evert_sleep_state"],
        env={"COLUMNS": "220"},
    )

    assert result.exit_code == 0
    assert "Upstream Relations" in result.output
    assert "Downstream Relations" in result.output
    assert "Tier" in result.output
    assert "Provenance" in result.output
    # Lock explicit file:line provenance shape in terminal rows.
    assert re.search(r"\bsleep_state\.yaml\s*:\s*\d+\b", result.output)
    assert "jinja_ast" in result.output


def test_impact_json_output_includes_relation_provenance_structure() -> None:
    runner = CliRunner()
    result = runner.invoke(
        main,
        [
            "--config-dir",
            str(FIXTURE_ROOT),
            "--output-format",
            "json",
            "impact",
            "sensor.evert_sleep_state",
        ],
    )

    assert result.exit_code == 0
    payload = json.loads(result.output)
    assert "upstream_relations" in payload
    assert "downstream_relations" in payload
    assert payload["upstream_relations"]
    relation = payload["upstream_relations"][0]
    assert {
        "relation_kind",
        "related_entity_id",
        "source_entity_id",
        "target_entity_id",
        "edge_type",
        "evidence_tier",
        "provenance",
    }.issubset(relation.keys())
    assert relation["evidence_tier"] in {"A", "B", "C", "D"}
    assert relation["provenance"]
    provenance = relation["provenance"][0]
    assert {
        "file_path",
        "line",
        "column",
        "context_type",
        "extraction_method",
        "evidence_tier",
    }.issubset(provenance.keys())
    assert provenance["file_path"].endswith(".yaml")
    assert isinstance(provenance["line"], int)
    assert provenance["evidence_tier"] in {"A", "B", "C", "D"}


def test_impact_json_relations_expose_tiers_across_sets() -> None:
    runner = CliRunner()
    result = runner.invoke(
        main,
        [
            "--config-dir",
            str(FIXTURE_ROOT),
            "--output-format",
            "json",
            "impact",
            "sensor.evert_sleep_state",
        ],
    )

    assert result.exit_code == 0
    payload = json.loads(result.output)
    relations = payload["upstream_relations"] + payload["downstream_relations"]
    assert relations
    assert all(relation.get("evidence_tier") in {"A", "B", "C", "D"} for relation in relations)


def test_impact_csv_output_includes_provenance_columns_and_data() -> None:
    runner = CliRunner()
    result = runner.invoke(
        main,
        [
            "--config-dir",
            str(FIXTURE_ROOT),
            "--output-format",
            "csv",
            "impact",
            "sensor.evert_sleep_state",
        ],
    )

    assert result.exit_code == 0
    rows = list(csv.DictReader(result.output.splitlines()))
    assert rows
    first = rows[0]
    assert {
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
    }.issubset(first.keys())

    assert all(row["target_entity_id"] == "sensor.evert_sleep_state" for row in rows)
    assert all(row["relation_kind"] in {"upstream", "downstream"} for row in rows)
    assert all(row["evidence_tier"] in {"A", "B", "C", "D"} for row in rows)

    # Lock file:line provenance structure in CSV rows.
    rows_with_line = [row for row in rows if row["provenance_line"]]
    assert rows_with_line
    assert any(row["provenance_file"].endswith(".yaml") for row in rows_with_line)
    assert all(line.isdigit() for line in (row["provenance_line"] for row in rows_with_line))


def test_orphans_csv_output_has_expected_columns() -> None:
    runner = CliRunner()
    result = runner.invoke(main, ["--config-dir", str(FIXTURE_ROOT), "--output-format", "csv", "orphans"])

    assert result.exit_code == 0
    header = result.output.splitlines()[0]
    assert header == "entity_id,source_file,line,column,context_type,extraction_method,evidence_tier"


def test_diff_json_output_is_parseable() -> None:
    runner = CliRunner()
    result = runner.invoke(main, ["--config-dir", str(FIXTURE_ROOT), "--output-format", "json", "diff"])

    assert result.exit_code == 0
    payload = json.loads(result.output)
    assert "referenced_but_unregistered" in payload
    assert "registered_but_unreferenced" in payload
    assert "counts" in payload
