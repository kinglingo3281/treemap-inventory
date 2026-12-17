#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
exec python -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --app-dir backend
