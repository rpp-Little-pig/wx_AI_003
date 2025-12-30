#!/usr/bin/env bash
set -euo pipefail

python -m pip install -r requirements.txt -f ./libs
python desktop_app.py
