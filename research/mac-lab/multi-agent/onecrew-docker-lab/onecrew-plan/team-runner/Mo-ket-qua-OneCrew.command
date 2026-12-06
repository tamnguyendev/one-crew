#!/bin/bash
set -eu
lab_dir="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$lab_dir/onecrew-plan/claude-docs-ui-research"
exec claude --plugin-dir "$lab_dir/.local/product-docker-runner/plugins/onecrew" --strict-mcp-config --mcp-config '{"mcpServers":{}}' -- /onecrew
