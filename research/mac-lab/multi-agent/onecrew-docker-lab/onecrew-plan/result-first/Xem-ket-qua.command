#!/bin/sh
set -eu
cd /Users/tamnt/workspace/onetech/study/multi-agent/onecrew-docker-lab/runs/TASK-d69e242f946346b1b03066fb1c981843/ATT-d9ae9018ea0f45ab9928151bb2c677e4/8a87162a-c355-44fb-8b02-e784ed355bec
exec /opt/homebrew/bin/claude --plugin-dir /Users/tamnt/workspace/onetech/study/multi-agent/onecrew-docker-lab/.local/product-docker-runner/plugins/onecrew --strict-mcp-config --mcp-config '{"mcpServers":{}}' -- /onecrew
