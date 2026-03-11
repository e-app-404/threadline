# Threadline Phase 1 Freeze Memo

## 1. Freeze Decision

- Date: 2026-03-11
- Version: 0.1.0
- Decision: Phase 1 frozen. No Phase 1 blockers remain.
- Authority: final sanity pass validated by Copilot coding agent, approved by project owner.

## 2. Scope Summary

Phase 1 delivers:

- Standalone CLI with five commands: `scan`, `impact`, `orphans`, `diff`, `graph`
- Three output formats for core commands: terminal (Rich), JSON, CSV
- Graph export formats: JSON and DOT (Graphviz)
- Static dependency graph with two node families (`EntityNode`, `ConfigSurfaceNode`)
- Eight-type edge taxonomy with evidence tiers A/B/C/D
- Three-pass extraction pipeline: YAML keys, Jinja AST, regex fallback
- Parse-only `meta:` provenance block ingestion (no validation)

Not in Phase 1:

- Provenance validation command/validator (`threadline provenance`, `graph/validator.py`)
- Runtime health annotation (`threadline health`, recorder/API state overlay)
- HTML reporting (`threadline report`)

## 3. Test Evidence

- Final test run time (UTC): 2026-03-11T17:30:07Z
- Command: `pytest -q`
- Result: 48 passed, 0 failed
- Golden fixture status: passing in full suite, including the Section 14.4 acceptance harness (`tests/test_golden_fixture.py`) covering all 10 acceptance criteria.

## 4. Real-Config Validation Evidence

Commands run against `/Volumes/config` during final sanity pass:

- `threadline --config-dir /Volumes/config scan` (exit 0)
- `threadline --config-dir /Volumes/config impact binary_sensor.withings_in_bed` (exit 0)
- `threadline --config-dir /Volumes/config --output-format json impact binary_sensor.withings_in_bed` (exit 0)
- `threadline --config-dir /Volumes/config --output-format csv impact binary_sensor.withings_in_bed` (exit 0)

Scan summary snapshot:

- Files scanned: 20
- Entity nodes: 1647
- Config surface nodes: 20
- Edges: 326
- Edge tiers: A=323, B=0, C=3, D=0
- Edge types: calls_service=20, contains_entity=54, defines=54, reads_state=120, references=75, triggers_on=3
- Orphans: 26

Sleep fusion chain impact verification:

- Status: verified
- Correctness summary confirms expected sleep chain checks found (`sleep_expected_found=5/5`) and no reverse anomalies in the checked set.
- Final sanity impact outputs were captured in terminal/JSON/CSV and include provenance-bearing downstream relations for the chain.

## 5. Audit Artifacts

Primary artifacts:

- Correctness audit report: `/tmp/threadline-correctness-audit/REPORT.md`
- Semantic hardening summary: `/tmp/threadline-correctness-audit/semantic_hardening_summary.json`
- Extraction recall report: `/tmp/threadline-extraction-audit/REPORT.md`
- Recall comparison metrics: `/tmp/threadline-extraction-audit/recall_comparison.txt`
- Final sanity impact outputs:
  - `/tmp/threadline-final-sanity-impact-terminal.txt`
  - `/tmp/threadline-final-sanity-impact.json`
  - `/tmp/threadline-final-sanity-impact.csv`

Key findings:

- Correctness audit: sleep semantics and sampled automation edge checks are passing.
- Extraction audit: high recall with current metrics showing Jinja recall 0.9800 and YAML-key recall 1.0000 in the latest comparison file.

Artifact retention note:

- These artifacts live in `/tmp/` and are ephemeral.
- Recommended archive location:
  - `~/threadline-audits/phase1-freeze/`

## 6. Known Phase 1 Limitations

- Static analysis cannot fully resolve dynamic entity IDs assembled at runtime.
- `diff` may report a high "registered but unreferenced" count on hardware-rich installations; this is expected for broad registries.
- Provenance validation is not included yet (Phase 2).
- Runtime state/recorder annotation is not included yet (Phase 3).

## 7. Next Phase

- Phase 2 target per frozen spec Section 12:
  - provenance validation in `graph/validator.py`
  - CLI command `threadline provenance`
