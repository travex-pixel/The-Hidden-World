#!/usr/bin/env bash
# SessionStart hook: prepare the environment (cloud only) and tell Claude what
# DIRECTOR is doing. Stdout becomes session context. Never fails the session.
cd "$(git rev-parse --show-toplevel 2>/dev/null || pwd)" || exit 0
[ -f director/bin/director.mjs ] || exit 0
if [ "${CLAUDE_CODE_REMOTE:-}" = "true" ]; then timeout 540 bash director/bin/setup.sh >/dev/null 2>&1 || echo "DIRECTOR: setup.sh failed; run it manually."; fi
echo "DIRECTOR production status (use the /director skill to operate it):"
DIRECTOR_NO_GIT=1 timeout 20 node director/bin/director.mjs status 2>/dev/null | head -20 || true
exit 0
