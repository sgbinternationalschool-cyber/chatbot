#!/usr/bin/env bash
# Runs the browser smoke test against the AUTOMATED-TEST database (apps/api/.env.test).
# Starts its own server on port 4100, creates a throw-away super admin, runs smoke.py, stops the server.
# Requires: built dashboard (npm run build -w apps/web), Python 3 with Playwright + Chromium.
set -euo pipefail
cd "$(dirname "$0")/../.."
PORT_E2E=4100
BASE="http://localhost:${PORT_E2E}"
E2E_EMAIL="e2e.$(date +%s)@sgbs.local"
E2E_PW="Tmp-$(head -c 12 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 14)7a"

set -a; source apps/api/.env.test; set +a
export PORT="${PORT_E2E:-4100}" NODE_ENV=test PUBLIC_CHAT_ORIGINS="${BASE}" ALLOWED_ORIGINS="${BASE}"
export SEED_ADMIN_EMAIL="${E2E_EMAIL}" SEED_ADMIN_PASSWORD="${E2E_PW}"

npm run migrate -w apps/api >/dev/null
npm run seed -w apps/api >/dev/null
# Test data: approve school-confirmed knowledge and eligibility in the TEST database only
(cd apps/api && npx tsx scripts/approve-test-fixtures.ts)

# Own process group, so cleanup stops the server and every child process
setsid bash -c 'cd apps/api && exec npx tsx src/server.ts' > /tmp/sgbs-e2e-server.log 2>&1 &
SERVER=$!
trap 'kill -- -$SERVER 2>/dev/null || true' EXIT
for i in $(seq 1 40); do curl -sf "${BASE}/health" >/dev/null && break; sleep 1; done
curl -sf "${BASE}/health" >/dev/null || { echo "Server did not start – see /tmp/sgbs-e2e-server.log"; exit 1; }

python3 scripts/e2e/smoke.py "${BASE}" "${E2E_EMAIL}" "${E2E_PW}"
