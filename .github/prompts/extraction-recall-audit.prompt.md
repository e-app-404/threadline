---
description: "Measure Threadline's extraction recall by comparing graph edges against an independent grep-based ground truth from the real config."
mode: "agent"
---

# Extraction Recall Audit

Build an independent ground truth of entity references from the real HA config using grep/rg, then compare against Threadline's extracted graph to measure recall and identify systematic extraction gaps.

## Parameters

- `config_dir`: Path to HA config root (default: `/Volumes/config`)
- `graph_json_path`: Path to graph JSON export (default: `/tmp/threadline-smoke-test/graph.json`)
- `venv_path`: Path to virtual environment (default: `/tmp/threadline-packaging-venv`)
- `output_dir`: Directory for scratch artifacts (default: `/tmp/threadline-extraction-audit`)
- `retained_output_dir`: Directory for retained audit artifacts (default: `threadline/artifacts/extraction/extraction-recall-audit`)
- `scan_paths`: YAML directories to scan (default: `domain/templates,domain/automations,domain/scripts,domain/sensors,domain/binary_sensors,automations.yaml,scripts.yaml`)

## Instructions

### Step 1: Setup

```bash
source ${venv_path}/bin/activate
mkdir -p ${output_dir}
mkdir -p ${retained_output_dir}
```

Export a fresh graph if `${graph_json_path}` is missing or stale.

### Step 2: Jinja ground truth

Use `rg` or a Python script to extract every literal entity_id argument from these Jinja function calls across all scanned YAML files:

- `states('entity_id')`
- `is_state('entity_id', ...)`
- `state_attr('entity_id', ...)`
- `is_state_attr('entity_id', ...)`
- `expand('entity_id')`

Deduplicate and save as sorted list: `${output_dir}/ground_truth_jinja.txt`

Also produce file-level counts: `${output_dir}/ground_truth_jinja_counts.txt`

### Step 3: YAML key ground truth

Extract every `entity_id` value from automation triggers, conditions, and service action targets. Include both scalar and list forms.

Save as sorted list: `${output_dir}/ground_truth_yaml_keys.txt`

### Step 4: Compare against graph

Write a Python script that:

1. Loads `${graph_json_path}`
2. Collects all tier-A entity-to-entity edges: set of `(source, target)` pairs
3. Collects all unique entity_ids appearing as targets in tier-A edges

Compare against Jinja ground truth:

- **Matched**: entity_id in both ground truth and graph tier-A targets
- **Missing from graph**: in ground truth but not in any tier-A edge target
- **Extra in graph**: in graph tier-A targets but not in Jinja ground truth (expected for YAML key sources — flag but don't treat as error)

Repeat for YAML key ground truth.

Compute:

- Jinja recall: `matched / (matched + missing)`
- YAML key recall: `matched / (matched + missing)`

Save to `${output_dir}/recall_comparison.txt` (scratch) and copy retained output to `${retained_output_dir}/recall_comparison.txt`.

### Step 5: Diagnose misses

For each entity_id missing from the graph:

1. Find the source file and line where it appears
2. Classify the miss:
   - **AST gap**: `jinja_ast.py` doesn't handle this pattern
   - **Regex gap**: regex should catch it but doesn't
   - **Builder gap**: reference extracted but not wired into graph
   - **Loader gap**: file not loaded by include resolver
   - **Out of scope**: dynamic/computed entity_id, no static analysis can catch it

Group misses by category and count each.

Save to `${output_dir}/miss_diagnosis.txt` (scratch) and copy retained output to `${retained_output_dir}/miss_diagnosis.txt`.

### Step 6: Produce report

Create `${retained_output_dir}/RECALL_REPORT.md` with:

1. **Ground Truth Summary**: unique entity_ids found by source (Jinja calls vs. YAML keys)
2. **Recall Metrics**: percentage for each extraction source
3. **Miss Classification**: count by category with specific examples
4. **Top Misses by Impact**: which missed entity_ids appear in the most config files
5. **Recommended Fixes**: ranked list of specific gaps to close, with affected file and nature of fix
6. **Out-of-Scope Misses**: entity references that no static extractor can catch, with explanation

### Constraints

- Read-only access to `${config_dir}`
- Do not modify Threadline source code in this session — this is a measurement pass
- Every claim must cite specific entity_ids and file paths
- If recall is already high (>90%), note that and focus the report on the remaining gaps
- Keep temporary captures/scripts in `${output_dir}` and keep durable report artifacts in `${retained_output_dir}` unless explicitly told otherwise
