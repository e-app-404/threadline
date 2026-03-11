---
applyTo: "threadline/loader/*.py,threadline/extractor/*.py,threadline/util/normalization.py"
---

# Threadline Loader & Extractor Implementation Rules

## YAML Loader

Use `ruamel.yaml` (round-trip mode) exclusively. PyYAML is not a dependency and must never be imported.

### Include Resolution

- `!include` — inline a single YAML file
- `!include_dir_merge_list` — load all `.yaml` files in directory sorted alphabetically, merge as list
- `!include_dir_merge_named` — sorted alphabetical, merge as dict, filename stem = key, last-wins on duplicates
- `!include_dir_named` — same as merge_named but strict: raise on duplicate keys
- `!include_dir_list` — one item per file in sorted order

Directory includes must use **deterministic filesystem alphabetical ordering**.

Child includes resolve fully before parent merge. Parent merge rules apply on fully-resolved child payloads.

### Source Provenance

Every parsed node must retain attributable source file and line context from `ruamel.yaml` node metadata (`.lc.line`, `.lc.col` on `CommentedMap`/`CommentedSeq`). Scalars inherit line from their parent container.

All `ruamel.yaml`-specific types must be contained within `yaml_loader.py`. Downstream modules receive `LoadedDocument` objects.

### Placeholders

- `!secret key` → placeholder string `__SECRET_key__` (never attempt to resolve)
- `!env_var` → placeholder (never attempt to resolve)

Placeholder handling must be deterministic and must not raise.

## Extraction Pipeline

Three passes, in order:

### Pass 1: YAML Key Extraction (`yaml_keys.py`)

Extract entity references from structural HA keys: `trigger.entity_id`, `condition.entity_id`, `service.target.entity_id`, group `entities` lists, helper definitions.

Output: tier A evidence.

### Pass 2: Jinja AST Walk (`jinja_ast.py`)

Parse template strings with `jinja2.Environment.parse()` and walk the AST. This is the **authoritative** extraction pass for template references.

Supported patterns:

- `states('entity_id')` — Call node, first arg Const
- `is_state('entity_id', ...)` — Call node, first arg Const
- `state_attr('entity_id', ...)` — Call node, first arg Const
- `is_state_attr('entity_id', ...)` — Call node, first arg Const
- `states.domain.object_id.*` — Getattr chain from `states`
- `expand('entity_id')` — Call node, first arg Const

When function arguments are statically-resolvable literal strings, produce tier A evidence. Dynamic arguments (concatenation, variables) fall through to regex.

### Pass 3: Regex Fallback (`jinja_regex.py`)

Sweep YAML string values for entity_id patterns not already captured by passes 1–2.

Output: tier C evidence. Must be **deduplicated** against AST and YAML key results — same `(entity_id, source_file)` already captured = skip.

**Precision over recall.** The regex must be conservative. False positives (e.g., `delta.days`, `datetime.timedelta`) are worse than missed references in Phase 1. Prefer quoted entity-id matching patterns. Skip matches inside YAML comments.

## Normalization (`normalization.py`)

Entity IDs must be normalized at every system boundary: extraction, provenance parsing, registry loading, CLI input validation.

Rules:

- lowercase
- strip whitespace
- enforce `domain.object_id` format

The normalizer **must accept** real-world HA entity ID patterns:

- numeric-leading object IDs: `sensor.0x7c31fafffef21715_battery`
- MAC-style: `device_tracker.00_24_e4_89_bb_ce`
- UUID-derived automation IDs: converted to `automation.<slugified_id>`

The registry loader must not hard-fail on individual normalization mismatches. Log warnings for unprocessable entries and continue loading the remaining registry.

## General Rules

- Do not overfit to the golden fixture. Real configs are larger and messier.
- New extractor support must come with focused regression tests in `tests/test_real_config_hardening.py`.
- Extraction is static-analysis-only. Do not query HA runtime, APIs, or the recorder database.
- Template branches guarded by availability checks (`unknown`, `unavailable`) still contain entity references — do not skip them.
- `CALLS_SERVICE` edges require an explicit `entity_id` target. Domain services with no entity target produce no edge.

## Artifact Placement

- Keep scratch extraction work in `/tmp` (temporary scripts, temporary exports, one-off command captures).
- Write retained extraction audit artifacts to `threadline/artifacts/extraction/` unless explicitly told otherwise.
