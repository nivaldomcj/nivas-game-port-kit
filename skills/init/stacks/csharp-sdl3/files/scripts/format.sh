#!/usr/bin/env bash
# Formats the source as scripts/check.sh wants it: only files that git tracks
# or would add, never what lies in the ignored folders.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"

files() {
  git ls-files -z --cached --others --exclude-standard -- "$@"
}
files '*.cs' '*.csproj' '*.props' '*.slnx' | xargs -0 -r dotnet csharpier format
files '*.sh' 'scripts/hooks/*' | xargs -0 -r .venv/bin/shfmt -w
files '*.py' | xargs -0 -r .venv/bin/ruff format
