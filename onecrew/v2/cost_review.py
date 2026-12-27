"""THEODOI46 P4: after an acceptance, one Sonnet look at what the task cost against similar tasks; at most 3 `BAI-HOC:` lines become token lessons.
A command that accepts several plans (the release acceptance, the batch page) looks at none of them: see once()."""
import contextlib
import json
import os
import subprocess
import sys
import tempfile

from . import claude_cli, cost_report, lessons, namespaces, tracking_cost

MODEL = 'claude-sonnet-5-5'
MARK = 'BAI-HOC:'
_held = None                                    # inside once(): the accepted plans not looked at yet, as (ledger, plan)


def default_backend(model, prompt, max_usd):
    """One Claude turn without tools, the way the reviewer calls it, in an empty folder, under a cost cap."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('ANTHROPIC_')}      # the CLI's own login, never an API key of this terminal
    argv = [*claude_cli.cli_argv(env), '-p', '--output-format', 'json', '--model', model, '--tools', '', '--no-session-persistence',
            '--disable-slash-commands', '--setting-sources', 'user', '--strict-mcp-config', '--system-prompt',
            'Bạn soát chi phí token. Chỉ trả lời bằng các dòng bắt đầu BAI-HOC:', '--max-budget-usd', str(max_usd)]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:        # an answer that was paid for is not lost to a busy folder
        done = subprocess.run(argv, input=prompt, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=300, cwd=tmp, env=env)
    try: body = json.loads(done.stdout)
    except ValueError: body = None
    if done.returncode or not isinstance(body, dict) or body.get('is_error') or not isinstance(body.get('result'), str):
        raise RuntimeError((done.stderr or done.stdout or f'exit {done.returncode}')[-300:])
    return body['result']


def _say(text):
    try: print(text, file=sys.stderr)
    except (OSError, ValueError, AttributeError): pass


def _line(t):
    n = t['tokens']
    money = 'chưa có giá' if t['usd'] is None else f'{t["usd"]:.2f} USD' + (' + phần chưa có giá' if t['unpriced'] else '')   # never 0 for unknown
    if t.get('shared'): money += ', chưa gồm phiên dùng chung với việc khác'
    if t.get('stale'): money += ', số cũ vì nhật ký quá lớn hay đọc quá chậm'
    return (f'{t["plan"]}: {n["total"]} token, {money} (vào {n["input"]}, ra {n["output"]}, ghi cache {n["cache_write"]}, '
            f'đọc cache {n["cache_read"]}; ' + ', '.join(f'{m["model"]} {m["tokens"]["total"]}' for m in t['models']) + ')')


def run(ledger, plan, *, backend, cap_usd=0.5):
    try:
        plan = namespaces.parse(plan)[0]
        view = tracking_cost.view(ledger.state_root, project=ledger.project_id)      # a ledger may hold many projects: only this one
        mine = next((t for t in view['tasks'] if t['plan'] == plan and not t.get('note')), None)
        if mine is None: return {'status': 'no_data', 'lessons': 0}      # no hook.usage: no call, no money
        signature = lessons.signature(ledger, plan)
        near = []
        for t in view['tasks']:
            if t['plan'] == plan or t.get('note'): continue
            try: owned = lessons.signature(ledger, t['plan'])['owned']
            except Exception: continue                 # noqa: BLE001 - one unreadable old task does not stop the look
            if lessons.similar(signature['owned'], owned): near.append(t)
        prompt = ('Xem chi phí token của task này so với các task tương tự: đã tối ưu chưa, chỗ nào cần đổi cho lần sau. '
                  'Mỗi bài học một dòng bắt đầu bằng BAI-HOC: (tối đa 3).\n'
                  'Số chỉ gồm phiên chính: chưa gồm trợ lý, Codex/Kiro và phiên dùng chung; đừng coi là tổng thật.\n'
                  f'Task: {_line(mine)} (size {signature["size"]})\n'
                  + ''.join(f'Tương tự: {_line(t)}\n' for t in near[-10:]))       # the latest ten are enough to compare against
        table, _, _ = cost_report.read_prices(ledger.state_root)
        price = cost_report.price_of(table, MODEL) or {'in': 2}
        if len(prompt) / 4 * price['in'] / 1e6 > cap_usd: return {'status': 'over_cap', 'lessons': 0}
        answer = backend(MODEL, prompt, cap_usd)
        found = [line.lstrip(' -*').removeprefix(MARK).strip()[:600] for line in str(answer).splitlines() if line.lstrip(' -*').startswith(MARK)]
        found = [text for text in found if text][:3]
        for text in found: lessons.record_token(ledger, plan, text)
        return {'status': 'done', 'lessons': len(found)}
    except Exception as e:                             # noqa: BLE001 - a failed look never blocks anything
        _say(f'soát token: lỗi {type(e).__name__}: {e}'[:300])
        return {'status': 'error', 'lessons': 0}


def _has_number(ledger, plan):
    try:
        return any(t['plan'] == plan and not t.get('note') for t in tracking_cost.view(ledger.state_root, project=ledger.project_id)['tasks'])
    except Exception:                              # noqa: BLE001 - a plan whose number cannot be read is not named
        return False


def _later(held):
    """The one line said at the end of a command that accepted several plans: which were not looked at, and the command that looks at one."""
    places = {(str(ledger.project), str(ledger.state_root)) for ledger, _ in held}
    if len(places) == 1:
        (project, state), = places
        names, where = ', '.join(plan for _, plan in held), f'--project "{project}" --state-root "{state}"'
    else:
        names = ', '.join(f'{plan} ({ledger.project})' for ledger, plan in held)
        where = f'--project "<dự án của việc đó>" --state-root "{held[0][0].state_root}"'
    _say(f'Chưa xem chi phí token của: {names}. Muốn xem từng việc (tối đa 0,5 USD một việc): onecrew {where} track review <tên việc>')


@contextlib.contextmanager
def once():
    """One command that accepts several plans: no look per plan (each may take 5 minutes and costs money). At the end one line names the plans
    that have token numbers and the command that looks at one. Nested uses say the line once, at the outer end."""
    global _held
    if _held is not None:
        yield
        return
    _held = []
    try:
        yield
    finally:
        held, _held = _held, None
        if held: _later(held)


def after_accept(ledger, plan):
    with contextlib.suppress(Exception): plan = namespaces.parse(plan)[0]      # `accept plan-ns:A` and the batch page name a plan with its prefix
    if _held is not None:
        if _has_number(ledger, plan): _held.append((ledger, plan))
        return {'status': 'held', 'lessons': 0}
    def backend(*args):                            # said only when a call is really made
        _say('Đang soát token, tối đa 5 phút. Ctrl+C để bỏ qua; nghiệm thu không đổi.')
        return default_backend(*args)
    try: got = run(ledger, plan, backend=backend)
    except KeyboardInterrupt:
        _say(f'Đã bỏ qua soát token của {plan}. Nghiệm thu vẫn còn nguyên.')
        return {'status': 'skipped', 'lessons': 0}
    except Exception:                              # noqa: BLE001 - never raises
        got = {'status': 'error', 'lessons': 0}
    if got['status'] != 'no_data':                 # a task without hook.usage says nothing: accept prints what it printed before
        _say(f'Soát token sau nghiệm thu {plan}: {got["status"]}, {got["lessons"]} bài học.')
    return got
