#!/bin/sh
set -eu
cd "$(dirname "$0")/../../.local/product-docker-runner"
project="$(cd ../source && pwd)"
ledger="$(cd ../ledger && pwd)"
cat ../../onecrew-plan/lesson-pilot/decision.txt
echo "Nhập A để duyệt chạy bài học"
read -r choice
[ "$choice" = A ] || exit 0
python3 -B -m onecrew.console --project "$project" --state-root "$ledger" owner approve lesson4-docker-pilot --revision 1 --reference "Chủ sở hữu cho phép lượt Task 4 trong Docker" --human
python3 -B -m onecrew --project "$project" --state-root "$ledger" request reply REQ-8444d1ec9c2e4ade911504ddd826c920 --revision c05e5707b0c8902c4ae808ff973b94edde13ad6db4df8c5024a009b8858fec6c --choice approve_A --decided-by user --source terminal --reference "Duyệt plan lesson4-docker-pilot bản 1"
