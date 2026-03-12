# Copilot Prompt: Reconcile the Golden Fixture Tier-B Edge Count Amendment

## Role

You are a QA engineer reconciling a specification drift introduced during Phase 2 development. The golden fixture's `meta:` declarations and the expected tier-B edge count were modified by Copilot during the provenance validator implementation. Your job is to determine whether the change is factually correct, then bring the frozen spec, the fixture, and the tests back into agreement.

## Context

During the Phase 2 provenance validator implementation, Copilot made two changes to the golden fixture:

1. **Expanded `upstream_sources`** on `binary_sensor.evert_sleep_probably_asleep` in `tests/fixtures/golden/domain/templates/sleep_state.yaml` — added additional entities to the `meta:` block.
2. **Bumped the expected tier-B edge count** in `tests/test_golden_fixture.py` from 4 to 6.

The frozen spec (`20260310_README_v2.1.md`, Section 14.3) states:
> Tier-B provenance edges: 4

This discrepancy needs to be resolved. Either:
- **The spec was wrong**: the original `meta:` blocks were incomplete (they didn't declare all actual upstreams), so the Phase 2 correction is right and the spec should be updated.
- **The Phase 2 change was overzealous**: the original 4-edge expectation was intentional, and the fixture should be reverted.

## Working Paths

| Path | Purpose | Access |
|---|---|---|
| `/Users/evertappels/actions-runner/Projects/threadline` | Repository root | Read/write |
| `tests/fixtures/golden/domain/templates/sleep_state.yaml` | Current (modified) fixture | Read/write |
| `tests/test_golden_fixture.py` | Current (modified) test expectations | Read/write |
| `20260310_README_v2.1.md` | Frozen spec with Section 14.3 | Read/write (if amendment needed) |
| `/tmp/threadline-packaging-venv` | Working venv | Activate before running commands |

## Constraints

- Do not change any validator logic, extractor behavior, or graph assembly code.
- Only reconcile documentation, fixture content, and test expectations.
- All 55 tests must still pass after any changes.
- Update `CHANGELOG.md` if the spec is amended.
- The reconciliation must be evidence-based: show the actual Jinja calls in each template and compare against both the original and modified `meta:` blocks.

## Actions

### Step 1: Retrieve the Phase 1 baseline

Check if the v0.1.0 tag exists:

```bash
git tag -l 'v0.1.0'
```

**If the tag exists**, retrieve the original fixture:

```bash
git show v0.1.0:tests/fixtures/golden/domain/templates/sleep_state.yaml > /tmp/golden-fixture-phase1.yaml
git show v0.1.0:tests/test_golden_fixture.py > /tmp/golden-test-phase1.py
```

**If the tag does not exist**, check git log for the initial commit or use the spec's Section 14.3 expected values as the Phase 1 baseline:
- Tier-B provenance edges: 4
- `evert_sleep_in_bed` meta declares: `binary_sensor.withings_in_bed`, `binary_sensor.bedroom_occupancy_status` (2 upstreams)
- `evert_sleep_probably_asleep` meta declares: `binary_sensor.evert_sleep_in_bed`, `sensor.bedroom_presence_confidence` (2 upstreams)
- Total tier-B edges: 2 + 2 = 4

### Step 2: Read the current (Phase 2 modified) fixture

```bash
cat tests/fixtures/golden/domain/templates/sleep_state.yaml
```

Identify the current `meta:` blocks and count the total declared `upstream_sources` entries across all sensors that have `meta:` blocks.

### Step 3: Ground-truth analysis

For each sensor that has a `meta:` block (either in Phase 1 or Phase 2 version), examine its `state:` template and list every Jinja call that references an entity:

**binary_sensor.evert_sleep_in_bed**:
- Read the `state:` template
- List every `is_state()`, `states()`, `state_attr()` call with its entity_id argument
- These are the factually correct upstreams

**binary_sensor.evert_sleep_probably_asleep**:
- Same analysis

**Any other sensors with meta: blocks added in Phase 2**:
- Same analysis

For each sensor, produce a comparison:

| Sensor | Actual Jinja Upstreams | Phase 1 meta: declared | Phase 2 meta: declared | Correct? |
|---|---|---|---|---|
| evert_sleep_in_bed | [list] | [list] | [list] | which matches actual? |
| evert_sleep_probably_asleep | [list] | [list] | [list] | which matches actual? |

### Step 4: Determine the correct tier-B count

Count: for each sensor with a `meta:` block, one tier-B edge is created per declared `upstream_source` entry. The total tier-B edge count = sum of all `upstream_sources` entries across all `meta:` blocks in the fixture.

State clearly: "The correct tier-B edge count is N because sensors X and Y declare N total upstream sources, and each declaration produces one tier-B edge."

### Step 5: Apply the reconciliation

**If the Phase 2 change is correct** (the original meta blocks were incomplete):

1. Leave the current fixture as-is (it's already correct).
2. Update `20260310_README_v2.1.md` Section 14.3:
   - Change `Tier-B provenance edges: 4` to the correct count
   - Add a note: `(amended in Phase 2 — original fixture meta: blocks were incomplete)`
3. Verify `test_golden_fixture.py` expectations match the corrected count.
4. Add a CHANGELOG entry under `[Unreleased]`:
   ```
   ### Changed
   - Updated spec Section 14.3 tier-B edge count to match corrected golden fixture provenance declarations (spec)
   ```

**If the Phase 2 change was overzealous** (the original 4-edge expectation was intentional):

1. Revert `tests/fixtures/golden/domain/templates/sleep_state.yaml` to the Phase 1 version.
2. Revert the tier-B edge count in `test_golden_fixture.py` back to 4.
3. Add a CHANGELOG entry explaining the revert.

### Step 6: Run full regression

```bash
source /tmp/threadline-packaging-venv/bin/activate
pytest -q
```

All 55 tests must pass. If reverting caused failures in `test_provenance_validation.py`, those tests need their expectations updated too (since they may depend on the expanded fixture).

### Step 7: Produce reconciliation report

State clearly:
1. What the Phase 1 baseline was (original meta blocks and edge count)
2. What Phase 2 changed and why
3. What the ground truth says (actual Jinja references)
4. Which version is correct
5. What was updated (spec, fixture, tests, changelog)
6. Final test count and status
