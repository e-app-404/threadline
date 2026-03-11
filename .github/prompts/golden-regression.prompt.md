---
description: "Run the Threadline test suite with focus on golden fixture and hardening tests, and produce a regression verdict."
mode: "agent"
---

# Golden Fixture Regression Check

Run the Threadline test suite after code changes and produce a clear pass/fail regression verdict.

## Parameters

- `venv_path`: Path to virtual environment (default: `/tmp/threadline-packaging-venv`)
- `changed_files`: Optional comma-separated list of files that were modified (used to select test subset)
- `full_suite`: Run all tests regardless of changed files (default: `false`)

## Instructions

### Step 1: Activate environment

```bash
source ${venv_path}/bin/activate
```

### Step 2: Determine test scope

If `${full_suite}` is true, run everything. Otherwise, select tests based on `${changed_files}`:

| Changed file pattern | Always run | Also run |
|---|---|---|
| `threadline/loader/*` | `test_yaml_loader.py`, `test_golden_fixture.py` | `test_hardening_phase1.py` |
| `threadline/extractor/*` | `test_golden_fixture.py`, `test_hardening_phase1.py` | `test_real_config_hardening.py` |
| `threadline/graph/*` | `test_golden_fixture.py` | `test_hardening_phase1.py` |
| `threadline/output/*` | `test_cli.py`, `test_golden_fixture.py` | — |
| `threadline/cli.py` | `test_cli.py`, `test_golden_fixture.py` | — |
| `threadline/util/*` | `test_real_config_hardening.py`, `test_golden_fixture.py` | `test_hardening_phase1.py` |
| `tests/*` | the modified test file itself | `test_golden_fixture.py` |
| Unknown / not specified | all tests | — |

The golden fixture (`test_golden_fixture.py`) is **always** included regardless of what changed.

### Step 3: Run tests

```bash
pytest -q ${selected_test_files}
```

Capture the full output including pass/fail counts and any failure tracebacks.

### Step 4: Produce verdict

**If all tests pass:**

```
REGRESSION CHECK: PASS
Tests run: N passed
Golden fixture: PASS
Change is safe to proceed.
```

**If any test fails:**

```
REGRESSION CHECK: FAIL
Tests run: N passed, M failed
Failed tests:
  - test_name_1: one-line failure summary
  - test_name_2: one-line failure summary

Likely regression area: [loader | extractor | graph | cli | unknown]
Recommendation: [fix before proceeding | investigate failure | known flaky test]
```

### Step 5: If failures detected

For each failing test:

1. Show the assertion error or traceback (first 10 lines)
2. Identify which source module is likely responsible
3. State whether this is a regression from the current change or a pre-existing failure

### Constraints

- Do not modify source code or test files in this session
- Do not skip or mark tests as expected failures
- The golden fixture is the non-negotiable acceptance gate — if it fails, the change must be fixed before proceeding
