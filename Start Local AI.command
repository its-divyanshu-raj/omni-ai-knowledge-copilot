#!/bin/bash
cd "$(dirname "$0")" || exit 1
echo "OMNI AI Build 10 — local semantic search + Qwen3"
if ! command -v ollama >/dev/null; then
  echo "Install Ollama from ollama.com/download/mac, then reopen this file."
  read -r -p "Press Enter to close."
  exit 1
fi
if ! ollama list | grep -q 'qwen3:1.7b'; then
  echo 'Run ollama pull qwen3:1.7b in Terminal first.'
  exit 1
fi
if ! ollama list | grep -q 'nomic-embed-text'; then
  echo 'Run ollama pull nomic-embed-text in Terminal first.'
  exit 1
fi
# Copy older workspace using SQLite backup, preserving original.
if [ ! -e workspace.db ] && [ -f "../OMNI-AI-Knowledge-Copilot-Build-09/workspace.db" ]; then
  python3 - <<'PY'
import sqlite3
from pathlib import Path
source=Path("../OMNI-AI-Knowledge-Copilot-Build-09/workspace.db").resolve()
with sqlite3.connect(source.as_uri()+"?mode=ro",uri=True) as old:
    with sqlite3.connect("workspace.db") as new:
        old.backup(new)
print("Previous workspace copied; original preserved.")
PY
fi
if ! python3 -c 'import pypdf' >/dev/null 2>&1; then
  if [ ! -x .venv/bin/python ]; then python3 -m venv .venv || exit 1; fi
  if ! .venv/bin/python -c 'import pypdf' >/dev/null 2>&1; then
    echo "PDF support needs the free pypdf package (no cloud services)."
    read -r -p 'Install pypdf in this project? [y/N]: ' answer
    case "$answer" in y|Y) .venv/bin/python -m pip install -r requirements-pdf.txt || exit 1 ;; *) echo "PDF support skipped; plain text works." ;; esac
  fi
  .venv/bin/python app.py --local-model qwen3:1.7b --semantic --open-browser
else
  python3 app.py --local-model qwen3:1.7b --semantic --open-browser
fi
