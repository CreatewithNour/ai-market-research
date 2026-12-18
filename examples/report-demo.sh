#!/usr/bin/env bash
# Run from the repository root with .venv activated.
set -euo pipefail
umask 077
mkdir -p private
dest=$(mktemp -d private/demo.XXXXXXXX)
run=$(research init examples/request.json | python -c 'import json,sys; print(json.load(sys.stdin)["run"])')
research import "$run" examples/reviews.csv --mapping examples/synthetic-rights.json --synthetic --authorized
python examples/customer-coding.py "$run" --demo-export > "$dest/coding.json"
flags=(--synthetic --coding "$dest/coding.json")
research validate "$run" "${flags[@]}" > "$dest/validation.json"
research report "$run" "${flags[@]}" --markdown > "$dest/private.md"
research export "$run" "$dest/research-package.zip" "${flags[@]}"
research verify "$dest/research-package.zip"
echo "$dest"
