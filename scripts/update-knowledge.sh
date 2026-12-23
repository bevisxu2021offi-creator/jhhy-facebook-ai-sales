#!/bin/bash
set -eu
cd "$(dirname "$0")/.."

.venv/bin/python - <<'PY'
import httpx,os
from services.bridge.env import load_env
load_env()
httpx.post('http://127.0.0.1:8765/api/refresh',headers={'x-local':'1','x-key':os.getenv('ADMIN_KEY','')}).raise_for_status()
print('已请求刷新，请查看工作台提醒。')
PY
