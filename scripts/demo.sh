#!/usr/bin/env bash
# InvestiGraph AI — One-Command Synthetic Demonstration Workflow (Bash)

set -e

echo "==========================================================="
echo " InvestiGraph AI — Synthetic Demonstration Pipeline"
echo "==========================================================="

PYTHON_CMD="backend/.venv/bin/python"

if [ ! -f "$PYTHON_CMD" ]; then
  PYTHON_CMD="python3"
fi

echo "[1/4] Running synthetic demo data generator CLI..."
$PYTHON_CMD -m app.cli.demo_data --reset

echo "[2/4] Running automated backend test suite..."
$PYTHON_CMD -m pytest

echo "[3/4] Running frontend typecheck..."
(cd frontend && pnpm typecheck)

echo "[4/4] Demonstration environment successfully verified!"
echo "Demonstration Case ID: CASE-DEMO-001"
echo "Access Workbench at: http://localhost:3000/login"
