#!/bin/bash
cd "$(dirname "$0")/.."
exec .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --app-dir backend >> logs/backend_8001.log 2>&1
