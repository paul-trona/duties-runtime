#!/usr/bin/env bash
# Duties Runtime installer for Mac and Linux. Nothing is downloaded except checks.
set -e
cd "$(dirname "$0")"
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 is needed. Mac: install from https://www.python.org/downloads/  Linux: sudo apt install python3"; exit 1; fi
chmod +x start.sh test.sh stop.sh 2>/dev/null || true
python3 -c "import duties_runtime.duties as d; print('Duty packs found:', d.load_packs()['names'])"
if command -v ollama >/dev/null 2>&1; then echo "Ollama found."; else echo "NOTE: Ollama not found. Get it from https://ollama.com/download and then run: ollama pull llama3.2"; fi
echo ""; echo "Installed. To start, run:  ./start.sh     To test, run (in a second window):  ./test.sh"
