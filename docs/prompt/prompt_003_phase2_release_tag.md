# Copilot Prompt: Tag the v0.2.0 Phase 2 Release

## Role

You are a release engineer closing out Threadline's Phase 2 milestone. The provenance validator is implemented, tested (55 tests passing), validated against real config, and the golden fixture reconciliation is complete. Your job is to formalize this into a tagged release.

## Authoritative Reference

The frozen spec is at `20260310_README_v2.1.md`. Section 12 defines Phase 2 deliverables as:
- `graph/validator.py`
- `threadline provenance`

## Working Paths

| Path | Purpose | Access |
|---|---|---|
| `/Users/evertappels/actions-runner/Projects/threadline` | Repository root | Read/write |
| `/tmp/threadline-packaging-venv` | Working venv | Activate: `source /tmp/threadline-packaging-venv/bin/activate` |
| `/Volumes/config` | Real HA config | **Read-only** |

## Constraints

- Do not modify any source code in `threadline/` or `tests/`. Documentation and release packaging only.
- Do not push the tag — the user will push manually.
- CHANGELOG must reflect actual implemented behavior, not aspirations.
- If the provenance pilot has been run (i.e., `meta:` blocks exist in the real config and `threadline provenance` produces meaningful results), include those results in the freeze memo. If not, note that the pilot is pending.

## Actions

### Step 1: Final validation gate

```bash
source /tmp/threadline-packaging-venv/bin/activate
pytest -q
threadline --config-dir /Volumes/config provenance
threadline --config-dir /Volumes/config scan
```

If any command fails, **stop and report**. Do not proceed.

Record the exact test count, provenance output, and scan summary.

### Step 2: Finalize CHANGELOG.md

Read the current `CHANGELOG.md`. Restructure:

1. Move everything under `## [Unreleased]` into a new `## [0.2.0] - <today's date>` section.
2. Leave an empty `## [Unreleased]` at the top for future Phase 3 work.
3. Group entries: `### Added`, `### Changed`, `### Fixed`.
4. Verify each entry describes actual implemented behavior.
5. Ensure these Phase 2 capabilities are represented:
   - Provenance validation module (`graph/validator.py`) implementing META-01 through META-04
   - `threadline provenance` command with terminal, JSON, and CSV output
   - Provenance validation test suite (7 tests)
   - Golden fixture reconciliation (if the tier-B count was amended)

### Step 3: Review README.md

Read `README.md` and verify:

1. The `threadline provenance` command is documented alongside the five Phase 1 commands.
2. The description explains what provenance validation does (checks declared `meta:` upstream_sources against extracted dependencies).
3. It does NOT claim Phase 3/4 features exist.
4. The command count is updated (now 6 commands: scan, impact, orphans, diff, graph, provenance).

If any claims don't match reality, fix them.

### Step 4: Update pyproject.toml

Verify and update:
```toml
version = "0.2.0"
```

### Step 5: Create `docs/phase2-freeze-memo.md`

Write a Phase 2 freeze memo with these sections:

**1. Freeze Decision**
- Date: today
- Version: 0.2.0
- Decision: Phase 2 frozen. Provenance validation deliverables complete.

**2. Scope Summary**
- What Phase 2 delivers: `graph/validator.py` with META-01 through META-04, `threadline provenance` command, terminal/JSON/CSV output for provenance findings.
- What is NOT in Phase 2: runtime health (Phase 3), HTML reporting (Phase 4).

**3. Test Evidence**
- Final test count and result (should be 55 passed)
- New tests added in Phase 2: list the 7 provenance validation tests by name
- Golden fixture status: still passing, with any amendments noted

**4. Real-Config Validation Evidence**
- `threadline --config-dir /Volumes/config provenance` output and exit code
- If the provenance pilot was run (meta blocks authored on sleep chain): include the validation results
- If the pilot is pending: note that real-world provenance validation is deferred to a future session

**5. Phase 2 Deliverables Checklist**

| Deliverable | Status | Evidence |
|---|---|---|
| `graph/validator.py` | Complete | 245 lines, implements META-01..04 |
| `threadline provenance` command | Complete | Wired in cli.py, all output formats |
| Provenance terminal formatter | Complete | Added to terminal.py |
| Provenance test suite | Complete | 7 tests in test_provenance_validation.py |
| Golden fixture reconciliation | Complete/Pending | Tier-B count status |

**6. Known Phase 2 Limitations**
- Provenance validation only checks `upstream_sources`, not `downstream_consumers` (by design per spec Section 8.2)
- META-01 has dual implementation (parse-time in extractor + validation-time in validator) — both are correct, logged for future cleanup consideration
- Real config has zero `meta:` blocks unless the provenance pilot has been run

**7. Next Phase**
- Phase 3: runtime health annotation (`loader/recorder_loader.py`, `runtime/api_client.py`, `runtime/health.py`, `threadline health`)
- Per frozen spec Section 12

### Step 6: Update `docs/phase1-freeze-memo.md` (if it exists)

If the Phase 1 freeze memo exists, add a brief note at the bottom:

```markdown
## Phase 2 Status

Phase 2 (provenance validation) was completed and frozen as v0.2.0 on <date>.
See docs/phase2-freeze-memo.md for details.
```

### Step 7: Create the git commit and tag

```bash
git add CHANGELOG.md README.md pyproject.toml docs/
git status  # verify only documentation files are staged

git commit -m "Release v0.2.0 — Phase 2 freeze (provenance validation)

Phase 2 of Threadline is frozen. 55 tests pass. Provenance validator
implements META-01 through META-04. threadline provenance command
supports terminal, JSON, and CSV output. Real-config validated.

See docs/phase2-freeze-memo.md for full evidence trail."

git tag -a v0.2.0 -m "Threadline v0.2.0 — Phase 2 (Provenance Validation)

Adds threadline provenance command for validating declared
meta: upstream_sources against extracted dependency edges.
Implements META-01 (schema), META-02 (completeness),
META-03 (accuracy), META-04 (resolvability).
55 tests passing. Real-config validated."
```

**Do not push.** Show the tag details:

```bash
git log --oneline v0.1.0..v0.2.0
git show v0.2.0 --stat
```

### Step 8: Summary

Report:
1. Files created (paths)
2. Files modified (nature of change)
3. Final test count
4. Final real-config provenance output
5. Tag created (yes/no, tag message)
6. Commit count between v0.1.0 and v0.2.0
7. Reminder to push tag when ready: `git push origin main --tags`
