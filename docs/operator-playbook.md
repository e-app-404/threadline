# Threadline Operator Playbook (Phase 1)

This playbook is for Home Assistant operators managing YAML-heavy configs who want fast, repeatable dependency checks before and after changes.

Threadline Phase 1 command set:

- `scan`
- `orphans`
- `diff`
- `impact`
- `graph`

For architecture details, data model, and frozen scope, see `20260310_README_v2.1.md`.

## 1. Quick Start

Run this sequence in order:

```bash
source /tmp/threadline-packaging-venv/bin/activate

# 1) How big is the graph and how noisy is extraction?
threadline --config-dir /Volumes/config scan

# 2) What config references are unresolved in the registry?
threadline --config-dir /Volumes/config orphans

# 3) What is referenced but not registered, and vice versa?
threadline --config-dir /Volumes/config diff

# 4) Blast radius for one entity
threadline --config-dir /Volumes/config impact binary_sensor.withings_in_bed

# 5) Export full graph for deep analysis
threadline --config-dir /Volumes/config graph --format json -o graph.json
```

Use machine-readable output when needed:

```bash
threadline --config-dir /Volumes/config --output-format json scan
threadline --config-dir /Volumes/config --output-format json impact binary_sensor.withings_in_bed
threadline --config-dir /Volumes/config --output-format csv diff
```

## 2. Understanding the Output

### `scan`

What it tells you:

- `Entity nodes`: HA entities known to Threadline graph.
- `Config surface nodes`: YAML files/surfaces scanned.
- `Edges`: dependency links between nodes.
- `Edge tiers`: extraction confidence mix (A/B/C/D).

How to interpret tiers quickly:

- Mostly tier A: excellent, structural/AST extraction dominates.
- Noticeable tier C: regex fallback is carrying more of the load; review if unexpected.

Representative output:

```text
Threadline Scan Summary
Metric                Value
Config dir            /Volumes/config
Files scanned         20
Entity nodes          1647
Config surface nodes  20
Edges                 326
Edge tiers            A=323 B=0 C=3 D=0
```

### `orphans`

What an orphan means:

- Entity is referenced in config but cannot be resolved in current registry snapshot.

How to read it:

- Grouped by source file.
- Each row includes entity id, line (if known), and evidence tier.

Tier interpretation:

- Tier A orphan: high confidence real reference to a missing entity.
- Tier C orphan: likely real, but can be false positive if regex matched a non-entity dotted token.

Representative output:

```text
Orphan References (6 total)
/Volumes/config/domain/automations/ha_sysadmin.yaml
  input_boolean.debug_system_log_events   -   A
/Volumes/config/domain/templates/time_logic.yaml
  sensor.current_time_legacy              -   C
  sensor.current_time_legacy              1   A
  sensor.time                             1   A
```

### `diff`

Two halves:

- `Referenced but not registered`: high-signal issues to fix first.
- `Registered but not referenced`: often large and expected on integration-heavy systems.

Why large unreferenced counts are normal:

- Many UI-created hardware entities exist in the registry but are never referenced directly in YAML.

Representative output:

```text
Referenced but not registered (5)
  input_boolean.debug_system_log_events
  sensor.current_time_legacy
  sensor.time
  sun.sun
  zone.home

Registered but not referenced (1562)
  sensor 783
  number 188
  switch 133
```

### `impact <entity_id>`

How to read sections:

- `Upstream Entities`: entities the target depends on.
- `Downstream Entities`: entities that depend on the target (blast radius).
- `Upstream Relations` / `Downstream Relations`: edge-level detail including edge type, evidence tier, and provenance.
- `Impacted Config Surfaces`: files likely needing review if the target changes.

Representative output:

```text
Target entity: binary_sensor.withings_in_bed
Upstream count: 0  Downstream count: 13  File impact: 3

Downstream Relations
Related Entity ... Edge ... Tier ... Provenance
automation.toolkit_core_test_diag_entity_health_snapshot_smoke
  calls_service  A  python_script_toolkit_tests.yaml:107
```

### `graph`

Use cases:

- `--format json`: programmatic analysis, diffing snapshots, feeding other tools.
- `--format dot`: Graphviz rendering.

Representative DOT output:

```text
digraph threadline {
  rankdir="LR";
  "automation.1754097607128" [shape=ellipse, label="automation.1754097607128", color="steelblue"];
  ...
}
```

Render DOT:

```bash
dot -Tsvg -o graph.svg graph.dot
```

## 3. Triage Decision Tree for Orphan Findings

When `orphans` reports an entity:

1. Is it a typo?
- Compare against the registry entity id exactly.
- Fix the YAML reference in the file reported.

2. Was the entity renamed?
- HA renames can leave stale IDs behind.
- Use source file + line from report to update old names.

3. Is this a config-entry-created entity?
- If yes, the reference can be valid while the entity is temporarily unavailable/disabled.
- Check HA Entities page state and enabled/disabled flags.

4. Is the orphan tier C?
- Open the reported location.
- If it is a non-entity dotted token in Jinja/math logic, treat as false positive.

5. Is the integration currently not loaded?
- If integration is down/disabled, registry entries may be absent while YAML still references them.
- This is a real risk and should be fixed or mitigated.

## 4. Canonical Operator Workflows

### Workflow A: Pre-Edit Impact Check

Before changing templates, automations, or helpers:

```bash
threadline --config-dir /Volumes/config impact <entity_id>
threadline --config-dir /Volumes/config impact binary_sensor.withings_in_bed
```

Operator rule:

- Treat every downstream entity as potentially affected.
- Use file impact list to focus review and post-change checks.

### Workflow B: Post-Change Regression Check

After YAML edits:

```bash
threadline --config-dir /Volumes/config scan
threadline --config-dir /Volumes/config orphans
threadline --config-dir /Volumes/config diff
```

Operator rule:

- Compare orphan count before/after changes.
- New orphan rows usually mean stale references introduced by the edit.

### Workflow C: Periodic Health Sweep

Weekly or monthly:

```bash
threadline --config-dir /Volumes/config scan
threadline --config-dir /Volumes/config orphans
threadline --config-dir /Volumes/config diff
threadline --config-dir /Volumes/config graph --format json -o ~/threadline-audits/$(date +%Y%m%d)/graph.json
threadline --config-dir /Volumes/config impact binary_sensor.withings_in_bed
threadline --config-dir /Volumes/config impact sensor.evert_sleep_state
```

Operator rule:

- Keep timestamped graph JSON exports and compare between runs.

## 5. Saving Audit Artifacts

Suggested layout:

```text
~/threadline-audits/
├── 20260311/
│   ├── scan.txt
│   ├── orphans.txt
│   ├── diff.json
│   ├── graph.json
│   └── impact-withings.txt
└── 20260318/
```

Capture commands:

```bash
AUDIT_DIR=~/threadline-audits/$(date +%Y%m%d)
mkdir -p "$AUDIT_DIR"
threadline --config-dir /Volumes/config scan > "$AUDIT_DIR/scan.txt"
threadline --config-dir /Volumes/config orphans > "$AUDIT_DIR/orphans.txt"
threadline --config-dir /Volumes/config --output-format json diff > "$AUDIT_DIR/diff.json"
threadline --config-dir /Volumes/config graph --format json -o "$AUDIT_DIR/graph.json"
threadline --config-dir /Volumes/config impact binary_sensor.withings_in_bed > "$AUDIT_DIR/impact-withings.txt"
```

## 6. Troubleshooting

| Symptom | Likely Cause | Resolution |
| --- | --- | --- |
| Invalid normalized entity_id error | Unusual entity id shape from integration data | Update to latest Threadline Phase 1 build with normalization hardening |
| Automation entity not found in graph | UI-created automation id canonicalization mismatch expectation | Check automation entity naming and run `impact` using normalized id |
| False positive orphan from dotted token | Regex fallback matched non-entity dotted string | Inspect source line; ignore/report if clearly non-entity expression |
| Very high registered-but-unreferenced count | Hardware/UI-heavy installation | Expected; prioritize referenced-but-unregistered list |
| Impact shows no upstream/downstream | Registry entity with no YAML dependency edges | Expected for many hardware entities |
| Command exits with file error | Include or YAML shape issue | Re-run with `--verbose` and inspect failing file path |

## 7. Further Reading

- Frozen architecture spec: `20260310_README_v2.1.md`
- Release notes and fixes: `CHANGELOG.md`
- If behavior looks wrong, capture command + output + source file context before triage.
