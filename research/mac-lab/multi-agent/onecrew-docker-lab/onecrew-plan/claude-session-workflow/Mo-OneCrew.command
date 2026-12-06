#!/bin/bash
set -eu
lab_flow_dir="$(cd "$(dirname "$0")" && pwd)"
cd "$lab_flow_dir/pilot"
exec claude --plugin-dir "$lab_flow_dir/../../.local/product-docker-runner/plugins/onecrew" --strict-mcp-config --mcp-config '{"mcpServers":{}}' "$@"
