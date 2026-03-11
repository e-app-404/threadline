# Changelog

## [Unreleased]

## [0.1.0] - 2026-03-11

### Added

- Added Home Assistant-aware YAML loading with `ruamel.yaml`, including `!include`, `!include_dir_merge_list`, `!include_dir_merge_named`, `!include_dir_named`, and `!include_dir_list` support (loader)
- Added entity registry loading with normalization support for numeric-leading IDs, MAC-style IDs, and UUID-derived automation IDs (loader)
- Added three-pass static extraction pipeline combining YAML key extraction, Jinja AST extraction, and conservative regex fallback (extractor)
- Added two-family graph model using `EntityNode` and `ConfigSurfaceNode` with fixed eight-type edge taxonomy and evidence tiers A/B/C/D (graph)
- Added parse-only provenance `meta:` block ingestion in extraction flow for tier-B evidence inputs (extractor)
- Added Phase 1 CLI command surface: `scan`, `impact`, `orphans`, `diff`, and `graph` (cli)
- Added `--output-format` support for `scan`, `impact`, `orphans`, and `diff` with `terminal`, `json`, and `csv` modes (cli)
- Added DOT export via `threadline graph --format dot` for Graphviz workflows (output)
- Added golden fixture acceptance harness and focused hardening coverage for real-config extraction patterns (tests)
- Added acceptance coverage locking `impact` provenance/evidence contract across terminal, JSON, and CSV outputs (tests)

### Changed

- Changed terminal `scan` output to include files scanned plus edge tier and edge type breakdowns for large-config visibility (output)
- Changed terminal `orphans` output to grouped, capped rendering with guidance to use JSON for full results (output)
- Changed terminal `diff` output to summarize unreferenced registry entities by domain count instead of listing every entity (output)

### Fixed

- Fixed template extraction to scan Jinja-bearing strings beyond `state` fields so entity references in template attributes are captured (extractor)
- Fixed YAML key extraction to handle plural automation keys (`triggers`, `conditions`, `actions`) and nested choose/sequence structures (extractor)
- Fixed automation source derivation to fall back from missing automation `id` to normalized `alias` when needed (extractor)
- Fixed `impact` output to include evidence-tier and file:line provenance for terminal, JSON, and CSV modes with multi-reference preservation (cli)
