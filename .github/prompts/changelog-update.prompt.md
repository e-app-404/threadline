---
description: "Generate or update CHANGELOG.md entries from recent code changes in the Threadline repository."
mode: "agent"
---

# Update Changelog

Review recent code changes in the Threadline repository and produce properly formatted changelog entries.

## Parameters

- `scope`: What to diff against (default: `HEAD` for uncommitted changes, or a commit ref like `HEAD~5` for recent commits)
- `changelog_path`: Path to changelog file (default: `CHANGELOG.md`)

## Instructions

### Step 1: Identify changes

Run `git diff ${scope} -- threadline/ tests/ pyproject.toml` to identify what changed.

If there are no changes, report that and stop.

### Step 2: Classify each change

For each modified file, determine:
- **What behavior changed** (not what code changed)
- **Which module is affected**: loader, extractor, graph, cli, output, tests, normalization, config
- **Which category applies**: Added, Changed, Fixed, or Removed

Skip changes that are purely cosmetic (whitespace, comments, formatting).

### Step 3: Draft entries

Write one changelog line per distinct behavioral change, following this format:

```
- <Past-tense verb> <what changed> (<module>)
```

Examples:
- `- Fixed registry loader to continue loading when individual entity IDs fail normalization (loader)`
- `- Added automation UUID-to-entity-id canonicalization for UI-created automations (normalization)`
- `- Changed regex fallback to match quoted entity IDs only, reducing false positives (extractor)`

### Step 4: Update the file

Read the current `${changelog_path}`. Insert the new entries under the `## [Unreleased]` section, grouped by category (Added, Changed, Fixed, Removed). If the section doesn't exist, create it below the file title.

Do not modify existing entries. Do not create version headers. Only append to `## [Unreleased]`.

### Step 5: Show the diff

After updating, show the exact diff of what was added to the changelog so the user can review before committing.
