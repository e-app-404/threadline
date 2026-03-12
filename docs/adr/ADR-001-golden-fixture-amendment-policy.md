# ADR-001: Golden Fixture Amendment Policy

## Status

Proposed

## Date

2026-03-12

## Context

Threadline Phase 1 is frozen under [docs/architectural_specs_v2.1.md](../architectural_specs_v2.1.md). During Phase 2 implementation, the golden fixture provenance declarations were expanded and the expected tier-B-contributed edge count moved from 4 to 6 in tests, creating governance risk if fixture drift is not explicitly controlled.

This ADR is required by the post-Phase-1 blueprint and delivery plan to stabilize release decisions before further Phase 2 and Phase 3 work.

Recorded existing doctrine:

- Frozen acceptance harness exists and remains mandatory.
- Fixture/spec synchronization is required when expected outcomes change.
- Phase release gates require fixture reconciliation before tagging.

Established governance in this ADR:

- Formal ratification rules for post-freeze fixture changes.
- Explicit evidence package and rejection criteria.

## Decision

- Post-freeze fixture amendments are allowed only when the current expected outcome is factually wrong or incomplete.

- Every fixture amendment proposal must include an evidence package containing:

- Evidence package item: the exact failing expectation and file path.

- Evidence package item: ground-truth analysis of the referenced YAML or extraction behavior.

- Evidence package item: a clear statement of whether the defect is in fixture data, test expectation, implementation behavior, or frozen spec text.

- Spec synchronization is mandatory when a fixture amendment changes any acceptance expectation captured in the frozen spec, including Section 14.3 values.

- Fixture corrections must be committed separately from behavioral code changes whenever practical.

- Ratification outcomes are binary:

- Ratification outcome option: ratified, meaning fixture update is accepted, synchronized with spec/changelog, and included in release evidence.

- Ratification outcome option: rejected, meaning fixture update is reverted or replaced by a separate purpose-built fixture for new semantics.

- Phase 2 release tagging is blocked until fixture/spec/test expectations are reconciled.

## Rationale

Without amendment policy, fixture updates can silently change acceptance boundaries and invalidate comparability with frozen Phase 1 claims. The current known provenance/tier-B discrepancy demonstrates this risk directly. Separating fixture commits from behavior commits preserves auditability and supports clean rollback when amendment rationale is weak.

## Consequences

Positive:

- Prevents silent acceptance harness drift.
- Makes release gate evidence legible and reviewable.
- Preserves confidence in frozen Phase 1 guarantees while allowing factual corrections.

Negative:

- Adds process overhead for fixture updates.
- May delay release tagging until reconciliation documentation is complete.

Operational impact:

- Phase 2 closeout must include explicit fixture reconciliation evidence and synchronized spec updates.

## Alternatives Considered

- Keep fixture immutable post-freeze.

- Rejected reason: factual errors cannot be corrected, and known mismatch already exists.

- Allow fixture changes whenever tests need updates.

- Rejected reason: encourages behavior-driven harness drift without architectural justification.

- Keep fixture updates informal in PR narrative only.

- Rejected reason: not durable enough for release governance and later audit.

## Open Questions

1. Should fixture amendment approvals require an explicit owner sign-off marker in commit messages, or is documented rationale in ADR plus linked issue sufficient?

## Related Artifacts / References

- [docs/architectural_specs_v2.1.md](../architectural_specs_v2.1.md)
- [docs/threadline_post_phase1_blueprint.md](../threadline_post_phase1_blueprint.md)
- [docs/threadline_delivery_plan.md](../threadline_delivery_plan.md)
- [tests/fixtures/golden](../../tests/fixtures/golden)
- [tests/test_golden_fixture.py](../../tests/test_golden_fixture.py)
- [CHANGELOG.md](../../CHANGELOG.md)
