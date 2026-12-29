#!/bin/bash
cd "$(dirname "$0")" || exit 1
printf '\nOMNI AI KNOWLEDGE COPILOT — Build 05\n'
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3.10 or newer is required. Install it from https://www.python.org/downloads/macos/."
  read -r -p "Press Enter to close."
  exit 1
fi
python3 -c 'import sys; sys.exit(sys.version_info < (3,10))' || { echo "Python 3.10 or newer required."; exit 1; }
printf '\n1. Offline (free, API request preview)\n2. Connect OpenAI (possible usage charges)\n'
read -r -p 'Choose 1 or 2 [1]: ' mode
case "$mode" in
  2)
    echo 'Choose a Responses API model supporting Structured Outputs from your OpenAI project.'
    read -r -p 'Model ID: ' model
    if [ -z "$model" ]; then echo "No model selected."; exit 1; fi
    echo 'Each cloud RAG query requires approval. Uploaded sources may be shared only for approved queries.'
    read -r -p 'Enable cloud mode? Type YES: ' consent
    if [ "$consent" = YES ]; then
      python3 app.py --openai-model "$model" --allow-cloud-requests --open-browser
    else
      echo 'Cloud mode not enabled; starting offline.'
      python3 app.py --open-browser
    fi
    ;;
  ""|1) python3 app.py --open-browser ;;
  *) echo 'Choose 1 or 2.'; exit 1 ;;
esac
