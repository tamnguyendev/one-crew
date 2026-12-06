FROM onecrew-local-lab:claude-2.1.331
USER root
RUN npm install --global --no-audit --no-fund @openai/codex@0.174.0 \
 && codex --version \
 && npm cache clean --force
USER node
