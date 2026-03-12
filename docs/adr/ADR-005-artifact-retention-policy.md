# ADR-005: Artifact Retention Policy

## Status

Accepted-in-principle

## Date

2026-03-12

## Context

Threadline workflows produce many artifacts: ad hoc captures, extraction audits, real-config validation evidence, freeze memos, and release gate records. Existing guidance references both scratch and retained locations, but governance needs one explicit policy to prevent evidence loss and to keep release artifacts repository-controlled.

Recorded existing doctrine:

- /tmp is valid for ephemeral scratch work.
- Retained audit artifacts should live in repository-controlled paths.
- Freeze memos and milestone evidence are required for release gates.

Established governance in this ADR:

- Classification of artifact types as scratch or retained.
- Required retained directory structure and migration expectations.

## Decision

Artifact retention is classified into two classes.

Scratch artifacts (ephemeral):

- Temporary command captures, one-off scripts, intermediate comparisons, and throwaway exports may be written to /tmp.
- Scratch artifacts are non-authoritative and may be deleted at any time.

Retained artifacts (authoritative):

- Audit reports, real-config validation evidence, extraction recall studies, and release gate evidence must be stored in repository-controlled paths.
- Standard retained paths are:
  - threadline/artifacts/audits/
  - threadline/artifacts/real-config/
  - threadline/artifacts/extraction/
- Freeze memos remain under docs/ as release governance records.

Migration rule:

- Any scratch artifact used as release or governance evidence must be copied into an approved retained path before milestone closeout.

## Rationale

Release and governance evidence must be reproducible and reviewable from repository history. Using /tmp for retained evidence creates hidden state and breaks audit continuity.

## Consequences

Positive:

- Evidence survives environment cleanup.
- Governance and release claims are verifiable in-repo.
- Reduces ambiguity for operators and maintainers.

Negative:

- Slightly more file management overhead when promoting scratch artifacts.

Operational impact:

- Milestone closeout checklists must verify evidence promotion from /tmp when applicable.

## Alternatives Considered

1. Keep all artifacts in /tmp and rely on manual external backup.

- Rejected: high risk of evidence loss and weak reviewability.

1. Store everything under docs/.

- Rejected: mixes durable governance docs with high-volume operational artifacts.

1. Use external storage only (outside git).

- Rejected: reduces traceability and increases onboarding friction.

## Open Questions

1. Should a retention horizon policy be added for large generated artifacts to control repository growth?

## Related Artifacts / References

- [docs/architectural_specs_v2.1.md](../architectural_specs_v2.1.md)
- [docs/threadline_post_phase1_blueprint.md](../threadline_post_phase1_blueprint.md)
- [docs/threadline_delivery_plan.md](../threadline_delivery_plan.md)
- [docs/phase1-freeze-memo.md](../phase1-freeze-memo.md)
