#!/bin/sh
set -eu
plugin_dir="$(dirname "$0")/onecrew-lesson-panel"
session=a4224f73-4120-4cea-8cbb-7a604c914d17
if [ "${1:-}" = "nen" ]; then session=a485efdc-5f30-4fc4-81c7-17dcefa6e8ee; fi
cd '/Users/tamnt/workspace/onetech/study/multi-agent/lesson-1.1'
printf '\033]0;OneCrew - lesson-1.1\007'
export CLAUDE_CODE_DISABLE_TERMINAL_TITLE=1
exec /opt/homebrew/bin/claude --resume "$session" \
  --plugin-dir "$plugin_dir" --permission-mode dontAsk \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' -- /onecrew
