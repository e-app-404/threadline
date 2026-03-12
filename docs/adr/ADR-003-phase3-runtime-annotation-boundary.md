# ADR-003: Phase 3 Runtime Annotation Boundary

## Status

Proposed

## Date

2026-03-12

## Context

Phase 3 introduces runtime enrichment via API and recorder inputs. The frozen architecture and blueprint both require static extraction to remain the sole authority for graph topology. Governance must lock this boundary before implementation to prevent accidental semantic drift.

Recorded existing doctrine:

- Static extraction is authoritative for topology.
- Runtime data is additive context, not structural truth.
- Core static commands must remain functional without live runtime connectivity.

Established governance in this ADR:

- Hard allowed/forbidden runtime annotation operations.
- Explicit no-exception rule unless future owner-approved doctrine supersedes this ADR.

## Decision

Phase 3 runtime correlation is constrained as follows.

Allowed actions:

- Enrich existing entity nodes with runtime_state.
- Enrich existing entity nodes with last_seen.
- Produce informational and warning output derived from runtime observations.

Forbidden actions:

- Create, remove, or retarget graph edges.
- Change edge types, evidence tiers, or confidence scoring based on runtime observations.
- Reclassify extraction-quality evidence from runtime behavior.
- Require runtime availability for core static command correctness.

Exception policy:

- No exceptions are allowed under current doctrine.
- Any future exception requires a new ADR with explicit owner approval.

## Rationale

Runtime signals are environment-dependent and time-variant, while graph topology is a static model derived from configuration sources. Mixing these responsibilities creates nondeterministic graphs and undermines reproducibility across runs.

## Consequences

Positive:

- Preserves frozen architecture invariants.
- Keeps static graph outputs deterministic and comparable across releases.
- Enables runtime health features without redesigning core model.

Negative:

- Runtime subsystem cannot "fix" extraction misses automatically.
- Some operator requests for runtime-driven topology updates will be deferred.

Operational impact:

- Phase 3 tests must prove no edge mutation before release tagging.

## Alternatives Considered

1. Allow runtime observations to add inferred edges.

- Rejected: violates static-authority principle and breaks reproducibility.

1. Allow runtime observations to upgrade evidence tier.

- Rejected: evidence tier represents extraction method quality, not runtime liveness.

1. Build separate runtime-only topology.

- Rejected for now: adds complexity and blurs user expectations; not needed for current milestones.

## Open Questions

1. Should a future phase support a separate non-canonical "runtime overlay" view that is never merged into canonical topology?

## Related Artifacts / References

- [docs/architectural_specs_v2.1.md](../architectural_specs_v2.1.md)
- [docs/threadline_post_phase1_blueprint.md](../threadline_post_phase1_blueprint.md)
- [docs/threadline_delivery_plan.md](../threadline_delivery_plan.md)
