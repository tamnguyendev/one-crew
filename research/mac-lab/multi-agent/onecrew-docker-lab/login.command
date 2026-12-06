#!/bin/bash
set -eu
image=onecrew-local-lab:claude-2.1.331
volume=onecrew-readonly-lab-claude-home
docker volume create --label onecrew.lab=task4-readonly "$volume" >/dev/null
exec docker run --rm -it --read-only --cap-drop=ALL --security-opt=no-new-privileges:true --tmpfs /tmp \
  --mount "type=volume,source=$volume,target=/home/node" --workdir /home/node "$image" claude auth login --claudeai
