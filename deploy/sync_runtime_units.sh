#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/opt/smartxflow}"
SYSTEMD_DIR="${SYSTEMD_DIR:-/etc/systemd/system}"

as_root() {
  if [ "$(id -u)" -eq 0 ]; then
    "$@"
  else
    sudo -n "$@"
  fi
}

required=(
  "$APP_DIR/deploy/systemd/smartxflow-web.service"
  "$APP_DIR/deploy/systemd/smartxflow-scraper.service"
  "$APP_DIR/deploy/systemd/smartxflow-alarm.service"
  "$APP_DIR/deploy/systemd/smartxflow-live.service"
  "$APP_DIR/deploy/systemd/smartxflow-poly.service"
  "$APP_DIR/deploy/systemd/smartxflow-predictor-orchestrator.service"
  "$APP_DIR/deploy/systemd/smartxflow-base-worker.service"
  "$APP_DIR/deploy/systemd/smartxflow-base-guarded-recovery.service"
  "$APP_DIR/deploy/systemd/smartxflow-base-guarded-recovery.timer"
  "$APP_DIR/deploy/systemd/smartxflow-base-fixture-discovery.service"
  "$APP_DIR/deploy/smartxflow-sinyal.service"
  "$APP_DIR/deploy/systemd/smartxflow-learning-archive-prematch.service"
  "$APP_DIR/deploy/systemd/smartxflow-learning-archive-prematch.timer"
  "$APP_DIR/deploy/systemd/smartxflow-learning-archive-postmatch.service"
  "$APP_DIR/deploy/systemd/smartxflow-learning-archive-postmatch.timer"
  "$APP_DIR/deploy/systemd/smartxflow-league-averages.service"
  "$APP_DIR/deploy/systemd/smartxflow-league-averages.timer"
  "$APP_DIR/deploy/systemd/smartxflow-draw-flow-shadow.service"
  "$APP_DIR/deploy/systemd/smartxflow-draw-flow-shadow.timer"
  "$APP_DIR/deploy/systemd/smartxflow-under-radar.service"
  "$APP_DIR/deploy/systemd/smartxflow-under-radar.timer"
)

for path in "${required[@]}"; do
  if [ ! -f "$path" ]; then
    echo "UNIT SYNC STOP: missing tracked unit $path" >&2
    exit 1
  fi
done

# Never elevate an arbitrary shell. Each privileged operation is explicit and
# non-interactive so missing sudo policy fails closed rather than hanging.
as_root /usr/bin/install -m 0644 "$APP_DIR/deploy/systemd/smartxflow-web.service" "$SYSTEMD_DIR/smartxflow-web.service"
as_root /usr/bin/install -m 0644 "$APP_DIR/deploy/systemd/smartxflow-scraper.service" "$SYSTEMD_DIR/smartxflow-scraper.service"
as_root /usr/bin/install -m 0644 "$APP_DIR/deploy/systemd/smartxflow-alarm.service" "$SYSTEMD_DIR/smartxflow-alarm.service"
as_root /usr/bin/install -m 0644 "$APP_DIR/deploy/systemd/smartxflow-live.service" "$SYSTEMD_DIR/smartxflow-live.service"
as_root /usr/bin/install -m 0644 "$APP_DIR/deploy/systemd/smartxflow-poly.service" "$SYSTEMD_DIR/smartxflow-poly.service"
as_root /usr/bin/install -m 0644 "$APP_DIR/deploy/systemd/smartxflow-predictor-orchestrator.service" "$SYSTEMD_DIR/smartxflow-predictor-orchestrator.service"
# Copy only: the activation workflow verifies DB gates and removes the old
# temporary Base unit before enabling/starting this unit independently.
as_root /usr/bin/install -m 0644 "$APP_DIR/deploy/systemd/smartxflow-base-worker.service" "$SYSTEMD_DIR/smartxflow-base-worker.service"
# Recovery remains gated until exact SHA activation and a 30-minute cooling proof.
as_root /usr/bin/install -m 0644 "$APP_DIR/deploy/systemd/smartxflow-base-guarded-recovery.service" "$SYSTEMD_DIR/smartxflow-base-guarded-recovery.service"
as_root /usr/bin/install -m 0644 "$APP_DIR/deploy/systemd/smartxflow-base-guarded-recovery.timer" "$SYSTEMD_DIR/smartxflow-base-guarded-recovery.timer"
# Installed but not auto-enabled until the explicit main-SHA activation gate.
as_root /usr/bin/install -m 0644 "$APP_DIR/deploy/systemd/smartxflow-base-fixture-discovery.service" "$SYSTEMD_DIR/smartxflow-base-fixture-discovery.service"
as_root /usr/bin/install -m 0644 "$APP_DIR/deploy/smartxflow-sinyal.service" "$SYSTEMD_DIR/smartxflow-sinyal.service"
as_root /usr/bin/install -m 0644 "$APP_DIR/deploy/systemd/smartxflow-learning-archive-prematch.service" "$SYSTEMD_DIR/smartxflow-learning-archive-prematch.service"
as_root /usr/bin/install -m 0644 "$APP_DIR/deploy/systemd/smartxflow-learning-archive-prematch.timer" "$SYSTEMD_DIR/smartxflow-learning-archive-prematch.timer"
as_root /usr/bin/install -m 0644 "$APP_DIR/deploy/systemd/smartxflow-learning-archive-postmatch.service" "$SYSTEMD_DIR/smartxflow-learning-archive-postmatch.service"
as_root /usr/bin/install -m 0644 "$APP_DIR/deploy/systemd/smartxflow-learning-archive-postmatch.timer" "$SYSTEMD_DIR/smartxflow-learning-archive-postmatch.timer"

as_root /usr/bin/install -m 0644 "$APP_DIR/deploy/systemd/smartxflow-league-averages.service" "$SYSTEMD_DIR/smartxflow-league-averages.service"
as_root /usr/bin/install -m 0644 "$APP_DIR/deploy/systemd/smartxflow-league-averages.timer" "$SYSTEMD_DIR/smartxflow-league-averages.timer"

as_root /usr/bin/install -m 0644 "$APP_DIR/deploy/systemd/smartxflow-draw-flow-shadow.service" "$SYSTEMD_DIR/smartxflow-draw-flow-shadow.service"
as_root /usr/bin/install -m 0644 "$APP_DIR/deploy/systemd/smartxflow-draw-flow-shadow.timer" "$SYSTEMD_DIR/smartxflow-draw-flow-shadow.timer"
as_root /usr/bin/install -m 0644 "$APP_DIR/deploy/systemd/smartxflow-under-radar.service" "$SYSTEMD_DIR/smartxflow-under-radar.service"
as_root /usr/bin/install -m 0644 "$APP_DIR/deploy/systemd/smartxflow-under-radar.timer" "$SYSTEMD_DIR/smartxflow-under-radar.timer"

as_root /bin/systemctl daemon-reload
as_root /bin/systemctl enable \
  smartxflow-web.service \
  smartxflow-scraper.service \
  smartxflow-alarm.service \
  smartxflow-live.service \
  smartxflow-poly.service \
  smartxflow-predictor-orchestrator.service \
  smartxflow-learning-archive-prematch.timer \
  smartxflow-learning-archive-postmatch.timer

as_root /bin/systemctl enable --now smartxflow-league-averages.timer

echo "UNIT_SYNC_OK"
