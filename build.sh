#!/usr/bin/env bash
# Builds and starts the KOTH lab: 1 shared hill + scoreboard.
set -euo pipefail
cd "$(dirname "$0")"

TEAMS="${TEAMS:-alpha,bravo,charlie,delta,echo}"   # comma-separated team names
BIND_IP="${BIND_IP:-}"                              # your LAN IP, e.g. 192.168.50.10

docker compose version >/dev/null 2>&1 || { echo "Docker Compose plugin required." >&2; exit 1; }
[[ "$TEAMS" =~ ^[A-Za-z0-9_,-]+$ ]] || { echo "TEAMS: letters/digits/_/- and commas only" >&2; exit 1; }

if [[ -z "$BIND_IP" ]]; then
  BIND_IP="$(hostname -I | awk '{print $1}')"
  echo "BIND_IP not set; binding to $BIND_IP (LAN only, never 0.0.0.0)."
fi

cat > .env <<ENV
TEAMS=${TEAMS}
BIND_IP=${BIND_IP}
TICK_SECONDS=10
POINTS_PER_TICK=10
PATCH_SECONDS=180
ENV

docker compose up -d --build
echo
echo "KOTH deployed."
echo "Hill:       http://${BIND_IP}:8080"
echo "Scoreboard: http://${BIND_IP}:8090"
echo "Teams:      ${TEAMS}"
echo "Keep this on a private LAN/VPN. Stop with: docker compose down -v"
