#!/bin/sh
set -eu
plugin_dir="$(CDPATH= cd "$(dirname "$0")" && pwd -P)/onecrew-trao-doi-cli"
cd '/Users/tamnt/workspace/onetech/study/multi-agent/lesson-1.1'
export CLAUDE_CODE_DISABLE_TERMINAL_TITLE=1 PYTHONDONTWRITEBYTECODE=1
printf '\033]0;OneCrew · Trao đổi · 67d080d8\007'
exec /opt/homebrew/bin/claude --resume '67d080d8-3f14-499a-b5fb-ec1bb5746035' --plugin-dir "$plugin_dir" --strict-mcp-config --mcp-config '{"mcpServers":{}}' -- /onecrew
