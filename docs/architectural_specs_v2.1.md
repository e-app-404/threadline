---
doc_id: "threadline-spec-v2.1"
title: "Threadline — Home Assistant Dependency Graph Auditor"
version: "2.1"
status: "final"
architecture_status: "frozen"
scope: "implementation_specification"

project:
  name: "threadline"
  type: "standalone_cli"
  language: "python"
  primary_command: "threadline"

document_lineage:
  base_spec: "20260310_README_v2.0.md"
  memo_patch: "20260310_README_v2.0-memo.md"
  integration_version: "20260310_README_v2.1.md"
  freeze_round: "final_patch_round"

repository:
  root_package: "threadline"
  repository_name: "threadline"

authors:
  - "Evert Appels"

created: "2026-03-10"
last_updated: "2026-03-10"

tags:
  - home-assistant
  - dependency-graph
  - static-analysis
---

## Home Assistant Dependency Graph Auditor — Threadline Implementation Specification v2.1 FINAL

> Purpose: This document is the canonical architecture specification for implementing the HA Dependency Graph Auditor.
>
> Scope: It defines the complete implementation contract for a standalone CLI that statically analyzes Home Assistant configuration, builds a typed dependency graph, validates integrity, and exports reports.
>
> Status: v2.1 FINAL. This document is implementation-ready, architecture-frozen, and self-contained.

## 1. What This Tool Is

A standalone Python CLI tool that performs static analysis on a Home Assistant configuration directory. It extracts entity references from YAML configuration, Jinja templates, and optional provenance metadata, then builds a directed typed dependency graph. It runs validation checks and produces structured reports.

The tool does not run inside Home Assistant and does not require a running HA instance for core functions.

### 1.1 Deployment Model

| Property | Decision | Rationale |
|---|---|---|
| Runtime | Python 3.11+ standalone CLI | Portable, no HA runtime dependency |
| Installation | `pip install` from local path or git repo | Standard Python packaging |
| Execution context | Terminal (VS Code integrated terminal, iTerm, zsh) | Matches operator workflow |
| Config access | Read-only filesystem access | Works with live mounts, snapshots, git clones |
| Output | Terminal, JSON, DOT | Covers operational and automation use cases |
| State | Stateless per run | No daemon or database required |

### 1.2 What This Tool Is Not

- Not a custom component
- Not an AppDaemon app
- Not a Lovelace card
- Not a runtime event monitor
- Not a style linter

## 2. Actors and User Stories

### 2.1 Primary Actor

The sole actor is the HA instance owner maintaining a domain-organized YAML configuration with complex template and automation dependency chains.

### 2.2 User Stories by Phase

#### Phase 1 (MVP)

| ID | Story | Acceptance Criteria |
|---|---|---|
| US-1 | Impact analysis before editing | `threadline impact ENTITY_ID` prints downstream and upstream impact with file and line provenance |
| US-2 | Orphan detection | `threadline orphans` lists unresolvable entity references grouped by source file |
| US-3 | Full graph export | `threadline graph --format json` exports complete graph model |
| US-4 | Registry diff | `threadline diff` reports referenced-but-unregistered and registered-but-unreferenced entities |
| US-5 | Graph visualization export | `threadline graph --format dot` exports valid Graphviz DOT |

#### Phase 2

| ID | Story | Acceptance Criteria |
|---|---|---|
| US-6 | Provenance validation | `threadline provenance` validates declared `meta.upstream_sources` against extracted edges |
| US-7 | Confidence-aware reporting | All edges carry evidence tier and extraction method metadata |

#### Phase 3

| ID | Story | Acceptance Criteria |
|---|---|---|
| US-8 | Runtime health annotation | `threadline health --api` annotates nodes with current state only |
| US-9 | Recorder health annotation | `threadline health --recorder` annotates nodes with last-seen data only |

#### Phase 4 (Optional)

| ID | Story | Acceptance Criteria |
|---|---|---|
| US-10 | Interactive HTML reporting | `threadline report` generates an interactive HTML report backed by the same graph model |

## 3. CLI Interface

### 3.1 Top-Level Command

```bash
threadline [OPTIONS] COMMAND [ARGS]
```

Global options:

| Option | Default | Purpose |
|---|---|---|
| `--config-dir PATH` | `.` | Path to HA config root |
| `--registry PATH` | `<config-dir>/.storage/core.entity_registry` | Override registry path |
| `--output-format` | `terminal` | `terminal`, `json`, `csv` |
| `--verbose, -v` | off | Increase extraction detail logs |
| `--quiet, -q` | off | Suppress non-essential output |

### 3.2 Commands by Phase

```bash
# Phase 1
threadline scan
threadline impact ENTITY_ID
threadline orphans
threadline diff
threadline graph --format json|dot

# Phase 2
threadline provenance

# Phase 3
threadline health [--api] [--recorder]

# Phase 4 (optional)
threadline report [--entity ENTITY_ID]
```

### 3.3 Verbose Confidence Display

When verbose mode is enabled, `impact`, `orphans`, and `graph` output may include edge confidence scores.

## 4. Architecture

### 4.1 Module Layout

```text
threadline/
├── __init__.py
├── __main__.py
├── cli.py
├── config.py
├── loader/
│   ├── __init__.py
│   ├── yaml_loader.py
│   ├── registry_loader.py
│   └── recorder_loader.py          # Phase 3
├── extractor/
│   ├── __init__.py
│   ├── jinja_ast.py
│   ├── jinja_regex.py
│   ├── yaml_keys.py
│   ├── provenance.py               # Parsed in MVP, validated in Phase 2
│   └── entity_ref.py
├── graph/
│   ├── __init__.py
│   ├── builder.py
│   ├── model.py
│   ├── queries.py
│   └── validator.py                # Phase 2
├── output/
│   ├── __init__.py
│   ├── terminal.py
│   ├── json_export.py
│   └── dot_export.py
└── runtime/
    ├── __init__.py
    ├── api_client.py               # Phase 3
    └── health.py                   # Phase 3
```

### 4.2 Data Flow

```text
Config tree + registry
  -> HA-aware include-resolved YAML loading (ruamel.yaml)
  -> Extraction pipeline (yaml keys + Jinja AST + regex fallback + provenance parse)
  -> Typed graph assembly (Entity + ConfigSurface families)
  -> Queries and validators
  -> Terminal / JSON / DOT outputs
```

### 4.3 Graph Engine Usage Contract

`DependencyGraph` is the canonical in-memory data model.

`networkx` is used only for graph traversal and algorithms, including:

- cycle detection
- impact traversal
- dependency path queries

The canonical graph representation must not depend on networkx internal structures.

## 5. Core Data Model

### 5.1 Evidence Tier

```python
class EvidenceTier(str, Enum):
    A = "A"  # Structural or AST extracted
    B = "B"  # Declared provenance metadata
    C = "C"  # Regex fallback
    D = "D"  # Runtime-only annotation evidence
```

### 5.2 Source Location

```python
@dataclass(frozen=True)
class SourceLocation:
    file_path: Path
    line: int | None
    column: int | None
    context_type: str
```

### 5.3 ReferenceEvidence (new canonical evidence model)

```python
@dataclass(frozen=True)
class ReferenceEvidence:
    entity_id: str
    source_location: SourceLocation
    extraction_method: str
    evidence_tier: EvidenceTier
    raw_match: str | None = None
```

This model is canonical for edge-level evidence attribution. It enables:

- explicit evidence tier classification
- deterministic debugging of extraction logic
- confidence scoring and transparent traceability

### 5.4 Node Families

#### EntityNode

```python
@dataclass
class EntityNode:
    node_type: Literal["entity"] = "entity"
    entity_id: str
    domain: str
    platform: str | None = None
    friendly_name: str | None = None
    registered: bool = True
    disabled_by: str | None = None
    area_id: str | None = None

    declared_upstreams: list[str] = field(default_factory=list)
    declared_downstreams: list[str] = field(default_factory=list)

    runtime_state: str | None = None
    last_seen: str | None = None
```

#### ConfigSurfaceNode

```python
@dataclass
class ConfigSurfaceNode:
    node_type: Literal["config_surface"] = "config_surface"
    surface_id: str
    surface_type: str
    file_path: Path | None = None
    defines_entities: list[str] = field(default_factory=list)
```

ConfigSurface identity contract:

- For file-backed surfaces, `surface_id` must equal the relative path from config root.
- Example: `domain/templates/sleep_state.yaml`.
- This guarantees deterministic identities across runs.

### 5.5 Edge Taxonomy

```python
class EdgeType(str, Enum):
    # Entity -> Entity
    READS_STATE = "reads_state"
    TRIGGERS_ON = "triggers_on"
    CALLS_SERVICE = "calls_service"
    MEMBER_OF = "member_of"

    # ConfigSurface -> Entity
    DEFINES = "defines"
    CONTAINS_ENTITY = "contains_entity"
    REFERENCES = "references"

    # Entity -> ConfigSurface
    DEFINED_IN = "defined_in"
```

Notes:

- `CONTAINS_ENTITY` models structural containment (for example, automation entry as contained runtime entity).
- `DEFINES` models explicit definition semantics at file or block level.
- Both may coexist where semantically useful; they do not conflict.

### 5.6 GraphEdge and Graph Container

```python
@dataclass(frozen=True)
class GraphEdge:
    source: str
    target: str
    edge_type: EdgeType
    evidence_tier: EvidenceTier
    confidence_score: float
    references: tuple[ReferenceEvidence, ...]

@dataclass
class DependencyGraph:
    entity_nodes: dict[str, EntityNode]
    surface_nodes: dict[str, ConfigSurfaceNode]
    edges: list[GraphEdge]
    scan_metadata: dict
```

Required graph helper methods:

- `entity_subgraph()`
- `upstream_entities(entity_id)`
- `downstream_entities(entity_id)`
- `defining_surfaces(entity_id)`
- `referencing_surfaces(entity_id)`
- `file_impact(entity_id)`

### 5.7 Graph Model Enhancements

#### DependencyConfidenceScore

Each edge receives a numerical confidence score derived from the highest-quality evidence used to create that edge.

| Evidence Tier | Confidence Score |
| --- | --- |
| A | 1.00 |
| B | 0.85 |
| C | 0.60 |
| D | 0.40 |

Rules:

- If multiple evidence records exist for an edge, the score is the maximum score present.
- The score is computed automatically during graph assembly.
- The score is stored on `GraphEdge` in `confidence_score: float`.
- The score is an analytical helper and never overrides `evidence_tier`.

Purpose:

- debugging extraction reliability
- prioritizing investigation of low-confidence dependencies
- filtering dependency graphs in CLI output
- enabling future confidence-aware reports

## 6. YAML Loading and Include Resolution

### 6.1 Canonical Loader

`ruamel.yaml` in round-trip mode is mandatory.

PyYAML is not used.

### 6.2 LoadedDocument Contract

```python
@dataclass
class LoadedDocument:
    source_file: Path
    parsed: Any  # ruamel CommentedMap/CommentedSeq/scalars
```

### 6.3 Supported Tags

- `!include`
- `!include_dir_merge_list`
- `!include_dir_merge_named`
- `!include_dir_named`
- `!include_dir_list`
- `!secret`
- `!env_var`

### 6.4 Explicit Include Resolution Rules (deterministic)

1. File discovery for directory includes is deterministic and sorted by filesystem name in ascending alphabetical order.
2. `!include_dir_merge_list` merges included files by sorted file order and concatenates list contents in that order.
3. `!include_dir_list` yields one item per included file in sorted order.
4. `!include_dir_merge_named` builds a merged mapping using filename stem as key in sorted order.
5. `!include_dir_named` behaves like named mapping include with strict duplicate key rejection.
6. Duplicate key handling:
   - strict contexts (`!include_dir_named`) raise an error on duplicate keys
   - merge contexts (`!include_dir_merge_named`) use last-wins by sorted load order
7. Nested include precedence:
   - child includes resolve fully before parent merge
   - parent merge rules then apply on fully-resolved child payloads
8. Source provenance:
   - every merged node retains attributable source file and line context (from ruamel node metadata)

Critical parity rule:

`!include_dir_merge_list` must follow filesystem alphabetical ordering.

## 7. Extraction Pipeline

### 7.1 Pass 1: Structural YAML Key Extraction

Extract entity references from known HA structural keys, including:

- trigger `entity_id`
- condition `entity_id`
- service target `entity_id`
- group/list `entities`

Output evidence tier: A.

### 7.2 Pass 2: Template Extraction Architecture

The template extraction layer is explicitly two-tier:

1. AST extraction (authoritative)
2. Regex fallback (supplementary)

#### 7.2.1 AST Extraction Layer (authoritative when parseable)

Primary patterns to support with AST extraction:

- `states('entity_id')`
- `is_state('entity_id', ...)`
- `state_attr('entity_id', ...)`
- `is_state_attr('entity_id', ...)`
- attribute form: `states.domain.object_id.*`
- `expand('group_or_entity')`

When function argument values are statically-resolvable literal strings, produce tier-A evidence.

#### 7.2.2 Regex Fallback Layer

Regex fallback must capture references not yet supported in AST matching, including common HA helper functions and string-embedded references:

- `device_attr(...)`
- `area_entities(...)`
- `integration_entities(...)`
- dynamic string patterns missed by AST

Regex-only captures are tier-C and must be deduplicated against AST evidence.

### 7.3 Pass 3: Provenance Parse (MVP read-only)

Parse `meta:` blocks and emit tier-B `ReferenceEvidence` records.

Validation of provenance declarations is Phase 2.

## 8. Provenance Policy Contract

### 8.1 Allowed Scope

`meta:` may appear in scanned YAML entity definitions (templates, manual automations/scripts, helpers).

`meta:` is not expected for UI-managed `automations.yaml` and `scripts.yaml` entries.

### 8.2 Required and Optional Fields

If `meta:` exists, `upstream_sources` is required and must be a list of entity_ids.

Optional:

- `downstream_consumers`
- `owner`
- `last_reviewed`
- `notes`

### 8.3 Validation Rules

| Rule | Phase | Severity | Description |
|---|---|---|---|
| META-01 | MVP parse-time | Error | `meta:` schema validity (`upstream_sources` list[str]) |
| META-02 | Phase 2 | Warning | extracted tier-A upstream missing from declared upstream_sources |
| META-03 | Phase 2 | Info | declared upstream not found by extractor |
| META-04 | Phase 2 | Warning | declared upstream entity not resolvable in registry |

### 8.4 Rollout

- MVP: parse and attach provenance evidence, no strict validation
- Phase 2: `threadline provenance` validation command
- Phase 3+: optional strict mode for CI

## 9. Graph Assembly and Validation

### 9.1 Node Creation Rules

1. Every extracted entity_id creates/updates an `EntityNode`.
2. Registry-only entities are also added as nodes for diff visibility.
3. Every loaded YAML config surface creates a `ConfigSurfaceNode`.

### 9.2 Edge Creation Rules

1. Entity-to-entity references create typed edges (`READS_STATE`, `TRIGGERS_ON`, `CALLS_SERVICE`, `MEMBER_OF`).
2. Config surfaces defining entities create `DEFINES` and/or `CONTAINS_ENTITY` edges.
3. Config surfaces referencing entities create `REFERENCES` edges.
4. Inverse lookup edges `DEFINED_IN` may be materialized for query convenience.
5. No pseudo-nodes are allowed.
6. Duplicate edges merge by `(source, target, edge_type)` and retain merged evidence; highest confidence tier is retained.

Service-call edge semantics:

- `CALLS_SERVICE` edges are created only when a service invocation references an `entity_id` target.
- Supported action target forms include `target.entity_id` and direct `entity_id` in action data.
- Domain services with no entity target do not create entity edges.

### 9.3 Edge Evidence Merge Policy

When edges collide on `(source, target, edge_type)`, the implementation must:

1. Merge all `ReferenceEvidence` records into a unified tuple.
2. Deduplicate identical evidence records.
3. Preserve `extraction_method` for every evidence record.
4. Preserve full `source_location` metadata.
5. Compute final `evidence_tier` as the highest confidence tier present.
6. Compute final `confidence_score` as the maximum score present.

Example:

- Tier A + Tier C evidence merges to final tier A and confidence score 1.00.

### 9.4 Entity ID Normalization Rules

All entity IDs must be normalized and validated before graph insertion.

Rules:

- convert to lowercase
- strip leading and trailing whitespace
- enforce canonical Home Assistant format `domain.object_id`

Examples:

- valid: `binary_sensor.sleeping`, `light.living_room`
- invalid before normalization or validation: `Binary_Sensor.Sleeping`, light.kitchen (leading whitespace)

Normalization must occur during:

- extraction
- provenance parsing
- registry loading

The graph model must never store mixed-case entity IDs.

### 9.5 Validation Checks

| Check | Trigger | Severity |
|---|---|---|
| Orphan reference | referenced entity absent in registry | Warning |
| Disabled upstream | referenced target has `disabled_by` | Warning |
| Circular dependency | entity subgraph cycle | Error |
| Provenance mismatch | META-02..04 conditions | Info/Warning |
| Unreferenced registry entities | registry entities never referenced | Info |

## 10. Output Layer

### 10.1 MVP Outputs

- Rich terminal output (`scan`, `impact`, `orphans`, `diff`)
- JSON graph export
- DOT graph export

### 10.2 Deferred Output

- Interactive HTML report is deferred to Phase 4 (optional)

## 11. Runtime Correlation Boundary

Static extraction is authoritative for graph topology.

Runtime correlation may annotate nodes only. It may not:

- create edges
- remove edges
- change edge type or tier

Runtime commands are additive and optional.

API client constraint: no broad `/api/states` enumeration; only targeted `/api/states/<entity_id>` for entities already present in the static graph.

## 12. Phased Delivery Plan

### Phase 1 (MVP): Core Graph

Deliverables:

- `config.py`
- `loader/yaml_loader.py` (ruamel-based, include-aware, provenance-ready)
- `loader/registry_loader.py`
- `extractor/yaml_keys.py`
- `extractor/jinja_ast.py`
- `extractor/jinja_regex.py`
- `extractor/provenance.py` (parse-only)
- `extractor/entity_ref.py`
- `graph/model.py`
- `graph/builder.py`
- `graph/queries.py`
- `output/terminal.py`
- `output/json_export.py`
- `output/dot_export.py`
- `cli.py`

### Phase 2: Provenance Validation

Deliverables:

- `graph/validator.py`
- `threadline provenance`

### Phase 3: Runtime Health Annotation

Deliverables:

- `loader/recorder_loader.py`
- `runtime/api_client.py`
- `runtime/health.py`
- `threadline health`

### Phase 4 (Optional): HTML Reporting

Deliverables:

- `output/html_report.py`
- `output/templates/report.html.j2`
- `threadline report`

## 13. Technology Stack

| Component | Choice | Rationale |
|---|---|---|
| Language | Python 3.11+ | Runtime compatibility and tooling |
| CLI | click | Stable command architecture |
| YAML | ruamel.yaml>=0.18 | Native line provenance and robust include handling |
| Template parsing | jinja2 | Native AST support |
| Graph | networkx | In-memory graph operations and traversal |
| Terminal output | rich | Tables, trees, clear interactive CLI UX |
| JSON export | stdlib/manual | Minimal complexity |
| DOT export | manual serializer | Simple and portable |
| Runtime HTTP (Ph3) | httpx | Modern API client |
| Testing | pytest | Fixture-driven test suite |

### 13.1 pyproject.toml baseline

```toml
[project]
name = "threadline"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "click>=8.0",
    "ruamel.yaml>=0.18",
    "jinja2>=3.1",
    "networkx>=3.0",
    "rich>=13.0",
]

[project.optional-dependencies]
runtime = ["httpx>=0.27"]
dev = ["pytest>=8.0", "pytest-cov"]

[project.scripts]
threadline = "threadline.cli:main"
```

## 14. Golden Fixture Acceptance Harness

### 14.1 Fixture Purpose

The golden fixture is the canonical end-to-end acceptance gate for Phases 1 and 2.

It validates:

- include resolution (`!include`, `!include_dir_merge_list`)
- YAML and Jinja extraction
- regex fallback behavior
- provenance parse
- graph assembly with Entity + ConfigSurface nodes
- orphan detection
- impact query correctness
- JSON and DOT export validity
- non-null line provenance

### 14.2 Fixture Layout

```text
tests/fixtures/golden/
├── configuration.yaml
├── automations.yaml
├── domain/
│   ├── templates/
│   │   └── sleep_state.yaml
│   ├── automations/
│   │   └── bedtime.yaml
│   └── helpers/
│       └── input_boolean.yaml
└── .storage/
    └── core.entity_registry
```

### 14.3 Expected Core Outcomes

- Entity nodes: 14
- ConfigSurface nodes: 5
- Tier-A entity-to-entity edges: 16
- Tier-B provenance edges: 4
- Orphans: exactly 1 (`switch.renamed_entity_old_id`)
- Impact for `binary_sensor.withings_in_bed`: exactly 7 downstream entities, file impact exactly 3 files

### 14.4 Acceptance Criteria (must all pass)

1. Node counts match expected values exactly.
2. Edge counts match expected values exactly.
3. Orphan detection has one true positive and no false positives.
4. Impact analysis for `binary_sensor.withings_in_bed` matches expected downstream and file impact.
5. Tier assignment matches expected extraction confidence.
6. Provenance parse creates expected tier-B evidence.
7. JSON export is valid and complete.
8. DOT export is valid Graphviz syntax.
9. Include resolution correctly loads template and UI automation files.
10. At least one output `SourceLocation` includes `domain/templates/sleep_state.yaml` with non-null line.

## 15. Implementation Sequence

1. `config.py`
2. `extractor/entity_ref.py` (includes `ReferenceEvidence`)
3. `graph/model.py`
4. `loader/yaml_loader.py` (ruamel + include constructors + line provenance)
5. `loader/registry_loader.py`
6. `extractor/yaml_keys.py`
7. `extractor/jinja_ast.py`
8. `extractor/jinja_regex.py`
9. `extractor/provenance.py`
10. `graph/builder.py`
11. `graph/queries.py`
12. `output/terminal.py`
13. `output/json_export.py`
14. `output/dot_export.py`
15. `cli.py` and `__main__.py`

## 16. Decisions Log

| Decision | Chosen | Alternatives Considered | Rationale |
|---|---|---|---|
| Deployment model | Standalone CLI | Custom component, AppDaemon, add-on | No HA runtime dependency and best portability |
| YAML loader | ruamel.yaml (round-trip) | PyYAML, hybrid | Native `.lc` provenance support |
| Graph model | Two-family (Entity + ConfigSurface) | Entity-only with pseudo-nodes | Clean semantics and file-impact capability |
| Edge taxonomy | Typed with `CONTAINS_ENTITY` | Defines-only containment | Distinguishes structural containment from definition semantics |
| Extraction strategy | AST + regex fallback | AST-only, regex-only | Highest coverage with controlled confidence |
| Reporting scope | Terminal + JSON + DOT in MVP | HTML in MVP/Phase 2 | Reduces risk and keeps delivery focused |
| Runtime authority | Static-only topology | Runtime-modified graph | Deterministic graph integrity |

## 17. Architecture Changelog

### v2.0

Initial full architecture blueprint.

### v2.1 (memo integration)

Key changes:

- ruamel.yaml loader mandated
- bipartite graph model introduced
- HTML reporting moved to Phase 4
- runtime correlation explicitly optional
- golden fixture acceptance harness defined

### v2.1 Patch Round

Key changes:

- Edge taxonomy expanded with CONTAINS_ENTITY
- deterministic include resolution rules
- AST vs regex extraction architecture clarified
- ReferenceEvidence evidence model introduced

### v2.1 Final Patch Round (Architecture Freeze)

Key changes:

- edge evidence merge policy defined
- entity ID normalization rules introduced
- service-call edge semantics clarified
- networkx usage scope defined
- ConfigSurface identity contract defined
- dependency confidence score model added

This version represents the frozen architectural baseline for implementation.

## 18. Glossary

| Term | Definition |
|---|---|
| Entity reference | Occurrence of an entity_id in YAML/templates/provenance |
| Reference evidence | Structured proof record for one extracted reference |
| Evidence tier | Confidence level A/B/C/D for extracted evidence |
| Config surface | YAML file or logical block where dependency logic is declared |
| Orphan reference | Referenced entity absent in registry |
| Blast radius | Full downstream dependency set for a target entity |
| Static authority | Rule that only static analysis defines graph topology |
