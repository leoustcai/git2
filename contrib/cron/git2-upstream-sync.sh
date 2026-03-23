#!/usr/bin/env bash

set -euo pipefail

REPO_DIR="${REPO_DIR:-/root/.openclaw/workspace/projects/git2}"
LOG_DIR="${LOG_DIR:-$REPO_DIR/logs/maintenance}"
PYTHON_BIN="${PYTHON_BIN:-python3}"

timestamp="$(date -u +%Y-%m-%dT%H-%M-%SZ)"
mkdir -p "$LOG_DIR"
log_file="$LOG_DIR/$timestamp.log"

exec > >(tee -a "$log_file") 2>&1

echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] starting git2 maintenance"
echo "repo=$REPO_DIR python=$PYTHON_BIN"

cd "$REPO_DIR"
git fetch --all --prune

git status --short --branch
$PYTHON_BIN -m pip install -e .[dev]
$PYTHON_BIN -m pytest
$PYTHON_BIN -m build

echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] git2 maintenance complete"
