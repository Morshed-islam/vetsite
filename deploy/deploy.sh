#!/usr/bin/env bash
# One-command deploy on the server (no GitHub Actions needed).
#
# First time on the server:
#   git clone https://github.com/Morshed-islam/vetsite.git /opt/vetsite
#   cd /opt/vetsite && cp .env.example .env && nano .env      # fill in real values
#   ./deploy/deploy.sh
#
# Every update after that:
#   cd /opt/vetsite && ./deploy/deploy.sh
#
# Options (environment variables):
#   BRANCH=main          branch to deploy
#   SKIP_BACKUP=1        don't dump the database before deploying
#   DEPLOY_SERVICES="db web"   which services to (re)start (default: all enabled in the compose files)
#   REF=<commit>         deploy a specific commit (rollback), e.g. REF=6f65cc2
set -euo pipefail

# git reset below may rewrite this very file while bash is reading it — run from a temp copy.
if [ -z "${DEPLOY_REEXEC:-}" ]; then
  TMP="$(mktemp)"; cp "$0" "$TMP"
  DEPLOY_REEXEC=1 DEPLOY_APP_DIR="$(cd "$(dirname "$0")/.." && pwd)" exec bash "$TMP" "$@"
fi

APP_DIR="${DEPLOY_APP_DIR}"
cd "$APP_DIR"

BRANCH="${BRANCH:-main}"
DEPLOY_SERVICES="${DEPLOY_SERVICES:-}"   # empty = every service enabled by COMPOSE_FILE / profiles
BACKUP_DIR="$APP_DIR/backups"
export WEB_IMAGE="vetsite:local"   # image is built here, not pulled from a registry

say() { printf '\n\033[1;32m==> %s\033[0m\n' "$*"; }
die() { printf '\n\033[1;31mERROR: %s\033[0m\n' "$*" >&2; exit 1; }

[ -f .env ] || die ".env নেই। প্রথমে: cp .env.example .env && nano .env"
command -v docker >/dev/null || die "Docker ইনস্টল নেই। আগে deploy/server-setup.sh চালান।"
grep -q '^DJANGO_SECRET_KEY=change-me' .env && die ".env-এ DJANGO_SECRET_KEY এখনো 'change-me' — আসল মান দিন।"
grep -q '^POSTGRES_PASSWORD=change-me' .env && die ".env-এ POSTGRES_PASSWORD এখনো 'change-me' — আসল মান দিন।"

PREV_COMMIT="$(git rev-parse --short HEAD)"

TARGET="${REF:-origin/$BRANCH}"
say "GitHub থেকে নতুন কোড আনা হচ্ছে ($TARGET)"
git fetch --quiet origin "$BRANCH"
if ! git diff --quiet || ! git diff --cached --quiet; then
  die "সার্ভারে কোডে হাতে করা পরিবর্তন আছে (git status দেখুন)। সেগুলো সরিয়ে আবার চালান।"
fi
git checkout --quiet "$BRANCH"
git reset --hard --quiet "$TARGET"
NEW_COMMIT="$(git rev-parse --short HEAD)"
echo "   $PREV_COMMIT → $NEW_COMMIT"

if [ "${SKIP_BACKUP:-0}" != "1" ] && docker compose ps --status running --services 2>/dev/null | grep -qx db; then
  say "ডাটাবেস ব্যাকআপ"
  mkdir -p "$BACKUP_DIR"
  PGUSER="$(grep '^POSTGRES_USER=' .env | cut -d= -f2-)"
  PGDB="$(grep '^POSTGRES_DB=' .env | cut -d= -f2-)"
  FILE="$BACKUP_DIR/db-$(date +%F-%H%M%S)-$PREV_COMMIT.sql.gz"
  docker compose exec -T db pg_dump -U "$PGUSER" "$PGDB" | gzip > "$FILE"
  echo "   $FILE"
  find "$BACKUP_DIR" -name 'db-*.sql.gz' -mtime +14 -delete
fi

say "Docker image বানানো হচ্ছে"
docker compose build web

say "সার্ভিস চালু হচ্ছে: ${DEPLOY_SERVICES:-সব}"
# shellcheck disable=SC2086
docker compose up -d --remove-orphans $DEPLOY_SERVICES

say "অ্যাপ চালু হওয়ার অপেক্ষা"
for _ in $(seq 1 30); do
  if docker compose exec -T web python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/healthz')" >/dev/null 2>&1; then
    docker image prune -f >/dev/null
    say "ডিপ্লয় সফল ✅  ($NEW_COMMIT)"
    docker compose ps
    exit 0
  fi
  sleep 2
done

docker compose logs --tail 40 web
die "অ্যাপ চালু হয়নি। উপরের লগ দেখুন। আগের ভার্সনে ফিরতে: REF=$PREV_COMMIT ./deploy/deploy.sh"
