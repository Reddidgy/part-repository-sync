#!/bin/sh
set -eu

HOOKS_DIR="../.git/hooks"

if [ ! -d "$HOOKS_DIR" ]; then
  echo "No .git/hooks directory found in current repo."
  exit 1
fi

for hook in "$HOOKS_DIR"/*; do
  if [ -f "$hook" ]; then
    chmod +x "$hook"
  fi
done

echo "Enabled executable permissions for git hooks in $HOOKS_DIR (macOS/Unix)."
