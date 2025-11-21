#!/bin/bash

# Activate virtual environment and run the CLI
cd "$(dirname "$0")"

if [ ! -d "venv" ]; then
    echo "Virtual environment not found. Run ./run.sh first to set up."
    exit 1
fi

source venv/bin/activate
python assistant.py
