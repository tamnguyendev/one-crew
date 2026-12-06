#!/bin/sh
set -eu
here=$(CDPATH= cd "$(dirname "$0")" && pwd)
cd "$here/pilot-volume"
exec /opt/homebrew/bin/claude --plugin-dir "$here/../../.local/product-docker-runner/plugins/onecrew" --strict-mcp-config --mcp-config '{"mcpServers":{}}' -- /onecrew
