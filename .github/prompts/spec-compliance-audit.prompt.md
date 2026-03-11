---
description: "Compare current Threadline implementation against the frozen v2.1 spec and produce a structured Phase 1 completion audit."
mode: "agent"
---

# Spec Compliance Audit

Compare the current Threadline implementation against the frozen architecture specification (`20260310_README_v2.1.md`) and produce a structured compliance report.

## Parameters

- `focus_area`: Optional area to audit (default: all). One of: `loader`, `extractor`, `graph`, `cli`, `output`, `tests`, or `all`
- `spec_path`: Path to frozen spec (default: `20260310_README_v2.1.md`)
- `retained_report_path`: Path for retained compliance report (default: `threadline/artifacts/audits/spec-compliance/SPEC_COMPLIANCE_REPORT.md`)

## Instructions

### Step 1: Read the spec

Read the relevant sections of `${spec_path}` for the chosen focus area:

- `loader` → Sections 6.1–6.4 (YAML loading, include resolution, LoadedDocument)
- `extractor` → Sections 7.1–7.3, 8.1–8.4 (extraction passes, provenance)
- `graph` → Sections 5.1–5.7, 9.1–9.5 (data model, assembly, validation)
- `cli` → Sections 3.1–3.3 (commands, global options, verbose display)
- `output` → Section 10 (terminal, JSON, DOT)
- `tests` → Section 14 (golden fixture acceptance harness)
- `all` → Read all of the above

### Step 2: Read the implementation

For each focus area, read the corresponding source files:

- `loader` → `threadline/loader/yaml_loader.py`, `threadline/loader/registry_loader.py`
- `extractor` → `threadline/extractor/jinja_ast.py`, `jinja_regex.py`, `yaml_keys.py`, `provenance.py`, `entity_ref.py`
- `graph` → `threadline/graph/model.py`, `builder.py`, `queries.py`
- `cli` → `threadline/cli.py`
- `output` → `threadline/output/terminal.py`, `json_export.py`, `dot_export.py`
- `tests` → `tests/test_golden_fixture.py`, `test_yaml_loader.py`, `test_hardening_phase1.py`, `test_real_config_hardening.py`, `test_cli.py`

### Step 3: Classify each requirement

For every spec requirement in the focus area, classify it as:

| Status | Meaning |
|---|---|
| **Complete** | Implemented and tested; matches spec intent |
| **Partial** | Implementation exists but is missing spec-required behavior or has known gaps |
| **Incomplete** | Not yet implemented; required for Phase 1 |
| **Deferred by design** | Intentionally not in Phase 1 (Phase 2/3/4) |
| **Architecturally questionable** | Implemented but diverges from spec in a way that may cause problems |

### Step 4: Produce report

Create a structured report at `${retained_report_path}` with these sections:

**1. Summary** — One paragraph overall assessment.

**2. Compliance Matrix** — Table with columns: Spec Section, Requirement, Status, Evidence (file:line or test name), Notes.

**3. Fully Complete** — List of areas with no remaining work.

**4. Partial / Gaps** — List with specific gap description and which file(s) need work.

**5. Incomplete / Blocking** — List of requirements that must be finished before Phase 1 can be declared done. For each, state the file(s) affected and the specific missing behavior.

**6. Deferred by Design** — Confirm which Phase 2/3/4 items are correctly absent.

**7. Minimum Remaining Checklist** — Numbered list of concrete tasks to close all gaps and reach Phase 1 completion.

**8. Risks if declared done today** — What would break or mislead users.

### Constraints

- Read source code directly — do not rely on test results alone
- Run `pytest -q` to get current pass/fail counts as supporting evidence
- Do not modify any files in this session
- Be specific: cite file names, function names, and spec section numbers
- If a requirement is ambiguous in the spec, note the ambiguity rather than assuming compliance
- Keep temporary helper scripts and command captures in `/tmp`; keep retained compliance reports in-repo under `threadline/artifacts/audits/` unless explicitly told otherwise
