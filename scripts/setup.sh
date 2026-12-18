#!/usr/bin/env bash
# Checks and installs everything make-me-a-podcast-skill needs, in an isolated
# environment. Nothing is installed system-wide.
#
#   setup.sh check     report what is present and what is missing (changes nothing)
#   setup.sh install   create the environment, install packages, download models
#
# Exit codes: 0 ready, 1 not installed yet (run install), 2 a prerequisite is
# missing that this script will not install on its own (ask the user).
set -uo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PODCAST_HOME="${MAKE_ME_A_PODCAST_HOME:-$HOME/.cache/make-me-a-podcast-skill}"
VENV="$PODCAST_HOME/venv"
PY="$VENV/bin/python"
STAMP="$PODCAST_HOME/installed.stamp"
REQ="$SKILL_DIR/requirements.txt"
MODE="${1:-check}"

have() { command -v "$1" >/dev/null 2>&1; }
req_hash() { cksum < "$REQ" | tr -d ' \n'; }

# A system Python is usable if it is 3.10 to 3.14 and can create a venv.
system_python() {
  local c
  for c in python3.12 python3.13 python3.11 python3.14 python3.10 python3 python; do
    if have "$c" && "$c" -c 'import sys, venv, ensurepip; sys.exit(0 if (3,10) <= sys.version_info[:2] <= (3,14) else 1)' 2>/dev/null; then
      echo "$c"; return 0
    fi
  done
  return 1
}

report() {
  echo "skill dir:    $SKILL_DIR"
  echo "environment:  $VENV"
  if have uv; then echo "uv:           found ($(uv --version 2>/dev/null))"; else echo "uv:           missing"; fi
  local sp
  if sp="$(system_python)"; then echo "python:       found ($sp, $("$sp" -V 2>&1))"; else echo "python:       no usable Python 3.10-3.14 with venv support"; fi
  if [ -x "$PY" ]; then echo "venv:         present"; else echo "venv:         missing"; fi
  if [ -f "$STAMP" ] && [ "$(cat "$STAMP")" = "$(req_hash)" ]; then
    echo "packages:     installed and current"
  elif [ -f "$STAMP" ]; then
    echo "packages:     installed, but requirements.txt changed since"
  else
    echo "packages:     not installed"
  fi
  local free
  free="$(df -Pk "$HOME" 2>/dev/null | awk 'NR==2 {printf "%.1f", $4/1048576}')"
  echo "free disk:    ${free:-unknown} GB in \$HOME (a fresh install needs about 3 GB)"
}

is_ready() { [ -x "$PY" ] && [ -f "$STAMP" ] && [ "$(cat "$STAMP")" = "$(req_hash)" ]; }

case "$MODE" in
  check)
    report
    if is_ready; then
      echo "STATUS: READY"
      echo "PYTHON: $PY"
      exit 0
    fi
    if have uv || system_python >/dev/null; then
      echo "STATUS: NOT INSTALLED - run: bash $SKILL_DIR/scripts/setup.sh install"
      exit 1
    fi
    cat <<EOF
STATUS: PREREQUISITE MISSING
Neither uv nor a usable Python (3.10-3.14 with venv) was found. Ask the user
which they prefer, then install one of:
  - uv (single user-level binary, also fetches Python itself):
      curl -LsSf https://astral.sh/uv/install.sh | sh
  - Python from the system package manager, for example:
      Debian/Ubuntu: sudo apt install python3 python3-venv
      Fedora:        sudo dnf install python3
      macOS:         brew install python@3.12
Then run: bash $SKILL_DIR/scripts/setup.sh install
EOF
    exit 2
    ;;

  install)
    mkdir -p "$PODCAST_HOME"
    # On Linux the default PyTorch wheel bundles ~3 GB of GPU libraries.
    # The CPU index avoids that. macOS wheels are CPU-only already.
    EXTRA=()
    if [ "$(uname -s)" = "Linux" ]; then
      EXTRA=(--extra-index-url https://download.pytorch.org/whl/cpu)
    fi
    if have uv; then
      echo "==> Creating environment with uv"
      [ -x "$PY" ] || uv venv -q -p 3.12 "$VENV" || exit 1
      echo "==> Installing packages (about 1.5 GB, a few minutes)"
      uv pip install -q -p "$VENV" -r "$REQ" "${EXTRA[@]}" --index-strategy unsafe-best-match || exit 1
    elif SP="$(system_python)"; then
      echo "==> Creating environment with $SP"
      [ -x "$PY" ] || "$SP" -m venv "$VENV" || exit 1
      "$PY" -m pip install -q --upgrade pip || exit 1
      echo "==> Installing packages (about 1.5 GB, a few minutes)"
      "$PY" -m pip install -q -r "$REQ" "${EXTRA[@]}" || exit 1
    else
      "$0" check
      exit 2
    fi
    echo "==> Downloading speech models and running a self-test (about 700 MB, once)"
    "$PY" "$SKILL_DIR/scripts/render.py" --selftest || { echo "Self-test failed."; exit 1; }
    req_hash > "$STAMP"
    echo "STATUS: READY"
    echo "PYTHON: $PY"
    ;;

  *)
    echo "usage: setup.sh [check|install]"; exit 64 ;;
esac
