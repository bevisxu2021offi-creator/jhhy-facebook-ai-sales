#!/bin/bash
cd "$(dirname "$0")/.."
if command -v launchctl >/dev/null && launchctl list local.jhhy.sales >/dev/null 2>&1; then launchctl remove local.jhhy.sales; exit 0; fi
pid=$(cat data/server.pid) || exit 0
if ps -p "$pid" -o command=|grep -q 'uvicorn services.bridge.main:app.*8765';then kill "$pid";fi
