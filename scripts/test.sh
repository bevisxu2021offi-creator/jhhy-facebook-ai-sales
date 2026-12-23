#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
export TEST_MODE=1 SEED=1 PROVIDER=mock
unset DATABASE_URL RESEARCH_URL ADMIN_KEY STAFF_KEY BOT_SECRET MODEL_KEY EXT_KEY RESEARCH_TOKEN
mkdir -p data
(cd apps/dashboard; test -d node_modules || npm ci; ./node_modules/.bin/vite build)
.venv/bin/python -m pytest -q tests
./scripts/extension.sh
npm --prefix apps/dashboard test
node_modules/.bin/tsc --noEmit --target es2022 --moduleResolution bundler --module esnext --skipLibCheck --types chrome apps/chrome-extension/*.ts
export DB="$(mktemp "$PWD/data/test.XXXXXX")"
.venv/bin/python -m uvicorn services.bridge.main:app --port 8766 --host 127.0.0.1 --no-access-log &
pid=$!
trap 'kill "$pid" 2>/dev/null || true; rm -f "$DB"' EXIT
for i in {1..20}; do
  sleep 1
  kill -0 "$pid"
  if curl -fsS http://127.0.0.1:8766/ >/dev/null 2>&1; then break; fi
done
kill -0 "$pid"
node tests/e2e/check.cjs
node tests/e2e/extension.cjs
