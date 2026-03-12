# Copilot Prompt: Author the Provenance Pilot on the Sleep Chain

## Role

You are a Home Assistant configuration engineer authoring the first real-world provenance annotations for Threadline. The Phase 2 provenance validator is implemented and tested against fixtures. Now you're annotating the actual sleep fusion template sensors in the live HA config, then validating the annotations with `threadline provenance`.

## Context

The provenance convention uses a `meta:` YAML block inside template sensor definitions. HA's YAML loader ignores unknown keys, so `meta:` is harmless to HA. Threadline's extractor reads it and emits tier-B evidence. The Phase 2 validator cross-checks declared upstreams against extracted tier-A edges.

The five sleep fusion template sensors live in `/Volumes/config/domain/templates/sleep_state.yaml`. They form a dependency chain:

```
binary_sensor.withings_in_bed
  └─► binary_sensor.evert_sleep_in_bed
        ├─► binary_sensor.evert_sleep_probably_asleep
        │     ├─► binary_sensor.evert_sleep_asleep
        │     │     └─► sensor.evert_sleep_state
        │     └─► sensor.evert_sleep_confidence
        └─► sensor.evert_sleep_confidence
```

The occupancy entities (`binary_sensor.bedroom_occupancy_status`, `sensor.bedroom_presence_confidence`) also likely feed into the chain as additional upstreams.

## Authoritative Reference

- Frozen spec `20260310_README_v2.1.md`, Section 8.2: Required and Optional Fields
- Provenance policy: if `meta:` exists, `upstream_sources` is required (list of entity_ids). Optional fields: `downstream_consumers`, `owner`, `last_reviewed`, `notes`.
- Rollout model: upstreams only in this pilot. Do not add `downstream_consumers`.

## Working Paths

| Path | Purpose | Access |
|---|---|---|
| `/Users/evertappels/actions-runner/Projects/threadline` | Repository root | Read (for running threadline) |
| `/Volumes/config/domain/templates/sleep_state.yaml` | Real sleep template file | **Read first, then user places modified version** |
| `/tmp/threadline-packaging-venv` | Working venv | Activate before running commands |
| `/tmp/threadline-provenance-pilot/` | Output directory for this session | Write |

## Constraints

- Only modify `sleep_state.yaml`. Do not touch other template files in this pilot.
- Do not add `downstream_consumers` — per the provenance policy rollout model, upstreams only.
- The `meta:` block must be placed inside each sensor definition, as a sibling to `name:`, `unique_id:`, and `state:`.
- `upstream_sources` must list exactly the entity_ids that the sensor's `state:` template reads via `states()`, `is_state()`, `state_attr()`, or `is_state_attr()`. No more, no less.
- Do not modify any Threadline source code or tests in this session.
- Do not write directly to `/Volumes/config`. Produce the modified file as a downloadable artifact for the user to review and place manually.

## Actions

### Step 1: Read the current sleep_state.yaml

```bash
cat /Volumes/config/domain/templates/sleep_state.yaml
```

Study the file. For each of the five template sensors, identify:
- The sensor's `name` and `unique_id`
- Every Jinja function call in its `state:` template that references an entity_id
- The exact entity_ids being referenced

Create a reference table:

| Sensor | Jinja Calls | Upstream Entities |
|---|---|---|
| evert_sleep_in_bed | `is_state('binary_sensor.withings_in_bed', ...)`, `is_state('binary_sensor.bedroom_occupancy_status', ...)` | `binary_sensor.withings_in_bed`, `binary_sensor.bedroom_occupancy_status` |
| evert_sleep_probably_asleep | ... | ... |
| evert_sleep_asleep | ... | ... |
| evert_sleep_confidence | ... | ... |
| evert_sleep_state | ... | ... |

### Step 2: Generate the annotated file

Create a modified copy of `sleep_state.yaml` with `meta:` blocks added to each sensor definition. The block must be placed between `unique_id:` and `state:` (or wherever it fits naturally in the YAML structure without breaking HA's parsing).

Format for each block:

```yaml
      meta:
        upstream_sources:
          - entity_id_1
          - entity_id_2
        owner: evert
        last_reviewed: "2026-03-12"
```

Use today's actual date for `last_reviewed`.

Write the complete modified file to `/tmp/threadline-provenance-pilot/sleep_state.yaml`.

### Step 3: Verify the modified file is valid YAML

```bash
python3 -c "
from ruamel.yaml import YAML
yaml = YAML()
with open('/tmp/threadline-provenance-pilot/sleep_state.yaml') as f:
    data = yaml.load(f)
print('Valid YAML. Top-level entries:', len(data))
"
```

If the YAML is malformed, fix it before proceeding.

### Step 4: Diff against original

```bash
diff /Volumes/config/domain/templates/sleep_state.yaml /tmp/threadline-provenance-pilot/sleep_state.yaml
```

The diff should show ONLY the added `meta:` blocks. No other lines should change (no whitespace reformatting, no reordering, no content changes).

### Step 5: Present for user review

Present the modified file as a downloadable artifact. Tell the user:

```
The modified sleep_state.yaml is ready at /tmp/threadline-provenance-pilot/sleep_state.yaml.

Changes: added meta: blocks to all 5 template sensors with upstream_sources declarations.

To deploy:
  cp /tmp/threadline-provenance-pilot/sleep_state.yaml /Volumes/config/domain/templates/sleep_state.yaml

After placing the file:
1. Verify HA loads correctly (check HA logs or restart HA and check the UI)
2. Then tell me to proceed with validation.
```

**STOP HERE and wait for user confirmation before proceeding to Step 6.**

### Step 6: Validate with Threadline (after user confirms placement)

```bash
source /tmp/threadline-packaging-venv/bin/activate

# Run provenance validation
threadline --config-dir /Volumes/config provenance > /tmp/threadline-provenance-pilot/provenance-terminal.txt 2>&1
echo "EXIT: $?"

threadline --config-dir /Volumes/config --output-format json provenance > /tmp/threadline-provenance-pilot/provenance.json 2>&1
echo "EXIT: $?"
```

### Step 7: Analyze results

Parse the JSON output. For each of the five annotated sensors, check:

- **Zero META-02 findings?** (no undeclared upstreams) — if the validator finds an extracted upstream that isn't in your `meta:` block, you missed a reference in Step 1.
- **Zero META-03 findings?** (no stale declarations) — if the validator finds a declared upstream that extraction didn't find, you listed an entity that the template doesn't actually reference.
- **Zero META-04 findings?** (all declared upstreams are in the registry) — if any declared entity isn't registered, it's either a typo or a currently-unavailable integration.

### Step 8: Produce pilot report

Create `/tmp/threadline-provenance-pilot/PILOT_REPORT.md` with:

1. **Annotated Sensors**: table showing each sensor and its declared upstream_sources
2. **Validation Results**: zero-finding confirmation or list of findings with explanations
3. **HA Compatibility**: whether HA loaded the config with `meta:` blocks without errors
4. **Observations**: any surprises — e.g., sensors that reference more entities than expected, or occupancy entities that aren't referenced in the way the canonical chain diagram suggests
5. **Recommendation**: whether to proceed with annotating other template files (appliances_logic.yaml, schedule_logic.yaml, etc.) or whether the convention needs adjustment first
