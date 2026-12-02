#!/usr/bin/env bash
# ESLint's recommended rules over the page's script and the Node tools, and Ruff's pyflakes and bugbear rules over the
# Python, as the 2 Dec audit ran them (then: the page clean; the tools, 6 unused variables and 12 style notes; the
# Python, 20 notes, no bug). Neither is a dependency of the project: this fetches pinned versions into a scratch
# folder (npm) and runs Ruff with uvx, or pipx if there is no uv.
#
#   bash tools/audit/lint.sh          (build first with tools/build.py: the page's script comes from dist/index.html)
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# The page's own script: every inline script that isn't JSON data.
python3 - "$root/dist/index.html" "$tmp/page.js" <<'PY'
import re, sys
html = open(sys.argv[1], encoding='utf-8').read()
code = [m.group(2) for m in re.finditer(r'<script([^>]*)>(.*?)</script>', html, re.S) if 'json' not in m.group(1) and 'src=' not in m.group(1)]
open(sys.argv[2], 'w', encoding='utf-8').write('\n'.join(code))
PY
mkdir -p "$tmp/tools/audit"
cp "$root"/tools/*.js "$tmp/tools/" && cp "$root"/tools/audit/*.js "$tmp/tools/audit/"
cp "$root/tools/audit/eslint.config.mjs" "$tmp/"
echo '{"private":true}' > "$tmp/package.json"
(cd "$tmp" && npm install --silent --no-audit --no-fund eslint@9.39.5 @eslint/js@9.39.5 globals@17.15.0 && npx --no-install eslint --max-warnings=-1 .) || true
echo "--- Ruff"
if command -v uvx >/dev/null; then ruff=(uvx ruff@0.17.6); else ruff=(pipx run ruff==0.17.6); fi
"${ruff[@]}" check --no-cache --select F,B "$root/tools" "$root/research" || true
