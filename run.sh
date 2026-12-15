#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m unittest discover -s tests -v
python3 src/assembler.py programs/vector_modulo.csv build.bin
python3 src/interpreter.py build.bin dump.json 100 207 --data programs/vector_example_1.json
