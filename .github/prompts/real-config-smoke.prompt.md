---
description: "Run all Phase 1 Threadline commands against a real Home Assistant config and produce a structured smoke test report."
mode: "agent"
---

# Real-Config Smoke Test

Run the full Threadline Phase 1 command set against a real Home Assistant configuration and produce a structured pass/fail report.

## Parameters

- `config_dir`: Path to HA config root (default: `/Volumes/config`)
- `venv_path`: Path to virtual environment (default: `/tmp/threadline-packaging-venv`)
- `impact_targets`: Comma-separated entity IDs to test with `impact` (default: `sensor.evert_sleep_state,binary_sensor.withings_in_bed,automation.record_ha_restart_time`)
- `output_dir`: Directory for scratch captures (default: `/tmp/threadline-smoke-test`)
- `retained_output_dir`: Directory for retained artifacts (default: `threadline/artifacts/real-config/smoke-test`)

## Instructions

Activate the virtual environment and execute the following commands in order. Capture both stdout and stderr to files in `${output_dir}`. Record the exit code for each.

### Step 1: Setup

```bash
source ${venv_path}/bin/activate
mkdir -p ${output_dir}
mkdir -p ${retained_output_dir}
```

### Step 2: Core commands

Run each command, saving output and exit code:

1. `threadline --config-dir ${config_dir} scan`
2. `threadline --config-dir ${config_dir} orphans`
3. `threadline --config-dir ${config_dir} diff`
4. `threadline --config-dir ${config_dir} graph --format json -o ${output_dir}/graph.json`
5. `threadline --config-dir ${config_dir} graph --format dot -o ${output_dir}/graph.dot`

### Step 3: Impact commands

For each entity in `${impact_targets}`:

1. `threadline --config-dir ${config_dir} impact <entity_id>`

### Step 4: Quick graph stats

If the JSON export succeeded, run a Python snippet to extract:

- `entity_nodes` count
- `surface_nodes` count
- `edges` count
- edges by `edge_type`
- edges by `evidence_tier`

### Step 5: Produce report

Create `${retained_output_dir}/SMOKE_REPORT.md` with:

| Command | Exit Code | Status | Notes |
|---|---|---|---|
| scan | 0/1 | PASS/FAIL | first line of error if failed |
| orphans | 0/1 | PASS/FAIL | ... |
| diff | 0/1 | PASS/FAIL | ... |
| graph json | 0/1 | PASS/FAIL | file size if created |
| graph dot | 0/1 | PASS/FAIL | file size if created |
| impact &lt;entity&gt; | 0/1 | PASS/FAIL | per target |

Then append:

- **Graph stats** (if available)
- **Blocking issues**: any command with exit 1
- **Regressions vs. last known good**: if a previously passing command now fails
- **Non-blocking observations**: warnings, unexpected counts, large orphan lists

### Constraints

- `/Volumes/config` is **read-only** — never write to it
- Do not modify any source code in this session
- This is a diagnostic pass, not a fix session
- Classify every failure as: confirmed regression, new discovery, or known limitation
- Keep temporary command captures in `${output_dir}` and store retained reports/artifacts in `${retained_output_dir}` unless explicitly told otherwise
