#!/bin/sh
set -e

# Wait for Postgres, run migrations, then start the app.
if [ -n "$POSTGRES_HOST" ]; then
  echo "Waiting for database at $POSTGRES_HOST..."
  python - <<'PY'
import os, time, psycopg
for i in range(30):
    try:
        psycopg.connect(host=os.environ["POSTGRES_HOST"], dbname=os.environ["POSTGRES_DB"],
                        user=os.environ["POSTGRES_USER"], password=os.environ["POSTGRES_PASSWORD"]).close()
        break
    except Exception:
        time.sleep(2)
else:
    raise SystemExit("Database not reachable")
PY
fi

python manage.py migrate --noinput

# Copy collected static files into the shared volume Caddy serves from.
if [ -d /app/static_public ]; then
  cp -r /app/staticfiles/. /app/static_public/
fi

exec "$@"
