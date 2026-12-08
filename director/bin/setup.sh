#!/usr/bin/env bash
# Idempotent environment setup for DIRECTOR (cloud sessions and routines).
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
python3 -c 'import numpy, PIL, piper' 2>/dev/null || pip install -q -r requirements.txt >/dev/null 2>&1
node -e "require('playwright/package.json')" 2>/dev/null || npm install --no-save --silent playwright@1.56.1 >/dev/null 2>&1
echo "director setup: ok"
