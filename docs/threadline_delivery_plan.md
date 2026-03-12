# Threadline Technical Delivery Plan: Phase 2 Closeout → Phase 3 Kickoff → Operational Finalization

---

## 1. Executive Delivery Summary

**Current posture**: Phase 1 is frozen. Phase 2 provenance validator code exists (`graph/validator.py`, `threadline provenance`, 7 new tests, 55 total passing). However, Phase 2 is not formally closed: the golden fixture was modified without governance, the spec's Section 14.3 disagrees with the test expectations, no provenance pilot has been run against live config, and no v0.2.0 tag exists. Phase 3 has not started.

**What must happen next**, in order:

1. Reconcile the golden fixture amendment and synchronize the spec (30 min)
2. Tag v0.2.0 and close Phase 2 formally (30 min)
3. Run the provenance pilot on live config to validate the `meta:` convention (1 hour)
4. Create the operator playbook (1 hour)
5. Write ADR-001 and ADR-002 (40 min)
6. Reach the finalization checkpoint — Threadline is operationally useful here (—)
7. Optionally: build Phase 3 runtime health annotation (7 hours)
8. Optionally: tag v0.3.0 and close Phase 3 (30 min)

**Recommended milestone sequence**: M1 → M2 → M3 → M4 → M5 → M6 → M7

The shortest path to "operationally finalized" is M1 through M5. M6 and M7 are valuable but not required.

---

## 2. Planning Assumptions and Inherited Constraints

These materially affect implementation order:

| Constraint | Source | Impact on Plan |
|---|---|---|
| Static extraction is authoritative for graph topology | v2.1 §11, permanent | Phase 3 runtime code must never create/remove/reclassify edges |
| Golden fixture changes require explicit justification and spec synchronization | Blueprint §4.3 | M1 must reconcile the tier-B amendment before M2 can tag |
| Provenance is opt-in; zero `meta:` blocks must produce correct results | Blueprint §5, v2.1 §8 | Pilot is recommended for Phase 2 closure but not strictly blocking |
| Phase 2 release gate requires reconciled fixture | Blueprint §7.1 | M1 is a hard dependency for M2 |
| `threadline provenance` already exists and passes 55 tests | Current repo state | M1–M2 are closeout, not implementation |
| `/Volumes/config` is always read-only | v2.1 §1.1, permanent | Pilot produces a file artifact; user places it manually |
| Phase 3 requires `HA_TOKEN` env var, no credential prompting | Blueprint §6.4 | Phase 3 tests need mock/stub for API; real-config validation needs a live instance |
| Finalization does not require Phase 3 | Blueprint §8.3 | M5 is the finalization gate; M6–M7 are optional |
| Each release produces a freeze memo | Blueprint §7.3 | Every tag includes `docs/phase<N>-freeze-memo.md` |

---

## 3. Milestone Map

| Milestone | Name | Classification | Estimated Effort |
|---|---|---|---|
| **M1** | Golden fixture and spec reconciliation | Mandatory | 30 min |
| **M2** | Phase 2 release gate (v0.2.0) | Mandatory | 30 min |
| **M3** | Provenance pilot on live config | Recommended | 1 hour |
| **M4** | Operator playbook and governance docs | Mandatory | 1.5 hours |
| **M5** | Operational finalization gate | Mandatory | 20 min |
| **M6** | Phase 3 runtime health implementation | Deferred/optional | 7 hours |
| **M7** | Phase 3 release gate (v0.3.0) | Deferred/optional | 30 min |

---

## 4. Milestone Detail

### M1: Golden Fixture and Spec Reconciliation

**Objective**: Bring the golden fixture, test expectations, and spec Section 14.3 back into agreement after the ungovernored Phase 2 amendment.

**Work packages**:

| WP | Task | Details |
|---|---|---|
| M1.1 | Retrieve Phase 1 baseline | Check `v0.1.0` tag or spec §14.3 for original tier-B edge count (4). Compare against current fixture. |
| M1.2 | Ground-truth analysis | For each sensor with `meta:` block, list every Jinja call in its `state:` template. Determine whether the original declaration was factually incomplete. |
| M1.3 | Apply reconciliation | If Phase 2 change is correct: update spec §14.3. If overzealous: revert fixture. |
| M1.4 | Update spec §17 changelog | Add amendment entry noting the phase, rationale, and new expected values. |
| M1.5 | Regression gate | `pytest -q` — all 55 tests pass. |

**Dependencies**: None.

**Validation**: All tests pass. Spec §14.3 and `test_golden_fixture.py` agree on every expected value.

**Artifacts**: Updated `20260310_README_v2.1.md` (§14.3, §17). Possibly updated fixture and test file. Isolated commit with justification in commit message.

**Exit criteria**: Spec and fixture agree. Tests pass. Commit is clean and self-documenting.

---

### M2: Phase 2 Release Gate (v0.2.0)

**Objective**: Formally close Phase 2 with a tagged release, updated documentation, and a freeze memo.

**Work packages**:

| WP | Task | Details |
|---|---|---|
| M2.1 | Finalize CHANGELOG.md | Move `[Unreleased]` → `[0.2.0]` section. Group by Added/Changed/Fixed. Verify entries match reality. |
| M2.2 | Update README.md | Add `threadline provenance` to documented commands. Update command count. Do not reference Phase 3/4. |
| M2.3 | Set pyproject.toml version | `version = "0.2.0"` |
| M2.4 | Create `docs/phase2-freeze-memo.md` | Record: date, 55-test count, validator deliverables, real-config provenance output, known limitations, pointer to Phase 3. |
| M2.5 | Final validation | `pytest -q` and `threadline --config-dir /Volumes/config provenance` and `threadline --config-dir /Volumes/config scan`. All exit 0. |
| M2.6 | Create annotated tag | `git tag -a v0.2.0`. Do not push until user confirms. |

**Dependencies**: M1 complete (fixture reconciled).

**Validation**: Release gate checklist from blueprint §7.1 — all 10 gates must be green.

**Artifacts**: `v0.2.0` tag. `docs/phase2-freeze-memo.md`. Updated CHANGELOG, README, pyproject.toml.

**Exit criteria**: Tag exists locally. All release gate evidence is captured in the freeze memo. No test failures.

---

### M3: Provenance Pilot on Live Config

**Objective**: Validate the `meta:` convention against the real Home Assistant configuration using the sleep fusion chain as the pilot target.

**Work packages**:

| WP | Task | Details |
|---|---|---|
| M3.1 | Read sleep_state.yaml | Identify all 5 sensors and their upstream Jinja references. Produce a reference table. |
| M3.2 | Generate annotated file | Add `meta:` blocks with `upstream_sources`, `owner`, `last_reviewed`. Output to `/tmp/`, not `/Volumes/config`. |
| M3.3 | Validate YAML | Confirm the modified file is valid YAML via `ruamel.yaml`. Diff against original — only `meta:` blocks should differ. |
| M3.4 | **Human gate** | User reviews artifact and manually places file. User verifies HA loads without errors. |
| M3.5 | Run provenance validation | `threadline --config-dir /Volumes/config provenance`. Capture terminal + JSON output. |
| M3.6 | Analyze results | Verify zero META-01/02/03/04 findings for annotated sensors. |
| M3.7 | Produce pilot report | Write `/tmp/threadline-provenance-pilot/PILOT_REPORT.md` with findings, HA compatibility status, and recommendation. |

**Dependencies**: M2 complete (v0.2.0 tagged, provenance command validated).

**Validation**: All 5 pilot success criteria from blueprint §5.4 are met.

**Artifacts**: Modified `sleep_state.yaml` (placed by user). Pilot report. JSON provenance output.

**Exit criteria**: HA loads the file. Zero provenance findings for annotated sensors. Pilot report recommends proceeding with broader adoption.

**Rollback trigger**: If HA fails to load the modified file, revert immediately (`cp` backup). If META findings surface, investigate per blueprint §5.5 failure table — these are authoring errors to fix, not rollback triggers.

---

### M4: Operator Playbook and Governance Documents

**Objective**: Create the documentation artifacts required for operational finalization.

**Work packages**:

| WP | Task | Details |
|---|---|---|
| M4.1 | Create operator playbook | `docs/operator-playbook.md`. Quick start, output interpretation, orphan triage tree, 3 canonical workflows, artifact storage convention, troubleshooting. Under 300 lines. |
| M4.2 | Create ADR-001 | `docs/adr/ADR-001-golden-fixture-amendment-policy.md`. Documents the amendment rules from blueprint §4. |
| M4.3 | Create ADR-002 | `docs/adr/ADR-002-provenance-pilot-results.md`. Records pilot outcome from M3: HA compatibility, findings, convention ratification. |

**Dependencies**: M2 (playbook references provenance command). M3 (ADR-002 records pilot results). If M3 is skipped, ADR-002 records "pilot pending."

**Validation**: Playbook covers all 5 CLI commands. ADRs follow the decision-record format: context, decision, consequences.

**Artifacts**: `docs/operator-playbook.md`, `docs/adr/ADR-001-*.md`, `docs/adr/ADR-002-*.md`.

**Exit criteria**: An HA operator unfamiliar with the codebase could follow the playbook's Quick Start and run all five commands against their config.

---

### M5: Operational Finalization Gate

**Objective**: Determine whether Threadline has reached minimum viable operational maturity and can be declared finalized.

**Work packages**:

| WP | Task | Details |
|---|---|---|
| M5.1 | Finalization checklist | Walk the 4-question framework from blueprint §8.4. |
| M5.2 | Evidence review | Confirm: v0.1.0 tag exists, v0.2.0 tag exists, all freeze memos exist, CHANGELOG current, README accurate, Copilot customizations committed, playbook exists. |
| M5.3 | Final full regression | `pytest -q`. All tests pass. |
| M5.4 | Final real-config sweep | `threadline --config-dir /Volumes/config scan`, `orphans`, `diff`, `impact binary_sensor.withings_in_bed`, `provenance`. All exit 0. |
| M5.5 | Finalization decision | If all four framework questions are YES → declare finalized. Otherwise → identify remaining blockers. |

**Dependencies**: M1, M2, M4 complete. M3 recommended but not blocking.

**Validation**: Blueprint §8.4 finalization framework — all four conditions met.

**Artifacts**: None required beyond what M1–M4 already produce. Optionally a brief `docs/finalization-note.md`.

**Exit criteria**: Project owner declares Threadline operationally finalized. Phase 3 remains available as an enhancement but is not required.

**Decision**: M5 is the **earliest legitimate finalization point**. If the project owner wants to stop here, the tool is operationally useful, documented, and governance is in place. Phase 3 is a separate investment decision, not a debt.

---

### M6: Phase 3 Runtime Health Implementation

**Objective**: Add runtime health annotation capability without modifying graph topology.

**Work packages**:

| WP | Task | Details |
|---|---|---|
| M6.1 | Create ADR-003 | `docs/adr/ADR-003-phase3-api-recorder-boundary.md`. Lock bounded-query policy, token rules, graceful degradation. Must be written before code. |
| M6.2 | Implement recorder loader | `loader/recorder_loader.py`. Read-only SQLite (`?mode=ro`). Targeted entity queries, 7-day default window. Graceful degradation on locked/missing/corrupt DB. |
| M6.3 | Implement API client | `runtime/api_client.py`. `HA_TOKEN` from env. One `/api/` healthcheck + targeted `/api/states/<entity_id>`. 10s timeout. No bulk enumeration. Token never in output. |
| M6.4 | Implement health annotator | `runtime/health.py`. Populate `EntityNode.runtime_state` and `last_seen`. No edge creation/removal/modification. |
| M6.5 | Wire CLI command | `threadline health [--api] [--recorder]` in `cli.py`. Support `--output-format terminal|json|csv`. `--api-url`, `--recorder-path`, `--recorder-days` flags. |
| M6.6 | Terminal formatter | Add health output formatting to `terminal.py`. Summary: N healthy, M unavailable, K unknown, J no-recorder-data. |
| M6.7 | Tests | New `tests/test_health.py`. Test: recorder reads, API client with mocked responses, health annotator populates fields, CLI integration, graceful degradation (no token, locked DB, unreachable API), **provably no edge mutations**. |
| M6.8 | Regression | `pytest -q` — all Phase 1 + Phase 2 + Phase 3 tests pass. |
| M6.9 | Real-config validation | `threadline health --recorder` against `/Volumes/config`. `threadline health --api` against live instance (requires `HA_TOKEN`). |

**Dependencies**: M5 (finalization checkpoint passed). ADR-003 written before code (M6.1 → M6.2–M6.6).

**Validation**: Phase 3 release gate from blueprint §7.2 — all 12 gates green.

**Artifacts**: 4 new modules, 1 new test file, ADR-003, real-config health output captures.

**Exit criteria**: All tests pass. Health commands run on real config. No prior-phase regressions. Token safety verified. Edge mutation absence provably tested.

---

### M7: Phase 3 Release Gate (v0.3.0)

**Objective**: Formally close Phase 3 with a tagged release.

**Work packages**:

| WP | Task | Details |
|---|---|---|
| M7.1 | Finalize CHANGELOG.md | Move `[Unreleased]` → `[0.3.0]`. |
| M7.2 | Update README.md | Add `threadline health` to documented commands. |
| M7.3 | Set pyproject.toml version | `version = "0.3.0"` |
| M7.4 | Create freeze memo | `docs/phase3-freeze-memo.md`. |
| M7.5 | Final validation | Full test suite + real-config health commands. |
| M7.6 | Tag | `git tag -a v0.3.0`. |

**Dependencies**: M6 complete.

**Artifacts**: `v0.3.0` tag, freeze memo, updated docs.

**Exit criteria**: Tag exists. All release gate evidence captured.

---

## 5. Dependency and Sequencing Table

| Milestone | Hard Dependencies | Soft Dependencies | Can Start After |
|---|---|---|---|
| **M1** Fixture reconciliation | None | — | Immediately |
| **M2** Phase 2 release (v0.2.0) | M1 | — | M1 complete |
| **M3** Provenance pilot | M2 | — | M2 complete |
| **M4** Playbook and ADRs | M2 (playbook), M3 (ADR-002) | M3 may be pending at ADR-002 time | M2 complete; M3 recommended |
| **M5** Finalization gate | M1, M2, M4 | M3 recommended | M4 complete |
| **M6** Phase 3 implementation | M5 (decision to proceed) | — | M5 passed |
| **M7** Phase 3 release (v0.3.0) | M6 | — | M6 complete |

**Critical path**: M1 → M2 → M3 → M4 → M5

**Optional extension**: M5 → M6 → M7

```
M1 ──► M2 ──► M3 ──► M4 ──► M5 (finalization checkpoint)
                                    │
                                    ├── STOP HERE = project finalized
                                    │
                                    └──► M6 ──► M7 (Phase 3 extension)
```

---

## 6. Validation and Release Gate Matrix

### Phase 2 Release Gate (M2)

| # | Gate | Evidence | Blocking? |
|---|---|---|---|
| 1 | Validator implements META-01..04 | `graph/validator.py` exists with all four rules | Yes |
| 2 | CLI command works | `threadline provenance` exits 0 on fixture and real config | Yes |
| 3 | All output formats work | Terminal, JSON, CSV produce valid output | Yes |
| 4 | Golden fixture reconciled | Spec §14.3 and `test_golden_fixture.py` agree | Yes |
| 5 | Provenance tests pass | Dedicated test file covers all META rules | Yes |
| 6 | Full regression | All tests pass | Yes |
| 7 | Real-config validation | `threadline provenance` runs on `/Volumes/config` exit 0 | Yes |
| 8 | No Phase 1 regressions | Phase 1 commands produce correct results | Yes |
| 9 | CHANGELOG updated | Phase 2 entries versioned | Yes |
| 10 | README updated | `threadline provenance` documented | Yes |
| 11 | Provenance pilot completed | Zero findings on sleep chain | Recommended, not blocking |

### Finalization Gate (M5)

| # | Gate | Evidence | Blocking? |
|---|---|---|---|
| 1 | Core graph works on real config | `scan` exits 0, graph stats reasonable | Yes |
| 2 | Impact correct for template chains | Sleep chain impact produces expected topology | Yes |
| 3 | Provenance validation functional | `provenance` exits 0 | Yes |
| 4 | Operator playbook exists | `docs/operator-playbook.md` present and covers 5 commands | Yes |
| 5 | Release tags exist | `v0.1.0`, `v0.2.0` in git | Yes |
| 6 | CHANGELOG current | Reflects actual implemented behavior | Yes |
| 7 | README accurate | No Phase 3/4 claims for non-existent features | Yes |
| 8 | Copilot customizations committed | `.github/` directory populated | Yes |

### Phase 3 Release Gate (M7)

| # | Gate | Evidence | Blocking? |
|---|---|---|---|
| 1 | Recorder reads in read-only mode | `loader/recorder_loader.py` uses `?mode=ro` | Yes |
| 2 | API client bounded | No `/api/states` bulk; token never in output | Yes |
| 3 | Health populates node fields | `runtime_state`, `last_seen` set | Yes |
| 4 | CLI works | `--api` and `--recorder` flags produce output | Yes |
| 5 | Graceful degradation | No token / locked DB / unreachable API → message, not crash | Yes |
| 6 | No edge mutations | Test proves edges unchanged after health annotation | Yes |
| 7 | All output formats | Terminal, JSON, CSV | Yes |
| 8 | Full regression | All Phase 1 + 2 + 3 tests pass | Yes |
| 9 | Real-config validation | Health commands run on live instance | Yes |
| 10 | No prior-phase regressions | Phase 1 and 2 commands unchanged | Yes |

---

## 7. Artifact Plan

| Artifact | Created At | Location | Retained? |
|---|---|---|---|
| Reconciled spec §14.3 | M1 | `20260310_README_v2.1.md` | Permanent (in repo) |
| Phase 2 freeze memo | M2 | `docs/phase2-freeze-memo.md` | Permanent |
| Provenance pilot report | M3 | `docs/provenance-pilot-report.md` | Permanent |
| Pilot annotated sleep_state.yaml | M3 | `/tmp/threadline-provenance-pilot/` → user places in config | Ephemeral in `/tmp/`, permanent in HA config |
| Operator playbook | M4 | `docs/operator-playbook.md` | Permanent |
| ADR-001: Fixture policy | M4 | `docs/adr/ADR-001-golden-fixture-amendment-policy.md` | Permanent |
| ADR-002: Pilot results | M4 | `docs/adr/ADR-002-provenance-pilot-results.md` | Permanent |
| ADR-003: API/recorder boundary | M6 | `docs/adr/ADR-003-phase3-api-recorder-boundary.md` | Permanent |
| Phase 3 freeze memo | M7 | `docs/phase3-freeze-memo.md` | Permanent |
| v0.2.0 tag | M2 | Git | Permanent |
| v0.3.0 tag | M7 | Git | Permanent |

Ephemeral audit artifacts (in `/tmp/`) should be copied to `~/threadline-audits/<phase>/` before they are lost to system cleanup.

---

## 8. Risk and Decision Checkpoint Register

| # | Risk / Decision Point | Milestone | Disposition |
|---|---|---|---|
| R1 | Golden fixture amendment may be overzealous — original 4-edge count may have been intentional | M1 | **Must resolve before M2.** Ground-truth analysis of Jinja calls determines the answer. No hedging. |
| R2 | HA may reject `meta:` key in template sensor definitions | M3 | **Human gate at M3.4.** If HA fails to load, revert immediately. If this happens, open ADR to reconsider sidecar files. Do not proceed with broader adoption until resolved. |
| R3 | Provenance pilot may surface extraction gaps (META-03 findings where declaration is correct but AST missed a reference) | M3 | **Investigate, don't suppress.** If the gap is in `jinja_ast.py`, file it as a Phase 1 bug fix — not a Phase 2 issue. Fix in a separate commit. |
| R4 | Whether to finalize at M5 or continue to Phase 3 | M5 | **Explicit owner decision.** The plan supports both paths. Phase 3 is valuable but not required. If the owner stops at M5, Threadline is operationally complete. |
| R5 | Phase 3 API client may encounter auth issues on real HA instance | M6 | **Follow established safe debug protocol.** One token, one healthcheck, targeted queries. If auth fails, report gracefully and continue without runtime data. |
| R6 | Recorder database may be locked during HA operation | M6 | **Graceful degradation is mandatory.** Report "recorder unavailable" and proceed. Never retry indefinitely or hold a lock. |
| R7 | Phase 3 code could accidentally create/remove edges | M6 | **Must have a dedicated test** that proves edges before and after health annotation are identical. This test is a hard gate for M7. |

---

## 9. Minimum Path to Operational Finalization

The shortest credible path from current state to "Threadline is operationally finalized":

```
Current state (Phase 2 code exists, 55 tests, no tag)
  │
  ├─ M1: Reconcile fixture (30 min)
  ├─ M2: Tag v0.2.0 (30 min)
  ├─ M3: Provenance pilot (1 hour) — recommended, deferrable
  ├─ M4: Playbook + ADRs (1.5 hours)
  ├─ M5: Finalization gate (20 min)
  │
  └─ FINALIZED
```

**Total effort to finalization: ~4 hours of focused work across 3–4 Copilot sessions.**

What remains deferred at finalization:

| Deferred Item | Status | Impact of Deferral |
|---|---|---|
| Phase 3 runtime health | Not started | Tool still works — static analysis is the core value. Runtime health is enrichment. |
| Phase 4 HTML reporting | Not started | Terminal + JSON + DOT cover all analytical needs. |
| Provenance strict mode | Not started | Advisory provenance is sufficient. CI enforcement is a maturity optimization. |
| Dashboard scanning | Not planned | Low value relative to template/automation scanning. |
| Automation trace ingestion | Not planned | Too environment-dependent for a static analysis tool. |
| Multi-instance support | Not planned | Tool is designed for single-instance operators. |
| Broader provenance adoption | Operator's pace | Sleep chain pilot validates the convention. Further annotation is opt-in. |

None of these deferrals compromise the core promise: "tell me what breaks if I touch this entity." That promise is fully delivered at M5.
