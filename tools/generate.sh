#!/usr/bin/env bash
# Run every generator, in order (CLAUDE.md). CI's "generated" job runs this and fails if anything committed changed.
set -euo pipefail
cd "$(dirname "$0")/.."
# TODO(project): one line per generator, e.g. python3 tools/gen_something.py
python3 tools/check_cards.py
