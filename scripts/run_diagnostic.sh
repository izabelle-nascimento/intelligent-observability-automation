#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
INVENTORY="${ANSIBLE_INVENTORY:-$HOME/ansible-lab/inventory.ini}"

echo "=== ANSIBLE: NGINX DIAGNOSTIC ==="

ansible-playbook \
  -i "$INVENTORY" \
  "$PROJECT_DIR/ansible/playbooks/diagnose_nginx.yml"

echo
echo "=== PYTHON: DECISION ENGINE ==="

python3 "$PROJECT_DIR/decision-engine/decision_engine.py"
