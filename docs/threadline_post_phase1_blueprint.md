# Threadline Post-Phase-1 Architecture Blueprint

> **Document type**: Architecture doctrine extension
> **Supersedes**: Nothing — this extends `20260310_README_v2.1.md`, which remains the root specification
> **Scope**: Phase 2, Phase 3, fixture governance, provenance pilot, release gates, finalization criteria
> **Status**: Proposed — becomes authoritative upon project owner acceptance

---

## 1. Executive Summary

Threadline's frozen v2.1 specification defined the core graph model, extraction pipeline, and Phase 1 CLI surface. That baseline is now implemented, tested (55 tests), and validated against a real 1618-entity Home Assistant instance. Phase 2 provenance validation code exists. What remains undefined is the operational doctrine for how the project evolves from here: how fixtures adapt, how provenance enters production, how runtime correlation stays bounded, what constitutes "done," and what governance prevents the architecture from drifting.

This blueprint answers those questions. It does not replace the v2.1 spec; it extends it into the territory the original document left deliberately vague — the post-freeze lifecycle.

Seven principles govern this extension:

1. Static extraction remains the sole authority for graph topology.
2. Each phase is independently useful — no phase requires a later phase to deliver value.
3. The golden fixture evolves through a formal amendment process, not ad-hoc patches.
4. Provenance is always opt-in. The tool must produce correct results with zero `meta:` blocks.
5. Runtime correlation annotates; it never modifies the dependency graph.
6. Each phase has a defined release gate with specific evidence requirements.
7. "Project finalized" means operational maturity, not feature exhaustion.

---

## 2. Architectural Principles Carried Forward from v2.1

These principles are inherited and remain non-negotiable across all phases:

| Principle | v2.1 Source | Status |
|---|---|---|
| Two node families: `EntityNode`, `ConfigSurfaceNode` | Section 5.4 | **Permanent** |
| Closed edge taxonomy (8 types) | Section 5.5 | **Permanent** — new edge types require a formal ADR |
| Evidence tiers A/B/C/D with fixed confidence scores | Section 5.1, 5.7 | **Permanent** |
| Static extraction is authoritative for graph topology | Section 11 | **Permanent** |
| Entity ID normalization at every system boundary | Section 9.4 | **Permanent** |
| No pseudo-nodes | Section 9.2 | **Permanent** |
| `ruamel.yaml` only — never PyYAML | Section 6.1 | **Permanent** |
| Edge merge on `(source, target, edge_type)` | Section 9.3 | **Permanent** |
| Read-only config access | Section 1.1 | **Permanent** |

Any proposal that violates a permanent principle requires a formal Architecture Decision Record (ADR) and explicit owner approval before implementation.

---

## 3. Phase 2 Doctrine: Provenance Validation

### 3.1 Scope

Phase 2 adds exactly two deliverables to the Phase 1 baseline:

| Deliverable | Module | Status |
|---|---|---|
| Provenance validator | `graph/validator.py` | Implemented |
| Provenance CLI command | `threadline provenance` | Implemented |

Phase 2 does not add new extraction methods, new edge types, new node types, or new graph query methods. It consumes the graph that Phase 1 builds and validates it against author-declared provenance annotations.

### 3.2 Architectural Boundaries

The validator operates on a fully-built `DependencyGraph`. It does not participate in graph construction. The processing order is:

```
loader → extractor → builder → [graph is complete] → validator → output
```

The validator reads:
- `EntityNode.declared_upstreams` (populated by `extractor/provenance.py` during Phase 1 parsing)
- extractor-recorded provenance parse/schema issues (recorded during Phase 1 parsing)
- Tier-A entity-to-entity edges (populated by the extraction pipeline)
- Entity registry presence (from `EntityNode.registered`)

The validator writes:
- A list of `ProvenanceFinding` objects consumed by the output layer

The validator must not modify the graph, create edges, remove nodes, or alter evidence tiers.
The validator must consume normalized extractor outputs only and must not independently inspect raw YAML text or raw `meta:` structures.

### 3.3 Validation Rules — Trust Model

| Rule | What It Checks | Trust Assumption | Failure Mode |
|---|---|---|---|
| **META-01** | Extractor-recorded provenance parse/schema issues are surfaced as findings | Extractor-owned parsing/schema normalization is authoritative | Author made a provenance authoring/schema error — report and skip the malformed declaration |
| **META-02** | Every extracted tier-A upstream has a corresponding `upstream_sources` declaration | Extraction is correct, declaration is incomplete | Author forgot to declare a dependency — flag as undeclared upstream |
| **META-03** | Every declared upstream corresponds to an extracted tier-A edge | Declaration is stale or extraction missed it | Either the author didn't clean up after a refactor, or extraction has a gap — flag for investigation |
| **META-04** | Every declared upstream entity_id exists in the registry | The entity exists in the running HA instance | The entity was removed, renamed, or its integration is unloaded — flag as orphan provenance |

The trust hierarchy is: **extraction > declaration > registry presence**. When META-03 fires (declared but not extracted), the correct first assumption is that the declaration is stale — not that extraction missed something. If investigation reveals an extraction gap, that's a separate bug fix, not a provenance validation issue.
For META-01 specifically, the extractor records malformed or invalid provenance metadata as parse/schema issues, and the validator surfaces those recorded issues as findings; malformed declarations are skipped for provenance matching and do not block graph construction or mutate topology.

### 3.4 CLI and Reporting Contract

`threadline provenance` supports `--output-format terminal|json|csv` like all other commands.

| Output Format | Behavior |
|---|---|
| Terminal | Findings grouped by severity (error → warning → info), color-coded, with summary line |
| JSON | `{"findings": [...], "summary": {"errors": N, "warnings": N, "info": N}}` |
| CSV | Header row + one row per finding |

Exit code: 0 if zero errors (META-01). Warnings and info findings do not cause non-zero exit. This allows CI integration where schema errors are blocking but incomplete declarations are advisory.

### 3.5 Provenance Strict Mode (Phase 3+ Extension Point)

The v2.1 spec (Section 8.4) mentions "optional strict mode for CI" in Phase 3+. This blueprint defines strict mode as:

- `threadline provenance --strict` exits non-zero on ANY finding (including warnings and info)
- Not implemented in Phase 2 — the flag is reserved but not wired
- Implementation requires no architectural changes; it's a CLI exit-code policy

This is a Phase 3+ nice-to-have, not a Phase 3 requirement.

---

## 4. Fixture and Spec Governance Model

### 4.1 The Problem

During Phase 2 implementation, the golden fixture's `meta:` declarations were expanded and the expected tier-B edge count changed from 4 to 6. This is the first instance of post-freeze fixture drift. Without governance, this pattern will recur as phases add validation logic that exercises the fixture in new ways.

### 4.2 Governing Principle

The golden fixture is a **living acceptance harness**, not a fossilized snapshot. It may evolve — but only through a defined amendment process, never through incidental modification during implementation work.

### 4.3 Amendment Rules

| Rule | Description |
|---|---|
| **Fixture changes require explicit justification** | Every modification to `tests/fixtures/golden/` must state what was wrong with the prior version and why the change is factually correct. "The test needed it" is not sufficient justification. |
| **Spec Section 14.3 must stay synchronized** | If the golden fixture's expected outcomes change, Section 14.3 of the spec must be updated in the same commit. They must never disagree. |
| **Fixture changes must be committed separately** | A fixture amendment should be its own commit (or clearly isolated in a commit message) so it can be reviewed, reverted, and understood independently of the implementation that motivated it. |
| **No Phase 1 regression** | A fixture amendment must not break any Phase 1 acceptance criterion (Section 14.4, criteria 1–10). New criteria may be added; existing criteria may not be weakened. |
| **Amendment log** | The spec's Architecture Changelog (Section 17) must note fixture amendments with the phase that introduced them and the rationale. |

Whenever practical, a fixture correction commit must be kept separate from behavioral or code-semantics changes so fixture-governance evidence remains auditable.

### 4.4 Decision Framework: When Is a Fixture Change Acceptable?

```
Is the fixture's expected outcome factually wrong?
  ├── YES → The fixture declared fewer meta: upstreams than the template actually references
  │         → Amendment is correct. Update fixture, spec Section 14.3, and changelog.
  │
  └── NO → The expected outcome matched reality but the new code needs different expectations
            ├── Because the new code found a bug in the fixture → Fix the fixture, document as bugfix
            └── Because the new code has different semantics → Do NOT change the fixture.
                                                                Fix the code or add a separate test fixture.
```

### 4.5 Versioned Fixture Expectations

To prevent confusion, each phase may add **new** acceptance criteria to Section 14.4 without removing existing ones:

| Criteria Range | Phase | Example |
|---|---|---|
| 1–10 | Phase 1 | Node counts, edge counts, orphans, impact, exports |
| 11–15 | Phase 2 | Provenance validation produces expected findings on fixture |
| 16–20 | Phase 3 | Runtime annotation doesn't modify edge topology |

This additive model means the fixture becomes more thoroughly tested over time without invalidating earlier phases' guarantees.

---

## 5. Provenance Pilot Doctrine

### 5.1 Purpose

The provenance pilot is the first deployment of `meta:` blocks into a live Home Assistant configuration. It tests three things simultaneously: (1) HA's YAML loader ignores the `meta:` key without error, (2) Threadline's extractor correctly parses the blocks, and (3) the validator produces meaningful, accurate findings.
Pilot evaluation must keep these three result classes distinct: HA parser/load safety, extractor parse/schema handling, and validator semantic findings.

### 5.2 Pilot Scope

| Property | Decision |
|---|---|
| **Target file** | `domain/templates/sleep_state.yaml` — the sleep fusion chain |
| **Target sensors** | All 5 template sensors: `evert_sleep_in_bed`, `evert_sleep_probably_asleep`, `evert_sleep_asleep`, `evert_sleep_confidence`, `evert_sleep_state` |
| **Annotation depth** | `upstream_sources` only. No `downstream_consumers` in the pilot. |
| **Optional fields** | `owner: evert`, `last_reviewed: <date>` |
| **Other template files** | Not annotated in the pilot. One file at a time. |

### 5.3 Pilot Sequencing

```
1. Read sleep_state.yaml and extract upstream references from each sensor's Jinja template
2. Generate meta: blocks with upstream_sources matching extracted references exactly
3. Produce modified file as a reviewable artifact (do not write directly to /Volumes/config)
4. User reviews and manually places the file
5. User verifies HA loads without errors (restart or check logs)
6. Run: threadline --config-dir /Volumes/config provenance
7. Analyze results
```

Step 4 is a mandatory human gate. The tool never writes to the live config directory.

### 5.4 Success Criteria

The pilot succeeds when ALL of these are true:

1. HA loads the modified `sleep_state.yaml` without warnings or errors related to the `meta:` key.
2. `threadline provenance` exits 0 with zero META-01 errors.
3. Zero META-02 findings for all 5 annotated sensors (no undeclared upstreams).
4. Zero META-03 findings for all 5 annotated sensors (no stale declarations).
5. Zero META-04 findings (all declared upstreams exist in the registry).

### 5.5 Failure Handling

| Failure | Response |
|---|---|
| HA fails to load the modified file | Revert immediately: `cp` the backup back. Investigate the YAML structure. The `meta:` key placement may conflict with a custom component or unusual loader behavior. |
| META-02 finding (undeclared upstream) | The `meta:` block is missing an upstream that the extractor found. Add the missing entity_id to `upstream_sources`. This is an authoring error, not a tool error. |
| META-03 finding (declared but not extracted) | The `meta:` block declares an upstream that the extractor doesn't see. Investigate: is the entity referenced via a dynamic pattern the AST can't parse? If so, this is a known extraction limitation. If the entity was removed from the template, it's a stale declaration — remove it. |
| META-04 finding (unresolvable entity) | A declared upstream entity doesn't exist in the registry. Check if the integration is loaded and the entity is enabled. |

### 5.6 Post-Pilot Decision

If the pilot succeeds, the `meta:` convention is validated for production use. The next step is annotating additional template files (`appliances_logic.yaml`, `schedule_logic.yaml`, etc.) at the operator's pace. There is no requirement to annotate everything. The provenance policy (v2.1 Section 8) is explicitly opt-in.

If the pilot reveals that the `meta:` key causes HA issues, the convention must be reconsidered. The fallback option (sidecar `.provenance.yaml` files) was rejected in v2.1 but would be revisited via a formal ADR.

---

## 6. Phase 3 Doctrine: Runtime Health Annotation

### 6.1 Scope

Phase 3 adds runtime health annotation to the statically-built graph. It does not change the graph's topology. It answers: "of the entities in my dependency graph, which ones are currently unhealthy?"

| Deliverable | Module | Purpose |
|---|---|---|
| Recorder loader | `loader/recorder_loader.py` | Read `home-assistant_v2.db` for last-seen timestamps |
| API client | `runtime/api_client.py` | Query HA REST API for current entity state |
| Health annotator | `runtime/health.py` | Annotate `EntityNode` fields with runtime data |
| Health CLI command | `threadline health [--api] [--recorder]` | Expose runtime health check |

### 6.2 Architectural Boundaries — Allowed

Runtime correlation is **allowed** to:

| Action | Target | Example |
|---|---|---|
| Set `EntityNode.runtime_state` | Entity node | `"on"`, `"unavailable"`, `"unknown"` |
| Set `EntityNode.last_seen` | Entity node | ISO timestamp from recorder |
| Flag health warnings | CLI output | "binary_sensor.withings_in_bed is unavailable" |
| Report tier-D observations | Supplementary report section | "sensor.foo has recorder history but no static config reference" |

### 6.3 Architectural Boundaries — Forbidden

Runtime correlation must **never**:

| Forbidden Action | Why |
|---|---|
| Create graph edges | Graph topology is defined by static extraction only |
| Remove graph edges | A reference in YAML exists regardless of runtime state |
| Change edge type or evidence tier | Tiers classify extraction method, not runtime validity |
| Upgrade tier-C edges to tier-A based on runtime observation | Tiers are about how the reference was found, not whether the entity is live |
| Enumerate all entities via `/api/states` | Violates the bounded-query principle; only query entities already in the graph |
| Write to the HA config directory | Read-only access is permanent |
| Require a running HA instance for core commands | `scan`, `impact`, `orphans`, `diff`, `graph`, `provenance` must work without API access |
| Block or gate static analysis | `--api` and `--recorder` are additive flags, not prerequisites |

### 6.4 API Client Boundaries

The API client follows the established safe debug protocol from the project knowledge base:

| Rule | Implementation |
|---|---|
| Authentication | Single `HA_TOKEN` environment variable. Never prompt for credentials. Never store tokens in config files or logs. |
| Connection | Use `homeassistant_internal_url` (typically `http://homeassistant.local:8123`). Configurable via `--api-url` flag. |
| Query budget | One `/api/` healthcheck, then targeted `/api/states/<entity_id>` for entities in the graph only. No `/api/states` bulk enumeration. |
| Timeout | 10-second timeout per request. Fail gracefully — an unreachable API means "runtime data unavailable," not "command failed." |
| Token safety | Never print token values in terminal output, logs, JSON exports, or error messages. |

### 6.5 Recorder Boundaries

| Rule | Implementation |
|---|---|
| Access mode | Read-only. Use `sqlite3` stdlib. Open with `?mode=ro` URI parameter. |
| Query scope | Targeted entity queries only. No full table scans. |
| Time window | Default: last 7 days. Configurable via `--recorder-days N`. |
| Graceful degradation | If the database is locked, missing, or corrupt, report "recorder unavailable" and continue without annotation. |
| Database path | Default: `<config-dir>/home-assistant_v2.db`. Override via `--recorder-path`. |

### 6.6 Health Command Output

`threadline health` supports the same `--output-format terminal|json|csv` contract as all other commands.

Terminal output should display:
- Entities with `unavailable` or `unknown` runtime state, flagged as warnings
- Entities with no recorder history in the query window, flagged as info
- Summary: N healthy, M unavailable, K unknown, J no-recorder-data

Exit code: always 0. Health is informational, not prescriptive. The graph is already built before health runs; health findings don't invalidate it.

### 6.7 Phase 3 Non-Goals

Phase 3 explicitly does not include:
- Provenance strict mode (nice-to-have, not required for Phase 3 completion)
- Automation trace ingestion (deferred indefinitely — too complex, too environment-dependent)
- Multi-instance support (deferred indefinitely)
- Dashboard scanning (deferred indefinitely)
- Runtime-triggered graph rebuilds (violates static authority principle)

---

## 7. Release Gates and Evidence Requirements

### 7.1 Phase 2 Release Gate

Phase 2 may be declared complete and tagged when ALL of the following are true:

| Gate | Evidence Required |
|---|---|
| **Validator implements META-01 through META-04** | `graph/validator.py` exists, handles all four rules |
| **CLI command works** | `threadline provenance` exits 0 on golden fixture and real config |
| **All output formats work** | Terminal, JSON, and CSV produce valid output for provenance findings |
| **Golden fixture is reconciled** | Spec Section 14.3 and `test_golden_fixture.py` agree on tier-B edge count |
| **Provenance tests pass** | Dedicated test file exercises all four META rules plus CLI integration |
| **Full regression passes** | All tests (Phase 1 + Phase 2) pass |
| **Real-config validation** | `threadline provenance` runs on `/Volumes/config` without error |
| **No Phase 1 regressions** | Phase 1 commands produce identical results to the v0.1.0 baseline |
| **CHANGELOG updated** | Phase 2 entries under a versioned section |
| **README updated** | `threadline provenance` documented as available |

Optional but recommended: provenance pilot completed on sleep chain.

### 7.2 Phase 3 Release Gate

Phase 3 may be declared complete and tagged when ALL of the following are true:

| Gate | Evidence Required |
|---|---|
| **Recorder loader works** | `loader/recorder_loader.py` reads `home-assistant_v2.db` in read-only mode |
| **API client works** | `runtime/api_client.py` queries `/api/states/<entity_id>` with bounded budget |
| **Health annotator works** | `runtime/health.py` populates `EntityNode.runtime_state` and `last_seen` |
| **CLI command works** | `threadline health --api` and `threadline health --recorder` produce output |
| **Token safety** | API token never appears in output, logs, or exports |
| **Graceful degradation** | Missing API / locked database / no token → informational message, not crash |
| **No edge mutations** | Health annotation provably does not create, remove, or modify edges |
| **All output formats work** | Terminal, JSON, CSV for health findings |
| **Full regression passes** | All tests (Phase 1 + Phase 2 + Phase 3) pass |
| **Real-config validation** | `threadline health --api` and `threadline health --recorder` run on live instance |
| **No prior-phase regressions** | Phase 1 and Phase 2 commands produce identical results to their baselines |
| **CHANGELOG and README updated** | Phase 3 entries documented |

### 7.3 Evidence Artifact Convention

Each release must produce a freeze memo at `docs/phase<N>-freeze-memo.md` recording:
- Freeze date and version
- Test count and result
- Real-config validation commands and outcomes
- Known limitations
- Pointer to next phase

---

## 8. Finalization Criteria

### 8.1 What "Project Finalized" Means

Threadline is finalized when it has reached **minimum viable operational maturity** — the point where a technically capable HA operator can use it reliably for day-to-day configuration maintenance without ongoing development support.

Finalization does not mean "all conceivable features are built." It means the core promise — "tell me what breaks if I touch this entity" — is delivered with sufficient quality, documentation, and stability.

### 8.2 Minimum Finalization Requirements

| Requirement | Phase | Rationale |
|---|---|---|
| Core graph extraction works on real config | Phase 1 ✅ | The fundamental capability |
| Impact analysis is semantically correct for template chains | Phase 1 ✅ | The primary user story |
| Orphan and diff detection work at scale | Phase 1 ✅ | Configuration hygiene |
| Provenance validation is functional | Phase 2 | Explicit dependency contracts |
| Operator playbook exists | Post-Phase-1 | Usability for non-developers |
| Release tags exist for each completed phase | All phases | Traceability |
| CHANGELOG reflects reality | All phases | Project history |
| README accurately describes capabilities | All phases | Discoverability |
| Copilot customizations are committed | All phases | Workflow reproducibility |
| Graph exports are machine-consumable | Phase 1 ✅ | Enables downstream tooling and LLM analysis |

### 8.3 What May Remain Deferred at Finalization

| Item | Why It's OK to Defer |
|---|---|
| **Phase 3 runtime health** | Useful but not required for the core promise. Static analysis alone delivers the primary value. |
| **Phase 4 HTML reporting** | Terminal + JSON + DOT already cover all analytical needs. HTML is a convenience. |
| **Provenance strict mode** | Advisory provenance is sufficient. CI enforcement is a mature-project optimization. |
| **Dashboard scanning** | Low-value relative to template/automation scanning. Custom cards are opaque. |
| **Automation trace ingestion** | Too environment-dependent. Static analysis is the correct abstraction for this tool. |
| **Multi-instance support** | The tool is designed for single-instance operators. |

### 8.4 Finalization Decision Framework

```
Can the operator run threadline scan/impact/orphans/diff/graph on their real config and get useful, correct results?
  └── YES → Core promise delivered

Can the operator author meta: blocks and run threadline provenance to validate them?
  └── YES → Provenance promise delivered

Does the operator playbook exist and describe the five core workflows?
  └── YES → Usability bar met

Are all completed phases tagged, documented, and regression-tested?
  └── YES → Governance bar met

If all four → project may be declared finalized.
```

Phase 3 and Phase 4 are explicitly not required for finalization. They are enhancements to a tool that is already operationally useful without them.

---

## 9. Required ADRs and Spec Amendments

### 9.1 ADRs to Create

| ADR | Trigger | Content |
|---|---|---|
| **ADR-001: Golden fixture amendment policy** | Phase 2 modified the fixture without governance | Documents the amendment rules from Section 4 of this blueprint |
| **ADR-002: Provenance pilot results** | After the sleep chain pilot runs | Records whether `meta:` key is HA-safe, what findings surfaced, and whether the convention is ratified for broader adoption |
| **ADR-003: Phase 3 API/recorder boundary** | Before Phase 3 implementation begins | Locks the bounded-query policy, token handling rules, and graceful degradation requirements |

### 9.2 Spec Amendments

| Amendment | Target | Description |
|---|---|---|
| **Section 14.3 tier-B edge count** | `20260310_README_v2.1.md` | Update from 4 to the correct count based on golden fixture reconciliation |
| **Section 14.4 Phase 2 acceptance criteria** | `20260310_README_v2.1.md` | Add criteria 11–15 covering provenance validation on the golden fixture |
| **Section 17 Architecture Changelog** | `20260310_README_v2.1.md` | Add v2.2 entry documenting Phase 2 amendments |

---

## 10. Recommended Implementation Order

This is the complete sequencing from the current state (Phase 2 code exists, not yet tagged) to project finalization.

| Step | Task | Dependency | Estimated Effort |
|---|---|---|---|
| 1 | Golden fixture reconciliation | None | 30 min |
| 2 | Tag v0.2.0 (Phase 2 release) | Step 1 | 30 min |
| 3 | Provenance pilot on sleep chain | Step 2 | 1 hour |
| 4 | Operator playbook | Step 2 | 1 hour |
| 5 | ADR-001 (fixture policy) | Step 1 | 20 min |
| 6 | ADR-002 (pilot results) | Step 3 | 20 min |
| 7 | **Finalization checkpoint** | Steps 1–6 | — |
| 8 | Phase 3: recorder loader | Step 7 | 2 hours |
| 9 | Phase 3: API client | Step 7 | 2 hours |
| 10 | Phase 3: health annotator + CLI | Steps 8–9 | 2 hours |
| 11 | ADR-003 (API/recorder boundary) | Step 7 | 20 min |
| 12 | Phase 3 tests + real-config validation | Step 10 | 1 hour |
| 13 | Tag v0.3.0 (Phase 3 release) | Step 12 | 30 min |
| 14 | **Project finalization** | Step 7 minimum; Step 13 ideal | — |

Step 7 is the earliest point at which the project can be declared finalized. Steps 8–13 are valuable but optional for finalization.

---

## Appendix: Phase Boundary Summary

| Property | Phase 1 | Phase 2 | Phase 3 | Phase 4 |
|---|---|---|---|---|
| **Status** | Frozen (v0.1.0) | Implemented, pre-tag | Not started | Optional |
| **Commands** | scan, impact, orphans, diff, graph | provenance | health | report |
| **Graph topology** | Defined here | Unchanged | Unchanged | Unchanged |
| **Edge creation** | Yes | No | No | No |
| **Node annotation** | No | No (reads existing) | Yes (runtime_state, last_seen) | No |
| **Requires HA runtime** | No | No | Yes (for --api/--recorder) | No |
| **Required for finalization** | Yes | Yes | No | No |
