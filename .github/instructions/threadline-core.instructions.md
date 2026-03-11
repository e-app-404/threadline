---
applyTo: "threadline/**/*.py,tests/**/*.py"
---

# Threadline Core Architectural Guardrails

## Authoritative Specification

The frozen architecture spec is `20260310_README_v2.1.md` at the repository root.
All implementation decisions must conform to this document. When in doubt, read the spec — do not guess.

## Phase Scope

You are working in **Phase 1 (MVP)**. Do not implement, scaffold, or wire Phase 2/3/4 work unless the user explicitly requests it.

Phase boundaries:

- Phase 1: core graph extraction, validation, CLI (`scan`, `impact`, `orphans`, `diff`, `graph`)
- Phase 2: provenance validation (`threadline provenance`, `graph/validator.py`)
- Phase 3: runtime health annotation (`threadline health`, `runtime/`, `loader/recorder_loader.py`)
- Phase 4: HTML reporting (`threadline report`, `output/html_report.py`)

Provenance *parsing* (read-only, `extractor/provenance.py`) is Phase 1. Provenance *validation* is Phase 2.

## Graph Model — Two Node Families

The graph uses exactly two node families. Do not introduce new node types or pseudo-nodes.

- `EntityNode` — represents an HA entity with an `entity_id`
- `ConfigSurfaceNode` — represents a YAML file or logical config block

Required `EntityNode` fields: `node_type`, `entity_id`, `domain`, `platform`, `friendly_name`, `registered`, `disabled_by`, `area_id`, `declared_upstreams`, `declared_downstreams`, `runtime_state`, `last_seen`.

Required `ConfigSurfaceNode` fields: `node_type`, `surface_id`, `surface_type`, `file_path`, `defines_entities`.

ConfigSurface `surface_id` must equal the relative path from config root for file-backed surfaces.

## Edge Taxonomy — Frozen

The edge taxonomy is closed. Do not add new `EdgeType` values.

Entity → Entity:

- `READS_STATE` — template reads another entity's state
- `TRIGGERS_ON` — automation triggers on entity state change
- `CALLS_SERVICE` — automation/script calls service targeting entity
- `MEMBER_OF` — entity is member of a group

ConfigSurface → Entity:

- `DEFINES` — surface defines/creates the entity
- `CONTAINS_ENTITY` — surface structurally contains the entity
- `REFERENCES` — surface references entity (catch-all)

Entity → ConfigSurface:

- `DEFINED_IN` — inverse of DEFINES

## Evidence Tiers — Frozen

- A = structural or Jinja AST extracted (confidence 1.00)
- B = declared provenance metadata (confidence 0.85)
- C = regex fallback (confidence 0.60)
- D = runtime-only annotation (confidence 0.40)

Confidence score is the maximum tier score among all evidence records for an edge. It never overrides the tier classification.

## Edge Merge Policy

Edges collide on `(source, target, edge_type)`. When merging:

1. Combine all `ReferenceEvidence` records into a unified tuple
2. Deduplicate identical evidence
3. Preserve every `extraction_method` and `source_location`
4. Final `evidence_tier` = highest tier present
5. Final `confidence_score` = max score present

## Entity ID Normalization

All entity IDs must be normalized before entering the graph: lowercase, stripped whitespace, canonical `domain.object_id` format. Normalization occurs during extraction, provenance parsing, and registry loading. The graph must never store mixed-case entity IDs.

Real HA configs include entity IDs with numeric-leading object IDs (e.g., `sensor.0x7c31fafffef21715_battery`) and MAC-style IDs (e.g., `device_tracker.00_24_e4_89_bb_ce`). The normalizer must accept these.

## Pipeline Discipline

The processing pipeline is: loader → extractor → builder → queries → output.

- CLI commands must call the real pipeline. Do not duplicate extraction or graph logic in `cli.py`.
- Do not add ad-hoc entity lookups or graph construction outside `graph/builder.py`.
- Do not create edges from runtime signals. Static extraction is the sole authority for graph topology.

## Artifact Retention Policy

- Keep temporary scratch outputs in `/tmp` (for example: ad-hoc command captures, temporary exports, transient scripts).
- Store retained audit artifacts and reports in-repo under `threadline/artifacts/...` unless the user explicitly requests a different retained location.
- Preferred retained subpaths:
  - `threadline/artifacts/audits/` for compliance and architecture audits
  - `threadline/artifacts/real-config/` for real-config smoke and verification reports
  - `threadline/artifacts/extraction/` for extraction recall and miss-diagnosis artifacts
- Do not write to `/Volumes/config`.

## Testing Invariants

After any code change:

- All golden fixture tests (`tests/test_golden_fixture.py`) must pass
- All existing tests must pass (`pytest -q`)
- No writes to `/Volumes/config` — it is always read-only

## Change Discipline

- Prefer targeted fixes over broad rewrites
- Inspect the code and gather evidence before patching
- Re-run relevant tests after every change
- If a change touches `graph/model.py` or `extractor/entity_ref.py`, verify golden fixture compliance immediately
