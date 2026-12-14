#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "$0")" && pwd)"
data="${XDG_DATA_HOME:-$HOME/.local/share}"
[[ "$data" = /* ]] || data="$HOME/.local/share"
venv="$data/dotfiles-theme/venv"
[ -x "$venv/bin/python" ] || python3 -m venv "$venv"
"$venv/bin/python" -m pip install --disable-pip-version-check -r "$root/requirements.txt"
PYTHONDONTWRITEBYTECODE=1 "$venv/bin/python" "$root/install.py"
