#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../backend"
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 TOKENIZERS_PARALLELISM=false
exec ../.venv/bin/python ../scripts/worker_runner.py
