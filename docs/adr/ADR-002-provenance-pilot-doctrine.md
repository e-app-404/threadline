# ADR-002: Provenance Pilot Doctrine and Ratification Path

## Status

Accepted-in-principle

## Date

2026-03-12

## Context

Threadline Phase 2 introduces provenance validation, while provenance annotations in live Home Assistant configuration remain opt-in. The blueprint defines pilot sequencing and success/failure criteria, but governance must explicitly separate execution, evaluation, and ratification so pilot outcomes are not interpreted ambiguously.

Recorded existing doctrine:

- Provenance is optional and must not be required for core graph correctness.
- Live config writes are user-gated; tooling must remain read-only for /Volumes/config.
- Pilot fallback to ADR review exists if meta key compatibility fails.

Established governance in this ADR:

- A three-stage pilot lifecycle with clear authority transitions.
- Ratification criteria and required evidence artifacts.

## Decision

The provenance pilot lifecycle is defined as three distinct stages.

1. Pilot execution:

- Apply provenance annotations only to declared pilot scope.
- Produce reviewable artifacts outside live config first.
- Require human placement of any live config change.

1. Pilot evaluation:

- Evaluate three independent result classes:

- Result class: HA parser/load safety.

- Result class: extractor parse/schema handling.

- Result class: validator semantic findings (META-02, META-03, META-04 with META-01 error semantics).

- Record findings without conflating compatibility failures with semantic mismatch findings.

1. Pilot ratification:

- Ratification requires explicit documentation of outcome and recommendation.
- Ratification outcome options are:

- Ratification option: ratified for broader opt-in use.

- Ratification option: ratified with constraints.

- Ratification option: not ratified (pilot failed; mitigation or alternate design required).

- Ratification is recorded in a dedicated ADR or owner-approved governance note before broad rollout.

## Rationale

Pilot results lose decision value if execution evidence, interpretation, and adoption decision are merged into one informal narrative. A staged lifecycle avoids accidental overreach and keeps provenance adoption evidence-based.

## Consequences

Positive:

- Clear go/no-go decision gate for provenance expansion.
- Better diagnosis when failures occur (compatibility vs extraction/schema vs semantic declarations).
- Stronger audit trail for future maintainers.

Negative:

- Additional documentation overhead for pilot completion.

Operational impact:

- Phase 2 closeout may proceed without full rollout, but broader provenance adoption requires ratification artifacts.

## Alternatives Considered

1. Treat successful command exit as automatic ratification.

- Rejected: command-level success does not prove HA parser compatibility or durable operator workflow.

1. Use informal chat or commit notes as pilot record.

- Rejected: insufficiently durable for release governance.

1. Ratify immediately without pilot.

- Rejected: contradicts risk controls for live-config annotation behavior.

## Open Questions

1. Should ratification require two independent pilot runs on different config snapshots, or is one successful run sufficient for initial adoption?

## Related Artifacts / References

- [docs/architectural_specs_v2.1.md](../architectural_specs_v2.1.md)
- [docs/threadline_post_phase1_blueprint.md](../threadline_post_phase1_blueprint.md)
- [docs/threadline_delivery_plan.md](../threadline_delivery_plan.md)
- [docs/prompt/prompt_002_provenance_pilot.md](../prompt/prompt_002_provenance_pilot.md)
