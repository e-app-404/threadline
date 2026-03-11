---
applyTo: "threadline/**/*.py,tests/**/*.py,pyproject.toml"
---

# Changelog Maintenance

When you make functional changes to Threadline source code or tests, you must also update `CHANGELOG.md` at the repository root.

## When to Update

Update the changelog when the change:
- fixes a bug
- adds a new feature or CLI behavior
- changes extraction logic, graph assembly, or normalization rules
- adds or modifies test fixtures
- changes dependencies in `pyproject.toml`

Do NOT update the changelog for:
- whitespace or formatting-only changes
- comment-only changes
- changes to `.github/` customization files
- changes to documentation files (README.md, spec files)

## Changelog Format

The changelog follows [Keep a Changelog](https://keepachangelog.com/) format. Entries go under the `## [Unreleased]` section at the top of the file, grouped by category:

```markdown
## [Unreleased]

### Added
- New feature or capability

### Changed
- Modification to existing behavior

### Fixed
- Bug fix

### Removed
- Removed feature or capability
```

## Entry Style

- One line per change, starting with a verb in past tense
- Reference the affected module or command: `(loader)`, `(extractor)`, `(cli)`, `(graph)`, `(output)`, `(tests)`
- Be specific enough that someone reading the changelog understands what changed without reading the diff

Examples of good entries:
- `- Fixed entity ID normalization to accept hex-prefixed object IDs like sensor.0x... (normalization)`
- `- Added --output-format global CLI option supporting terminal, json, and csv modes (cli)`
- `- Tightened regex fallback to quoted entity-id patterns only, eliminating delta.days false positives (extractor)`

Examples of bad entries:
- `- Updated code` (too vague)
- `- Fixed bug` (no context)
- `- Refactored extractor module to improve code quality` (changelog tracks behavior changes, not code quality)

## Placement

Always place new entries under `## [Unreleased]`. Do not create new version headers — versioning is handled at release time.

If the `## [Unreleased]` section does not exist, create it immediately below the title.
