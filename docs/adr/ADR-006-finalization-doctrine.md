# ADR-006: Finalization Doctrine

## Status

Proposed

## Date

2026-03-12

## Context

Threadline needs a governance definition of "operationally finalized" that does not reopen frozen Phase 1 architecture and does not require optional later-phase enhancements. The blueprint and delivery plan define a practical closeout gate, but this doctrine must be captured as a durable decision artifact.

Recorded existing doctrine:

- Phase 1 architecture is frozen and remains authoritative.
- Phase 2 provenance capability is required for operational maturity.
- Phase 3 runtime health is valuable but not mandatory for finalization.

Established governance in this ADR:

- Formal finalization criteria and required evidence.
- Explicit list of acceptable deferred scope at finalization.

## Decision

Threadline may be declared operationally finalized when all mandatory conditions are satisfied:

1. Core static workflow is operational on real config.

- scan, impact, orphans, diff, and graph operate successfully and produce useful outputs.

1. Provenance workflow is operational.

- provenance command exists, works on fixture and real config, and follows current error policy.

1. Governance and operator readiness are complete.

- Operator playbook exists.
- Release tags and freeze memos exist for completed phases.
- README and changelog accurately reflect shipped capabilities.
- ADR governance package exists for key post-freeze controls.

1. Regression and non-regression evidence exists.

- Full regression passes for completed phases.
- No prior-phase behavior regressions are introduced in closeout.

Deferred scope explicitly allowed at finalization:

- Phase 3 runtime health implementation.
- Phase 4 HTML reporting.
- Provenance strict mode.
- Dashboard scanning, trace ingestion, and multi-instance expansion.

This ADR does not authorize redesign of frozen Phase 1 architecture.

## Rationale

Finalization should represent operational maturity for the primary user story, not total feature exhaustion. Requiring all future enhancements would delay closure without improving the core static analysis promise.

## Consequences

Positive:

- Provides a clear and auditable stop point for project closeout.
- Prevents indefinite extension of mandatory scope.
- Preserves optional innovation space in later phases.

Negative:

- Some stakeholders may expect runtime enrichment before calling the project finalized.

Operational impact:

- Finalization claims must cite explicit evidence against this doctrine.

## Alternatives Considered

1. Finalization only after Phase 3 is shipped.

- Rejected: conflicts with current blueprint doctrine and over-constrains closeout.

1. Declare finalization immediately after Phase 1 freeze.

- Rejected: ignores required provenance governance and post-freeze operational documentation.

1. Define finalization as feature-complete across all roadmap items.

- Rejected: roadmap is intentionally open-ended and includes optional phases.

## Open Questions

1. Should finalization decision require an explicit signed checklist document (for example docs/finalization-note.md), or is milestone evidence linkage sufficient?

## Related Artifacts / References

- [docs/architectural_specs_v2.1.md](../architectural_specs_v2.1.md)
- [docs/threadline_post_phase1_blueprint.md](../threadline_post_phase1_blueprint.md)
- [docs/threadline_delivery_plan.md](../threadline_delivery_plan.md)
- [docs/phase1-freeze-memo.md](../phase1-freeze-memo.md)
