"""Review copies of the lead and agent instructions sealed inside a plan revision."""
import json
import tempfile
from pathlib import Path

from ..ledger import LedgerError, content_hash
from . import contract as contracts


def defaults(contract):
    from .docker_executor import GRANT, PROMPT, FOCUS_COMMAND, VALUE_COMMAND, FULL_COMMAND
    from .synthesis_history import REVISION_SHA, READERS
    if GRANT in (contract.get("authority") or {}).get("granted_actions", []):
        return {"lead": PROMPT, "agents": {
            "executor": f"Đầu vào: mã nguồn và tests.test_money.\nChạy {VALUE_COMMAND} và {FOCUS_COMMAND}.\nBàn giao giá trị thực tế, số test và kết quả.",
            "reviewer": f"Đầu vào: SPEC.md, git diff và lời trả executor.\nĐối chiếu Task 4 độc lập, chạy {FULL_COMMAND}.\nBàn giao PASS hoặc FIX, commit và bằng chứng kiểm thử."}}
    from .synthesis_repair import REPAIR_REVISION_SHA
    if content_hash(contract) == REPAIR_REVISION_SHA:
        return {"lead": contract["understanding"]["restated_goal"],
                "agents": {"reviewer": "Đối chiếu ba điểm sửa với nguồn, diff và hai tài liệu cuối. Bàn giao một NV.md ghi SHA và phán quyết."}}
    if content_hash(contract) == REVISION_SHA:
        return {"lead": contract["understanding"]["restated_goal"] + "\n\n" + "\n".join(contract["output"]),
                "agents": {**{role: f"Đối chiếu chương {role.split('-')[1]} với tổng quan 19/11.\nĐầu vào: chương nguồn đã đánh số dòng.\nBàn giao toàn văn {filename}, trích đúng dòng cho từng thay đổi, ngoại lệ, mẫu số và mâu thuẫn."
                               for role, filename in READERS.items()},
                           "reviewer": "Đối chiếu hai tài liệu cuối với hợp đồng, chương nguồn và kết quả kiểm máy. Bàn giao NV.md với phán quyết và SHA của đúng hai tài liệu."}}


def normalize(value, base):
    template = defaults(base)
    if not template or not isinstance(value, dict) or set(value) != {"lead", "agents"}:
        raise LedgerError("Phân công phải thuộc một quy trình nhóm được runner hỗ trợ.")
    if not isinstance(value["agents"], dict) or set(value["agents"]) != set(template["agents"]):
        raise LedgerError("Danh sách agent khác với vai được phép chạy.")
    texts = [value["lead"], *value["agents"].values()]
    if any(not isinstance(s, str) or not s.strip() or len(s) > 16000 for s in texts):
        raise LedgerError("Lời giao trống hoặc vượt 16.000 ký tự.")
    return value


def prepare(raw):
    if not isinstance(raw, dict):
        raise LedgerError("Contract must be a JSON object.")
    base = contracts.validate({k:v for k,v in raw.items() if k != "team"})
    team = raw["team"] if "team" in raw else defaults(base)
    if "team" in raw or team is not None:
        return dict(base, team=normalize(team, base))
    return base


def directory(ledger, name, revision):
    return contracts.revision_path(ledger, name, revision).with_suffix(".team")


def files(contract, selector, revision):
    team = contract["team"]
    roles = sorted(team["agents"])
    meta = dict(selector=selector, revision=revision, sha=content_hash(contract), roles=roles)
    return {"team-plan.json": json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
            "CLAUDE.md": team["lead"],
            **{f".claude/agents/{role}.md": team["agents"][role] for role in roles}}


def publish(ledger, name, revision, contract):
    target = directory(ledger, name, revision)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        staged = Path(tmp) / "packet"
        for path, text in files(contract, name, revision).items():
            out = staged / path
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(text.encode())
        if not target.exists():
            staged.rename(target)
    verify(ledger, name, revision, contract)


def verify(ledger, name, revision, contract):
    if "team" not in contract:
        return
    root = directory(ledger, name, revision)
    expected = files(contract, name, revision)
    try:
        actual = {f.relative_to(root).as_posix() for f in root.rglob("*") if not f.is_dir() or f.is_symlink()}
        if root.is_symlink() or actual != set(expected) or any((root/p).read_bytes() != text.encode() for p,text in expected.items()):
            raise ValueError()
    except (OSError, ValueError) as error:
        raise LedgerError("Tệp phân công khác bản đã trình. Ghi thay đổi bằng plan amend rồi duyệt bản mới.") from error
