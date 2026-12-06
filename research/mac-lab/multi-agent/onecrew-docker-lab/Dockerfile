FROM node:22-bookworm-slim
ARG CLAUDE_CODE_VERSION=2.1.331
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates git python3 \
    && rm -rf /var/lib/apt/lists/* \
    && npm install --global --no-audit --no-fund "@anthropic-ai/claude-code@${CLAUDE_CODE_VERSION}" \
    && npm cache clean --force \
    && claude --version | grep -F "${CLAUDE_CODE_VERSION} (Claude Code)" \
    && git config --system --add safe.directory /workspace
ENV PYTHONDONTWRITEBYTECODE=1 DISABLE_AUTOUPDATER=1
USER node
WORKDIR /workspace
