---
applyTo: "threadline/cli.py,threadline/output/*.py"
---

# Threadline CLI & Output Layer Rules

## CLI Surface — Phase 1 Only

The Phase 1 CLI commands are: `scan`, `impact`, `orphans`, `diff`, `graph`.

Do not add `provenance` (Phase 2), `health` (Phase 3), or `report` (Phase 4) commands.

## Global Options

Per the frozen spec (Section 3.1), the CLI must support:

| Option | Default | Values |
|---|---|---|
| `--config-dir PATH` | `.` | Path to HA config root |
| `--registry PATH` | `<config-dir>/.storage/core.entity_registry` | Override registry location |
| `--output-format` | `terminal` | `terminal`, `json`, `csv` |
| `--verbose, -v` | off | Increase detail |
| `--quiet, -q` | off | Suppress non-essential output |

The `graph` command has its own `--format json|dot` flag — this is separate from `--output-format`.

## CLI Architecture

- CLI commands must call the real core pipeline (loader → extractor → builder → queries). Do not duplicate graph construction logic in `cli.py`.
- The `click` group must support both `threadline` and `python -m threadline` entry points.
- Error handling should produce clean, user-facing messages. Do not dump raw tracebacks in normal operation (tracebacks are OK with `--verbose`).

## Terminal Output (`terminal.py`)

Use the `rich` library. Design for real-config scale (1600+ entities, 100+ edges).

### `scan` output

- Concise summary panel: files scanned, entity nodes, surface nodes, edge count, tier breakdown, orphan count.
- Target: under 15 lines of terminal output.

### `impact` output

- Rich tree showing upstream and downstream chains with evidence tier badges and file:line locations.
- Include a file impact section listing affected config files.

### `orphans` output

- Group by source file using Rich tree or section headers.
- Within each group: entity_id, line number (if available), evidence tier.
- If more than 50 orphans, truncate with a count and suggest `--output-format json` for the full list.

### `diff` output

- "Referenced but unregistered" list in full (this is always small and high-signal).
- "Registered but unreferenced" as **count + domain breakdown table only** — do not print every entity. A real config will have 1000+ unreferenced entities.
- Include a note: "Use --output-format json for complete entity lists."

## JSON Output

When `--output-format json` is active, commands emit a JSON object to stdout. The JSON must be valid and parseable by `json.loads()`. No Rich formatting, no ANSI codes, no progress bars when outputting JSON.

## DOT Output

`graph --format dot` must produce valid Graphviz DOT syntax on stdout (or to file with `-o`). Node IDs must be quoted. Edge labels should include edge type.

## General Rules

- No hidden side effects from CLI commands.
- Do not write to `/Volumes/config` or any config directory.
- Export files only go where the user specifies with `-o` or to stdout.
- `--quiet` suppresses progress indicators and informational messages but not errors.

## Artifact Placement

- Keep temporary captures and scratch output in `/tmp`.
- Store retained CLI/output audit artifacts and reports in-repo under `threadline/artifacts/real-config/` or `threadline/artifacts/audits/` unless explicitly told otherwise.
