# threadline

Static dependency graph auditor for Home Assistant configurations.

Threadline is a standalone Python CLI that reads Home Assistant YAML and entity registry data,
builds a static dependency graph, and reports dependency impact with provenance.

## Architecture

Full implementation specification: `20260310_README_v2.1.md`

## Important: Repository Boundary

threadline is developed and executed as a standalone tool, entirely outside the
Home Assistant runtime tree. Do not place this repository inside `/config`.

## Local Development Setup

    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -U pip
    python -m pip install -e ".[dev]"

## Typical Usage

    threadline --config-dir /Volumes/config scan
    threadline --config-dir /Volumes/config impact binary_sensor.withings_in_bed
    threadline --config-dir /Volumes/config orphans
    threadline --config-dir /Volumes/config diff
    threadline --config-dir /Volumes/config graph --format json

Or via module invocation:

    python -m threadline --config-dir /Volumes/config scan

CLI help checks:

    threadline --help
    python -m threadline --help

## Installation

    pip install -e ".[dev]"

## Output Formats

For `scan`, `impact`, `orphans`, and `diff`:

    --output-format terminal|json|csv

For `graph` export:

    --format json|dot

## Phase 1 Commands

- `scan`: build the graph and print/emit a summary (node counts, edge counts, tier distribution, orphan count)
- `impact ENTITY_ID`: show upstream/downstream dependency impact with evidence tier and provenance details
- `orphans`: list referenced entities that are unresolved in the registry
- `diff`: compare referenced entities vs registry entities
- `graph`: export the full dependency graph as JSON or Graphviz DOT

## Development

    pytest tests/test_yaml_loader.py -q
    pytest tests/test_golden_fixture.py -q
