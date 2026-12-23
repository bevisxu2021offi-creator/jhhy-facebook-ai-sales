#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
umask 077
mkdir -p data
exec .venv/bin/python -m uvicorn services.bridge.main:app --host 127.0.0.1 --port 8765 --no-access-log
