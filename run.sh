#!/usr/bin/env bash
# Run from the top folder of the repository with: uv run bash run.sh
# Reads data/bakery.db and writes submission.csv (33,600 rows).
set -euo pipefail

python -m src.make_submission
