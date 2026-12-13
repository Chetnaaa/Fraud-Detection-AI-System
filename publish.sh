#!/bin/bash
set -eu
cd "$(dirname "$0")"
command -v gh >/dev/null || { echo "Install GitHub CLI first from https://cli.github.com"; exit 1; }
gh auth status || gh auth login --hostname github.com --web
[[ "$(gh api user --jq .login)" == Chetnaaa ]] || { echo 'Switch to the Chetnaaa account first.'; exit 1; }
[[ ! -e .git ]] || { echo 'Use a fresh extraction to avoid publishing existing history.'; exit 1; }
git init -b main
git add .github/workflows/tests.yml .dockerignore .gitignore Dockerfile compose.yaml README.md api.py benchmark.py dashboard.py data/sample.csv engine.py requirements.txt run.py start.command test_system.py publish.sh
git commit -m 'Build explainable e-commerce batch payment review with FastAPI and Streamlit'
gh repo create Chetnaaa/Fraud-Detection-AI-System --public --source=. --remote=origin --push --description 'Rule-based e-commerce payment screening with FastAPI, Pandas, NumPy, Streamlit and JWT'
