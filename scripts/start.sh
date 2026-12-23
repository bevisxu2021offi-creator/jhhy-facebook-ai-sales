#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
umask 077
mkdir -p data
if curl -fsS --max-time 2 http://127.0.0.1:8765/ >/dev/null 2>&1; then echo "8765 已使用";exit 1;fi
if [ ! -x .venv/bin/uvicorn ];then python3 -m venv .venv; .venv/bin/pip install -r requirements.txt; fi
(cd apps/dashboard; test -d node_modules || npm ci; ./node_modules/.bin/vite build)
if command -v launchctl >/dev/null && [ ! -f .env ];then
 launchctl submit -l local.jhhy.sales -o "$PWD/data/out.log" -e "$PWD/data/error.log" -- /bin/bash -c 'cd "$1"; umask 077; exec .venv/bin/python -m uvicorn services.bridge.main:app --host 127.0.0.1 --port 8765 --no-access-log' _ "$PWD"
else
nohup ./scripts/serve.sh >data/server.log 2>&1 </dev/null &
echo $! >data/server.pid
fi
for i in {1..25};do sleep 1;if curl -fsS http://127.0.0.1:8765/ >/dev/null 2>&1;then echo http://127.0.0.1:8765;exit 0;fi;done
tail data/server.log data/error.log 2>/dev/null || true;exit 1
