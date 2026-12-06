#!/usr/bin/env python3
"""Show this lab plan and, on an explicit choice in the owner's terminal, record the decision."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

review = Path(__file__).resolve().parent
project = review.parents[2] / ".local/product-docker-runner"
state = review.parents[2] / ".local/ledger"
onecrew = [str(review.parents[1] / "onecrew")]
request_cli = [sys.executable, "-B", "-m", "onecrew", "--project", str(project),
               "--state-root", str(state), "request"]


def read(argv):
    result = subprocess.run(argv, cwd=project, capture_output=True, text=True)
    if result.returncode:
        raise SystemExit(result.stderr or result.stdout)
    return json.loads(result.stdout)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--show", action="store_true", help="Chỉ xem quyết định đang chờ.")
    args = parser.parse_args()
    saved = json.loads((review / "owner-request.json").read_text())
    question = read(request_cli + ["show", saved["id"], "--json"])
    if question["revision"] != saved["revision"]:
        raise SystemExit("Câu hỏi đã có bản mới. Hãy mở lại bản mới trước khi duyệt.")
    params = question["question"]["action"]["parameters"]
    selector = params["selector"]

    def current():
        plan = read(onecrew + ["plan", "show", selector])
        if (plan["sha"] != params["plan_sha"] or plan["revision"] != params["plan_revision"]
                or plan["contract"].get("solution_ref") != params["solution"]):
            raise SystemExit("Kế hoạch đã đổi. Cần xem bản mới.")
        return plan

    plan = current()
    print(plan["contract"]["title"])
    print(f"Bản {plan['revision']} · {plan['status']} · {question['id']} · {question['state']}")
    options = plan["contract"]["options"]["items"]
    for option in options:
        print(f"{option['id']}. {option['summary']}")
    print("Tổng cửa sổ đã cấp là 6 lượt, gồm 1 advisor và tối đa 5 lượt còn lại.")
    print(f"Trần {plan['contract']['budget']['max_calls']} lượt gọi trong {plan['contract']['budget']['time']} phút.")
    print(f"Bản trình đầy đủ: {review / 'decision.vi.txt'}")
    if args.show or question["state"] != "pending":
        return
    if not sys.stdin.isatty():
        raise SystemExit("Cần nhập quyết định trong Terminal cá nhân.")
    if plan["status"] not in ("proposed", "approved"):
        raise SystemExit("Kế hoạch đã đóng hoặc đổi trạng thái.")
    option = params["option"]
    if plan["status"] == "approved" and plan["step0"].get("chosen") != option:
        raise SystemExit("Kế hoạch đã được duyệt theo phương án khác.")
    choice = input(f"Nhập {option} để xác nhận phương án {option}. Nhấn Enter để đọc tiếp sau: ").strip()
    if choice != option:
        print("Đã đóng trang duyệt.")
        return

    if not plan.get("advice", {}).get("usable"):
        raise SystemExit("Chưa có kết quả advisor dùng được. Kiểm tra biên nhận trước khi duyệt.")
    reference = f"Chủ sở hữu chọn {option} trong Terminal cá nhân cho {question['id']}, bản {plan['revision']}, SHA {plan['sha']}."
    if plan["status"] == "proposed":
        subprocess.run(onecrew + ["owner", "approve", selector, "--revision", str(plan["revision"]),
                                  "--choose", option, "--reference", reference, "--human"],
                       cwd=project, check=True)
    approved = current()
    if not (approved["approved_by_owner"] and approved["approved_revision"] == plan["revision"]
            and approved["step0"]["chosen"] == option):
        raise SystemExit("Chưa có biên nhận duyệt đúng phương án.")
    answered = read(request_cli + ["reply", question["id"], "--revision", question["revision"],
                                   "--choice", "approve_A", "--decided-by", "user", "--source", "owner terminal",
                                   "--reference", reference, "--json"])
    print(f"Đã duyệt bản {plan['revision']} theo phương án {option}. Biên nhận {answered['id']}.")


if __name__ == "__main__":
    main()

