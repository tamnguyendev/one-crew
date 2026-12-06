#!/usr/bin/env python3
"""Present both pinned revisions and record one explicit owner's choice in Terminal."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

here = Path(__file__).resolve().parent
lab = here.parents[1]
product = lab / ".local/product-docker-runner"
source = here.parent / "tong-hop-he-thong-docker/source"
state = lab / ".local/ledger"
runner = (product, "plan-ns:runner-tong-hop-v1", 2, "037b325c786aaf85ee7c301a4a2e418f6a3ac81dde2090a0dd9222b718c6df16")
replay = (source, "plan-ns:tong-hop-he-thong-docker", 1, "8f72dd98322f4d4be348689b7a1f720788cb50b77ac7d79d404d5b3b68e849d6")
req = "REQ-38d29add829c4dcb936975866e821f9a"
revision = "6d0881c5ba81580887fd70f72dfb2b4ee6fa8df1a3e1a4ba188bf2f653094204"
old_req = "REQ-0669945dba754c299bde02ca0b7fb2a3"
old_reply = "REPLY-57f41ec348584da3a6f39346d8fd6413"


def cli(project, module, *args):
    proc = subprocess.run([sys.executable, "-B", "-m", module, "--project", str(project),
                           "--state-root", str(state), *args], cwd=product, capture_output=True, text=True)
    if proc.returncode:
        raise SystemExit(proc.stderr.strip() or proc.stdout.strip() or "OneCrew chưa xác nhận thao tác.")
    return json.loads(proc.stdout)


def check(project, selector, number, sha):
    p = cli(project, "onecrew.console", "plan", "show", selector)
    if (p["anchor"], p["revision"], p["sha"]) != (selector, number, sha):
        raise SystemExit("Plan đã đổi. Hãy xem revision mới.")
    if p["status"] == "approved" and p["approved_revision"] == number and p["approved_by_owner"] and p["step0"]["chosen"] == "A":
        return p
    if p["status"] != "proposed" or not (p.get("advice") or {}).get("usable"):
        raise SystemExit(f"{selector} đang ở trạng thái {p['status']} hoặc thiếu ý kiến tư vấn.")
    return p


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--show", action="store_true")
    args = parser.parse_args()
    question = cli(product, "onecrew", "request", "show", req, "--json")
    old = cli(source, "onecrew", "request", "show", old_req, "--json")
    if (old.get("answer") or {}).get("id") != old_reply or old["answer"]["choice"] != "approve_A":
        raise SystemExit("Không khớp biên nhận A bản 1 của bài tổng hợp.")
    if question["revision"] != revision or question["state"] not in ("pending", "answered"):
        raise SystemExit("Yêu cầu nâng cấp đã đổi. Hãy xem lại sổ.")
    for spec in (runner, replay):
        p = check(*spec)
        print(f"{p['contract']['title']} · bản {p['revision']} · {p['status']}")
    print("A. Xây runner và bản sao /onecrew trong lab. Trần nâng cấp 20 lượt/180 phút.")
    print("Cùng thao tác này ghi hiệu lực A bản 1 của bài tổng hợp đã trả lời trong chat, giữ trần 60 lượt/600 phút.")
    print("Chỉ chạy một lượt bài thật sau kiểm thử. Xóa đúng container sau khi đã đọc lại đủ hồ sơ.")
    print("Xem chi tiết:", here / "decision.vi.txt")
    print("Yêu cầu:", req, "·", question["state"])
    if question["state"] == "answered":
        print("Quyết định đã ghi:", question["answer"]["choice"])
        return
    if args.show:
        return
    if not sys.stdin.isatty():
        raise SystemExit("Cần Terminal của chủ dự án để xác nhận.")
    if input("Nhập A để duyệt như trên, hoặc Enter để giữ chờ: ").strip() != "A":
        return
    ref = f"Chủ dự án chọn A tại Terminal cho {req}; bài tổng hợp theo {old_reply}."
    for spec in (runner, replay):
        project, selector, number, _ = spec
        if check(*spec)["status"] == "proposed":
            cli(project, "onecrew.console", "owner", "approve", selector, "--revision", str(number),
                "--choose", "A", "--reference", ref)
        if check(*spec)["status"] != "approved":
            raise SystemExit(f"Chưa xác minh duyệt {selector}.")
        print(f"Đã ghi hiệu lực {selector}, bản {number}.")
    answer = cli(product, "onecrew", "request", "reply", req, "--revision", revision,
                 "--choice", "approve_A", "--decided-by", "user", "--source", "owner terminal",
                 "--reference", ref, "--json")
    print("Biên nhận nâng cấp:", answer["id"])


if __name__ == "__main__":
    main()
