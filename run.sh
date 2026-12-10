#!/usr/bin/env bash
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"
if [ ! -d ".venv" ]; then ./install.sh; fi
source .venv/bin/activate
exec python3 main.py "$@"
