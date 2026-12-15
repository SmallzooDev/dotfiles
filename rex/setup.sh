#!/usr/bin/env bash
set -euo pipefail

rex skill setup --agent claude --agent codex --session-naming=false

has_kane=$(rex ls --json | jq -r 'any(.sessions[]; .label == "kane")')
if [ "$has_kane" = false ]; then
  rex new kane --cwd "$HOME"
fi
