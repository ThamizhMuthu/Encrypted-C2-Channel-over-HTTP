#!/bin/bash
# Build the Python agent into a standalone Linux executable using Nuitka.
# Run this after generating agent.py from the web UI.

if [ -z "$1" ]; then
    echo "Usage: ./build_agent.sh <path_to_agent.py>"
    echo "Example: ./build_agent.sh ./data/agent.py"
    exit 1
fi

AGENT_FILE="$1"
OUTPUT_DIR="$(dirname "$AGENT_FILE")"

echo "Building standalone executable from $AGENT_FILE ..."

python -m nuitka \
    --standalone \
    --onefile \
    --output-dir="$OUTPUT_DIR" \
    --remove-output \
    "$AGENT_FILE"

if [ $? -ne 0 ]; then
    echo "Build failed."
    exit 1
fi

echo "Build complete. Executable is in $OUTPUT_DIR"
