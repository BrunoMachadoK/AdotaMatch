#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

[ -d .venv ] || python3 -m venv .venv
source .venv/bin/activate
pip install -q -r mysite/requirements.txt

echo "Abrindo em http://127.0.0.1:5000  (Ctrl+C para parar)"
cd mysite
exec python flask_app.py
