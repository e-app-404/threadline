# ADR-004: META-01 Validation Boundary

## Status

Accepted-in-principle

## Date

2026-03-12

## Context

Phase 2 introduced provenance validation and raised concern about duplicated META-01 checking. Current doctrine clarifies that extractor ownership covers raw meta parsing and schema normalization, while validator ownership covers surfacing graph-consumable provenance findings for reporting and exit policy.

Recorded existing doctrine:

- Processing order is loader -> extractor -> builder -> validator -> output.
- Validator operates after graph build and must not mutate topology.
- META-01 is the blocking error class for provenance command exit behavior.

Established governance in this ADR:

- A strict layering contract for where META-01 validation logic resides.
- A prohibition on validator inspection of raw YAML/meta structures.

## Decision

META-01 boundary is defined as parse-time ownership plus validator surfacing.

1. Extractor ownership:

- extractor/provenance.py owns raw meta parsing and schema normalization.
- Malformed or invalid provenance metadata is recorded as parse/schema issues at extraction stage.

1. Validator ownership:

- graph/validator.py consumes normalized extractor outputs and extractor-recorded issues.
- Validator surfaces those issues as META-01 findings for terminal/json/csv outputs and command exit policy.

1. Validator prohibition:

- Validator must not independently parse raw YAML text.
- Validator must not inspect raw meta structures directly.

1. Graph/topology invariant:

- Malformed declarations may be reported and skipped for provenance matching.
- Malformed declarations must not block graph construction and must not mutate topology.

## Rationale

Single ownership of raw parsing avoids divergent validation semantics and duplicated logic. Keeping validator input graph-bound preserves clean layering and predictable behavior.

## Consequences

Positive:

- Eliminates ambiguity around dual META-01 checking concerns.
- Keeps extractor and validator responsibilities testable independently.
- Preserves existing CLI error contract without broad architectural changes.

Negative:

- Validator cannot provide additional raw-structure diagnostics beyond extractor-recorded issues.

Operational impact:

- Future META-01 improvements must start in extractor logic and issue-recording model, not in validator raw YAML inspection.

## Alternatives Considered

1. Make META-01 parse-time only and remove validator surfacing.

- Rejected: loses unified reporting channel and command-level error signaling.

1. Let validator also inspect raw YAML/meta directly.

- Rejected: duplicates responsibility and risks inconsistency with extractor normalization.

1. Move all provenance validation to extractor.

- Rejected: conflicts with current phase boundary where validator performs rule reporting over built graph artifacts.

## Open Questions

None.

## Related Artifacts / References

- [docs/architectural_specs_v2.1.md](../architectural_specs_v2.1.md)
- [docs/threadline_post_phase1_blueprint.md](../threadline_post_phase1_blueprint.md)
- [docs/threadline_delivery_plan.md](../threadline_delivery_plan.md)
- [threadline/extractor/provenance.py](../../threadline/extractor/provenance.py)
- [threadline/graph/validator.py](../../threadline/graph/validator.py)
