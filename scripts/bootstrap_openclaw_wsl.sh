#!/usr/bin/env bash
set -euo pipefail

LAB_DIR="${OPENCLAW_LAB_DIR:-$HOME/openclaw-remediator-lab}"
OPENCLAW_VERSION="${OPENCLAW_VERSION:-latest}"
OPENCLAW_PORT="${OPENCLAW_PORT:-18789}"
OPENCLAW_SKIP_START="${OPENCLAW_SKIP_START:-0}"
OPENCLAW_SKIP_SYSTEM_PACKAGES="${OPENCLAW_SKIP_SYSTEM_PACKAGES:-0}"
OPENCLAW_NODEJS_MIRROR="${OPENCLAW_NODEJS_MIRROR:-}"
OPENCLAW_NPM_REGISTRY="${OPENCLAW_NPM_REGISTRY:-}"
NVM_VERSION="${NVM_VERSION:-v0.40.3}"
NVM_DIR="${NVM_DIR:-$HOME/.nvm}"
TMPDIR="${TMPDIR:-/tmp}"

expand_user_path() {
  local value="$1"
  if [ "$value" = "~" ]; then
    printf '%s\n' "$HOME"
    return
  fi
  if [[ "$value" == "~/"* ]]; then
    printf '%s/%s\n' "$HOME" "${value#~/}"
    return
  fi
  printf '%s\n' "$value"
}

LAB_DIR="$(expand_user_path "$LAB_DIR")"
NVM_DIR="$(expand_user_path "$NVM_DIR")"

log() {
  printf '==> %s\n' "$*"
}

fail() {
  printf 'ERROR: %s\n' "$*" >&2
  exit 1
}

require_sudo() {
  if [ "$(id -u)" -eq 0 ]; then
    SUDO=""
    return
  fi
  if command -v sudo >/dev/null 2>&1; then
    SUDO="sudo"
    return
  fi
  fail "sudo is required to install system packages inside WSL"
}

install_system_packages() {
  require_sudo
  log "Installing WSL system packages"
  $SUDO apt-get update -y
  DEBIAN_FRONTEND=noninteractive \
    $SUDO apt-get install -y --no-install-recommends \
    curl ca-certificates build-essential git iproute2
}

ensure_nvm_shell_init() {
  if [ ! -f "$HOME/.bashrc" ]; then
    touch "$HOME/.bashrc"
  fi
  if grep -Fq "# openclaw-remediator-nvm" "$HOME/.bashrc"; then
    return
  fi
  cat >>"$HOME/.bashrc" <<'EOF'
# openclaw-remediator-nvm
export NVM_DIR="$HOME/.nvm"
[ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh"
[ -s "$NVM_DIR/bash_completion" ] && . "$NVM_DIR/bash_completion"
# /openclaw-remediator-nvm
EOF
}

install_nvm_and_node() {
  log "Installing nvm and Node.js LTS"
  mkdir -p "$NVM_DIR"
  mkdir -p "$TMPDIR"
  export TMPDIR
  if [ -n "$OPENCLAW_NODEJS_MIRROR" ]; then
    export NVM_NODEJS_ORG_MIRROR="$OPENCLAW_NODEJS_MIRROR"
  fi
  if [ ! -s "$NVM_DIR/nvm.sh" ]; then
    curl -fsSL "https://raw.githubusercontent.com/nvm-sh/nvm/${NVM_VERSION}/install.sh" | bash
  fi
  ensure_nvm_shell_init
  set +u
  # shellcheck source=/dev/null
  . "$NVM_DIR/nvm.sh"
  export NVM_NO_PROGRESS=1
  local candidate
  local attempt
  for candidate in "${OPENCLAW_NODE_VERSION:-22}" "lts/*"; do
    for attempt in 1 2 3; do
      if nvm install "$candidate"; then
        if [ "$candidate" = "lts/*" ]; then
          nvm alias default 'lts/*'
        else
          nvm alias default "$candidate"
        fi
        nvm use default >/dev/null
        set -u
        return
      fi
      log "Node.js install attempt ${attempt} for ${candidate} failed, retrying"
      rm -rf "$NVM_DIR/.cache/bin" "$NVM_DIR/.cache/src"
      sleep 2
    done
  done
  set -u
  fail "Unable to install Node.js via nvm"
}

install_openclaw() {
  log "Installing OpenClaw"
  local registry_args=()
  if [ -n "$OPENCLAW_NPM_REGISTRY" ]; then
    registry_args+=(--registry "$OPENCLAW_NPM_REGISTRY")
  fi
  run_npm_with_git_https install -g "${registry_args[@]}" "openclaw@${OPENCLAW_VERSION}"
  OPENCLAW_RESOLVED_VERSION="$(run_npm_with_git_https view "${registry_args[@]}" "openclaw@${OPENCLAW_VERSION}" version | tail -n 1 | tr -d '\r')"
  OPENCLAW_VERSION_OUTPUT="$(openclaw --version | head -n 1 | tr -d '\r')"
}

create_lab_structure() {
  log "Creating lab directory"
  mkdir -p "$LAB_DIR/logs" "$LAB_DIR/workspace" "$LAB_DIR/home" "$LAB_DIR/state"
  GATEWAY_TOKEN="$(python3 - <<'PY'
import secrets
print(secrets.token_urlsafe(32))
PY
)"
  printf '%s\n' "$GATEWAY_TOKEN" >"$LAB_DIR/gateway.token"
  cat >"$LAB_DIR/openclaw.json" <<EOF
{
  "gateway": {
    "mode": "local",
    "bind": "loopback",
    "port": ${OPENCLAW_PORT},
    "auth": {
      "mode": "token",
      "token": "${GATEWAY_TOKEN}"
    }
  },
  "tools": {
    "deny": [
      "sessions_spawn"
    ]
  },
  "plugins": {}
}
EOF
  cat >"$LAB_DIR/package.json" <<EOF
{
  "name": "openclaw-remediator-lab",
  "private": true,
  "version": "0.0.0",
  "description": "Local validation target for OpenClaw Remediator",
  "dependencies": {
    "openclaw": "${OPENCLAW_RESOLVED_VERSION}"
  }
}
EOF
  (
    cd "$LAB_DIR"
    local registry_args=()
    if [ -n "$OPENCLAW_NPM_REGISTRY" ]; then
      registry_args+=(--registry "$OPENCLAW_NPM_REGISTRY")
    fi
    run_npm_with_git_https install --package-lock-only --ignore-scripts --no-audit --fund=false "${registry_args[@]}"
  )
}

run_npm_with_git_https() {
  GIT_CONFIG_COUNT=2 \
    GIT_CONFIG_KEY_0=url.https://github.com/.insteadof \
    GIT_CONFIG_VALUE_0=ssh://git@github.com/ \
    GIT_CONFIG_KEY_1=url.https://github.com/.insteadof \
    GIT_CONFIG_VALUE_1=git@github.com: \
    npm "$@"
}

write_run_script() {
  cat >"$LAB_DIR/run-openclaw.sh" <<EOF
#!/usr/bin/env bash
set -euo pipefail

LAB_DIR="${LAB_DIR}"
CONFIG_PATH="\$LAB_DIR/openclaw.json"
LOG_DIR="\$LAB_DIR/logs"
PID_FILE="\$LAB_DIR/openclaw.pid"
PORT="${OPENCLAW_PORT}"
NVM_DIR="${NVM_DIR}"

load_runtime() {
  export NVM_DIR="\$NVM_DIR"
  # shellcheck source=/dev/null
  . "\$NVM_DIR/nvm.sh"
  nvm use --silent default >/dev/null 2>&1 || nvm use --silent --lts >/dev/null 2>&1 || true
  export OPENCLAW_HOME="\$LAB_DIR/home"
  export OPENCLAW_STATE_DIR="\$LAB_DIR/state"
  export OPENCLAW_CONFIG_PATH="\$CONFIG_PATH"
}

load_runtime
mkdir -p "\$LOG_DIR"

if [ -f "\$PID_FILE" ]; then
  EXISTING_PID="\$(cat "\$PID_FILE")"
  if kill -0 "\$EXISTING_PID" >/dev/null 2>&1; then
    printf 'OpenClaw already running with PID %s\n' "\$EXISTING_PID"
    exit 0
  fi
  rm -f "\$PID_FILE"
fi

nohup openclaw gateway >"\$LOG_DIR/gateway.stdout.log" 2>"\$LOG_DIR/gateway.stderr.log" < /dev/null &
NEW_PID="\$!"
printf '%s\n' "\$NEW_PID" >"\$PID_FILE"
sleep 6

if ! kill -0 "\$NEW_PID" >/dev/null 2>&1; then
  cat "\$LOG_DIR/gateway.stderr.log" >&2 || true
  exit 1
fi

if command -v ss >/dev/null 2>&1; then
  if ! ss -ltn | grep -Eq "(127\\.0\\.0\\.1|\\[::1\\]):\${PORT}(\\s|$)"; then
    printf 'Gateway is not listening on loopback port %s\n' "\$PORT" >&2
    exit 1
  fi
fi

printf 'OpenClaw started with PID %s\n' "\$NEW_PID"
openclaw gateway status || true
EOF
  chmod +x "$LAB_DIR/run-openclaw.sh"
}

write_stop_script() {
  cat >"$LAB_DIR/stop-openclaw.sh" <<EOF
#!/usr/bin/env bash
set -euo pipefail

PID_FILE="${LAB_DIR}/openclaw.pid"

if [ ! -f "\$PID_FILE" ]; then
  printf 'No PID file found\n'
  exit 0
fi

PID="\$(cat "\$PID_FILE")"
if ! kill -0 "\$PID" >/dev/null 2>&1; then
  rm -f "\$PID_FILE"
  printf 'OpenClaw was not running\n'
  exit 0
fi

kill "\$PID"
for _ in \$(seq 1 20); do
  if ! kill -0 "\$PID" >/dev/null 2>&1; then
    rm -f "\$PID_FILE"
    printf 'OpenClaw stopped\n'
    exit 0
  fi
  sleep 1
done

kill -9 "\$PID" >/dev/null 2>&1 || true
rm -f "\$PID_FILE"
printf 'OpenClaw force-stopped\n'
EOF
  chmod +x "$LAB_DIR/stop-openclaw.sh"
}

write_check_script() {
  cat >"$LAB_DIR/check-openclaw.sh" <<EOF
#!/usr/bin/env bash
set -euo pipefail

LAB_DIR="${LAB_DIR}"
CONFIG_PATH="\$LAB_DIR/openclaw.json"
PID_FILE="\$LAB_DIR/openclaw.pid"
PORT="${OPENCLAW_PORT}"
NVM_DIR="${NVM_DIR}"

fail() {
  printf 'ERROR: %s\n' "\$*" >&2
  exit 1
}

export NVM_DIR="\$NVM_DIR"
# shellcheck source=/dev/null
. "\$NVM_DIR/nvm.sh"
nvm use --silent default >/dev/null 2>&1 || nvm use --silent --lts >/dev/null 2>&1 || true
export OPENCLAW_HOME="\$LAB_DIR/home"
export OPENCLAW_STATE_DIR="\$LAB_DIR/state"
export OPENCLAW_CONFIG_PATH="\$CONFIG_PATH"

[ -f "\$CONFIG_PATH" ] || fail "Config file not found: \$CONFIG_PATH"
[ -f "\$PID_FILE" ] || fail "PID file not found: \$PID_FILE"

PID="\$(cat "\$PID_FILE")"
kill -0 "\$PID" >/dev/null 2>&1 || fail "OpenClaw process is not running"

if command -v ss >/dev/null 2>&1; then
  ss -ltn | grep -Eq "(127\\.0\\.0\\.1|\\[::1\\]):\${PORT}(\\s|$)" || fail "Gateway is not bound to loopback:\${PORT}"
fi

openclaw --version
openclaw gateway status
printf 'Config path: %s\n' "\$CONFIG_PATH"
printf 'PID: %s\n' "\$PID"
EOF
  chmod +x "$LAB_DIR/check-openclaw.sh"
}

write_metadata() {
  cat >"$LAB_DIR/deployment-info.env" <<EOF
LAB_DIR=${LAB_DIR}
CONFIG_PATH=${LAB_DIR}/openclaw.json
RUN_SCRIPT=${LAB_DIR}/run-openclaw.sh
STOP_SCRIPT=${LAB_DIR}/stop-openclaw.sh
CHECK_SCRIPT=${LAB_DIR}/check-openclaw.sh
PID_FILE=${LAB_DIR}/openclaw.pid
LOG_DIR=${LAB_DIR}/logs
PACKAGE_JSON=${LAB_DIR}/package.json
PACKAGE_LOCK=${LAB_DIR}/package-lock.json
OPENCLAW_VERSION=${OPENCLAW_RESOLVED_VERSION}
OPENCLAW_VERSION_OUTPUT=${OPENCLAW_VERSION_OUTPUT}
NODE_VERSION=$(node --version)
NPM_VERSION=$(npm --version)
PORT=${OPENCLAW_PORT}
EOF
}

main() {
  if [ "$OPENCLAW_SKIP_SYSTEM_PACKAGES" = "1" ]; then
    log "Skipping system package install"
  else
    install_system_packages
  fi
  install_nvm_and_node
  install_openclaw
  create_lab_structure
  write_run_script
  write_stop_script
  write_check_script
  write_metadata

  if [ "$OPENCLAW_SKIP_START" = "1" ]; then
    log "Skipping gateway startup"
  else
    "$LAB_DIR/run-openclaw.sh"
  fi

  log "Deployment complete"
  printf 'LAB_DIR=%s\n' "$LAB_DIR"
  printf 'CONFIG_PATH=%s\n' "$LAB_DIR/openclaw.json"
  printf 'RUN_SCRIPT=%s\n' "$LAB_DIR/run-openclaw.sh"
  printf 'STOP_SCRIPT=%s\n' "$LAB_DIR/stop-openclaw.sh"
  printf 'CHECK_SCRIPT=%s\n' "$LAB_DIR/check-openclaw.sh"
  printf 'OPENCLAW_VERSION=%s\n' "$OPENCLAW_RESOLVED_VERSION"
}

main "$@"
