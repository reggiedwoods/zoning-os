#!/bin/sh
set -e
exec uvicorn --factory app.main:create_app \
  --host 0.0.0.0 --port 4000 \
  --no-access-log --timeout-graceful-shutdown 3 \
  --reload --reload-dir app
