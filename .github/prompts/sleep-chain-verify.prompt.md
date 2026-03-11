---
description: "Verify the sleep fusion dependency chain in Threadline's extracted graph against the canonical expected topology."
mode: "agent"
---

# Sleep Fusion Chain Verification

Verify that Threadline correctly extracts the canonical sleep fusion dependency chain — the primary semantic validation target for the project.

## Parameters

- `root_entity`: Entity to trace from (default: `binary_sensor.withings_in_bed`)
- `config_dir`: Path to HA config root (default: `/Volumes/config`)
- `graph_json_path`: Path to graph JSON export (default: `/tmp/threadline-smoke-test/graph.json`)
- `venv_path`: Path to virtual environment (default: `/tmp/threadline-packaging-venv`)
- `retained_report_path`: Path for retained verification report (default: `threadline/artifacts/real-config/sleep-chain-verify/VERIFICATION_REPORT.md`)

## Expected Canonical Chain

```
binary_sensor.withings_in_bed
  └─► binary_sensor.evert_sleep_in_bed           (READS_STATE, tier A)
        ├─► binary_sensor.evert_sleep_probably_asleep  (READS_STATE, tier A)
        │     ├─► binary_sensor.evert_sleep_asleep     (READS_STATE, tier A)
        │     │     └─► sensor.evert_sleep_state       (READS_STATE, tier A)
        │     └─► sensor.evert_sleep_confidence        (READS_STATE, tier A)
        └─► sensor.evert_sleep_confidence              (READS_STATE, tier A)
```

Additionally, `binary_sensor.bedroom_occupancy_status` and `sensor.bedroom_presence_confidence` likely feed into the chain as upstream inputs to template sensors.

Source file: `domain/templates/sleep_state.yaml`

## Instructions

### Step 1: Export fresh graph (if needed)

If `${graph_json_path}` does not exist or is stale:

```bash
source ${venv_path}/bin/activate
threadline --config-dir ${config_dir} graph --format json -o ${graph_json_path}
```

### Step 2: Run impact command

```bash
threadline --config-dir ${config_dir} impact ${root_entity}
```

Save the full output.

### Step 3: Programmatic edge extraction

Write a Python script that loads `${graph_json_path}` and extracts ALL edges where source or target is any of:

- `binary_sensor.withings_in_bed`
- `binary_sensor.evert_sleep_in_bed`
- `binary_sensor.evert_sleep_probably_asleep`
- `binary_sensor.evert_sleep_asleep`
- `sensor.evert_sleep_confidence`
- `sensor.evert_sleep_state`
- `binary_sensor.bedroom_occupancy_status`
- `sensor.bedroom_presence_confidence`

For each edge, report: `source`, `target`, `edge_type`, `evidence_tier`, `confidence_score`.

### Step 4: Cross-check against YAML source

Read `${config_dir}/domain/templates/sleep_state.yaml`. For every `states()`, `is_state()`, `state_attr()`, and `is_state_attr()` call in the file, verify a corresponding READS_STATE edge exists in the graph.

### Step 5: Produce verification report

Write the final verification report to `${retained_report_path}`.

| Expected Edge (source → target) | Edge Type | Expected Tier | Found? | Actual Tier | Notes |
|---|---|---|---|---|---|
| evert_sleep_in_bed → withings_in_bed | READS_STATE | A | YES/NO | ... | ... |
| evert_sleep_probably_asleep → evert_sleep_in_bed | READS_STATE | A | YES/NO | ... | ... |
| ... | ... | ... | ... | ... | ... |

Then append:

- **Unexpected edges**: any edges involving chain entities not in the expected topology
- **Missing edges**: expected edges not found, with diagnosis of which extractor should have caught them
- **Impact command assessment**: does the impact tree output match the expected downstream chain?
- **File impact**: list the config files that `file_impact(root_entity)` should return
- **Overall verdict**: PASS (chain fully correct) or FAIL (with specific gaps)

### Constraints

- Read-only access to `${config_dir}`
- Do not modify source code
- All edges must be tier A (Jinja AST extraction). If any chain edge is tier C (regex), flag it as a quality concern.
- Keep temporary graph exports and one-off command captures in `/tmp`; keep retained verification reports in-repo under `threadline/artifacts/real-config/` unless explicitly told otherwise.
