# Home Assistant Static Analysis Skill

This skill provides domain-specific reference material for Home Assistant YAML, Jinja template extraction, and the Threadline dependency graph model. Use this skill when working on loader, extractor, graph builder, or normalization modules.

## When to Use

- Writing or modifying Jinja AST extraction code (`jinja_ast.py`)
- Writing or modifying regex fallback patterns (`jinja_regex.py`)
- Writing or modifying YAML key extraction (`yaml_keys.py`)
- Working with the `ruamel.yaml` loader and HA include tags
- Debugging entity ID normalization edge cases
- Creating test fixtures that model real HA configuration patterns

## Home Assistant YAML Include Tags

| Tag | Behavior | Ordering |
|---|---|---|
| `!include path` | Inline a single YAML file | N/A |
| `!include_dir_merge_list path` | Load all `.yaml` in directory, merge as list | Alphabetical by filename |
| `!include_dir_merge_named path` | Load all `.yaml`, merge as dict, filename stem = key | Alphabetical, last-wins on duplicates |
| `!include_dir_named path` | Same as merge_named but strict duplicate rejection | Alphabetical |
| `!include_dir_list path` | One list item per file | Alphabetical |
| `!secret key` | Replaced with `__SECRET_key__` placeholder | N/A |
| `!env_var` | Replaced with placeholder | N/A |

Child includes resolve fully before parent merge.

## Jinja Functions That Reference Entities

These are the HA Jinja functions that take an `entity_id` as their first argument. Threadline's AST extractor must handle all of them.

| Function | First Arg | Example |
|---|---|---|
| `states(entity_id)` | entity_id string | `{{ states('sensor.temperature') }}` |
| `is_state(entity_id, value)` | entity_id string | `{% if is_state('binary_sensor.door', 'on') %}` |
| `state_attr(entity_id, attr)` | entity_id string | `{{ state_attr('climate.hvac', 'temperature') }}` |
| `is_state_attr(entity_id, attr, value)` | entity_id string | `{% if is_state_attr('light.x', 'brightness', 255) %}` |
| `expand(entity_or_group)` | entity_id string | `{{ expand('group.all_lights') }}` |

Attribute-form access: `states.domain.object_id.state` (Getattr chain from `states` name node).

### Patterns the AST Cannot Catch (fall through to regex)

- String concatenation: `states('sensor.' ~ device ~ '_battery')`
- Variable indirection: `{% set eid = 'sensor.foo' %}{{ states(eid) }}`
- Entity IDs in Jinja comments
- Entity IDs in non-function string contexts

## Entity ID Format

Canonical format: `domain.object_id`

- Domain: one of ~40 known HA domains (e.g., `sensor`, `binary_sensor`, `automation`, `light`, `switch`, `input_boolean`, `media_player`, `device_tracker`, `group`, `script`, `scene`, `climate`, `cover`, `fan`, `person`, `zone`, `counter`, `timer`, `input_number`, `input_select`, `input_text`, `input_datetime`, `plant`, `select`, `number`, `button`, `calendar`, `camera`, `update`, `vacuum`, `weather`, `water_heater`, `siren`, `lock`, `humidifier`, `remote`, `alarm_control_panel`, `notify`)
- Object ID: lowercase alphanumeric plus underscores. May start with digits.

### Real-World Patterns That Must Be Accepted

| Pattern | Example | Source |
|---|---|---|
| Standard | `binary_sensor.sleeping` | Most entities |
| Hex-prefixed | `sensor.0x7c31fafffef21715_battery` | Zigbee/MQTT devices |
| MAC-style | `device_tracker.00_24_e4_89_bb_ce` | Network devices |
| UUID-derived automations | `automation.d2d8775b_e666_4fb4_976d_02b4d9c5a396` | UI-created automations (hyphens → underscores) |

### Patterns That Are NOT Entity IDs (False Positives)

| Pattern | Why It Matches Regex | How to Avoid |
|---|---|---|
| `delta.days` | `delta` looks like a domain | Only match inside quotes or known HA contexts |
| `datetime.timedelta` | `datetime` is a module | Check against known HA domain list |
| `sensor.current_time_legacy` | Legitimate pattern but may be stale | Let it through — this is an orphan detection job |

## Threadline Edge Taxonomy Quick Reference

### Entity → Entity

| Edge Type | Created By | Evidence |
|---|---|---|
| `READS_STATE` | Jinja `states()`, `is_state()`, etc. | Tier A (AST) or C (regex) |
| `TRIGGERS_ON` | Automation `trigger.entity_id` | Tier A (YAML key) |
| `CALLS_SERVICE` | Automation/script `service.target.entity_id` | Tier A (YAML key) |
| `MEMBER_OF` | Group `entities` list | Tier A (YAML key) |

### ConfigSurface → Entity

| Edge Type | Meaning |
|---|---|
| `DEFINES` | Surface defines/creates the entity |
| `CONTAINS_ENTITY` | Surface structurally contains the entity |
| `REFERENCES` | Surface references entity (catch-all) |

### Entity → ConfigSurface

| Edge Type | Meaning |
|---|---|
| `DEFINED_IN` | Inverse of DEFINES |

## Evidence Tier Quick Reference

| Tier | Score | Source | Trust |
|---|---|---|---|
| A | 1.00 | AST extraction or structural YAML key | High — trust without review |
| B | 0.85 | Declared `meta:` provenance | High — depends on author accuracy |
| C | 0.60 | Regex fallback | Medium — may be false positive |
| D | 0.40 | Runtime-only | Low — investigate |

## Golden Fixture Expected Outcomes

- 14 entity nodes, 5 config surface nodes
- 16 tier-A entity-to-entity edges
- 4 tier-B provenance edges
- 1 orphan: `switch.renamed_entity_old_id`
- Impact for `binary_sensor.withings_in_bed`: 7 downstream entities, 3 files
- All edges in golden fixture are tier A (no tier C)

## Do Not Break These Invariants

1. Two node families only: `EntityNode` and `ConfigSurfaceNode`
2. Edge taxonomy is closed — no new `EdgeType` values
3. Static extraction defines graph topology — runtime cannot modify edges
4. Entity IDs are always normalized before graph insertion
5. `ruamel.yaml` only — never PyYAML
6. Golden fixture must always pass
