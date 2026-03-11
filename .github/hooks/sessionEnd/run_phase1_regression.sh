#!/usr/bin/env bash
#
# Threadline Phase 1 Lightweight Regression Hook
#
# Triggered at session end. Runs a minimal golden fixture regression check
# only if Python files under threadline/ or tests/ were modified during the session.
#
# Design principles:
# - Fast: runs only the golden fixture and loader tests (~5 seconds)
# - Safe: never touches /Volumes/config or any real HA data
# - Quiet: minimal output on success, clear signal on failure
# - Non-blocking: exits cleanly even if venv is missing

set -euo pipefail

VENV_PATH="/tmp/threadline-packaging-venv"
REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || echo '.')"
ARTIFACT_ROOT="$REPO_ROOT/threadline/artifacts/audits/session-end"
RETAINED_LOG="$ARTIFACT_ROOT/phase1-regression.log"

# Check if relevant files were modified (git diff against HEAD)
CHANGED_FILES=$(git diff --name-only HEAD 2>/dev/null || echo "")

HAS_RELEVANT_CHANGES=false
while IFS= read -r file; do
    case "$file" in
        threadline/*.py|tests/*.py)
            HAS_RELEVANT_CHANGES=true
            break
            ;;
    esac
done <<< "$CHANGED_FILES"

if [ "$HAS_RELEVANT_CHANGES" = false ]; then
    echo "[threadline-hook] No Python changes detected. Skipping regression check."
    exit 0
fi

# Check venv exists
if [ ! -f "$VENV_PATH/bin/activate" ]; then
    echo "[threadline-hook] Venv not found at $VENV_PATH. Skipping regression check."
    exit 0
fi

# Activate and run minimal test set
source "$VENV_PATH/bin/activate"

# Keep detailed scratch output in /tmp, retain only concise status summary in-repo.
mkdir -p "$ARTIFACT_ROOT"

echo "[threadline-hook] Running golden fixture regression check..."

RESULT=0
pytest -q \
    "$REPO_ROOT/tests/test_golden_fixture.py" \
    "$REPO_ROOT/tests/test_yaml_loader.py" \
    2>&1 | tail -5 || RESULT=$?

if [ $RESULT -eq 0 ]; then
    echo "[threadline-hook] ✓ Golden fixture regression: PASS"
    echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) PASS golden_fixture" >> "$RETAINED_LOG"
else
    echo "[threadline-hook] ✗ Golden fixture regression: FAIL"
    echo "[threadline-hook] Run 'pytest -v tests/test_golden_fixture.py tests/test_yaml_loader.py' for details."
    echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) FAIL golden_fixture" >> "$RETAINED_LOG"
fi

exit $RESULT
