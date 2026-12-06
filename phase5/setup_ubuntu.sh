#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p "$HOME/.venvs"
python3 -m venv "$HOME/.venvs/robomaster5"
source "$HOME/.venvs/robomaster5/bin/activate"
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
echo 'Setup complete. Run: source ~/.venvs/robomaster5/bin/activate'
echo 'Then: python worked_example.py && python -m unittest discover -s tests -v'
