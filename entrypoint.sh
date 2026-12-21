#!/bin/sh
set -e

alembic upgrade head
exec uvicorn todo_list_api.main:app --host 0.0.0.0 --port 8000
