"""`onecrew track list|show|evidence|serve|open|copy-view|status|stop` — the OBS-1 read-only tracking view (onecrew/v2/tracking.py) as text, JSON or a local web page.

`list` and `show --json` print exactly the JSON the web page reads (one state model, no second source). `serve` runs the page on 127.0.0.1
in this process (Ctrl+C closes the VIEWER, never a worker); `open` starts that server detached and opens the page in the default browser —
or reuses the one already running for this state root when its identity (instance, wheel version, state root, scope) matches; `status` shows
that identity check; `stop` stops only the matching server (never another process). Every command reads the ledger read-only; none approves,
answers, pauses or resumes anything — `stop` ends the page's server, not a task.

Fixed address (URL9692, 25/11/2026; rev 3): without --port, `serve` and `open` use the port of <state root>/tracking.json ({"port": N}),
else a free port as before (tracking_web.default_port); `--port 0` still takes a free port. A taken fixed port is reused only when it is
this ledger's own server, otherwise the command names the port and stops (exit 2) without trying another one.

`stop --url U --instance I --pid P [--started-at T]` (R5 round 4, 03/11) stops exactly the server that answers at U as instance I with pid P
for this state root, even when the marker names another server (a pinned viewer whose marker moved), and nothing else; without these
arguments `stop` is unchanged (the marker's server). See tracking_web.stop_target.
"""
import argparse
import json
import re
import sys
from pathlib import Path

from ..ledger import LedgerError
from . import tracking
from .where import state_root_for


def _parser():
    p = argparse.ArgumentParser(prog='onecrew track', allow_abbrev=False, description='Theo dõi chỉ đọc: danh sách task, chi tiết/timeline, trang web local.')
    p.add_argument('--project', type=Path, default=Path.cwd())
    p.add_argument('--state-root', type=Path)
    p.add_argument('group', choices=['track'])
    sub = p.add_subparsers(dest='command', required=True)
    a = sub.add_parser('list', help='Một dòng mỗi plan với trạng thái có nguồn; --json in đúng dữ liệu trang web đọc.')
    a.add_argument('--json', action='store_true'); a.add_argument('--all-projects', action='store_true', help='Mọi project của sổ (mặc định: project của --project).')
    a = sub.add_parser('show', help='Chi tiết một plan: node, attempt, chờ, ETA, timeline, bằng chứng.')
    a.add_argument('plan'); a.add_argument('--json', action='store_true'); a.add_argument('--all-projects', action='store_true', help='Tìm plan trong mọi project của sổ.')
    a.add_argument('--timeline', type=int, default=200, help='Số sự kiện gần nhất (1-5000).')
    a = sub.add_parser('evidence', help='In một blob bằng chứng mà sự kiện của plan nêu (lọc bí mật, tối đa 64 KiB).')
    a.add_argument('plan'); a.add_argument('key'); a.add_argument('--all-projects', action='store_true')
    a = sub.add_parser('background', help='Việc nền của host (subagent, lệnh shell nền) quan sát qua hook: thuộc kế hoạch nào, trạng thái, nguồn, điều CHƯA quan sát. Chỉ đọc.')
    a.add_argument('--plan', help='Chỉ việc gắn với kế hoạch này.'); a.add_argument('--session', help='Chỉ phiên host này.'); a.add_argument('--json', action='store_true')
    a.add_argument('--stale-minutes', type=int, default=30, help='Im lặng quá số phút này thì trạng thái là "chưa rõ" (không phải treo, không phải xong).')
    for verb in ('serve', 'open'):
        a = sub.add_parser(verb, help=('Chạy trang web local trong tiến trình này (Ctrl+C đóng trang, không dừng worker).' if verb == 'serve'
                                      else 'Mở trang web local trong trình duyệt mặc định (server chạy tách rời).'))
        a.add_argument('--host', default='127.0.0.1')
        a.add_argument('--port', type=int, default=None, help='Mặc định: cổng trong tracking.json của sổ ({"port": N}), không có tệp thì cổng trống bất kỳ. '
                       '0 = cổng trống bất kỳ (server của `track open` tự thoát sau 1800 giây không ai xem; cổng cố định thì không).')
        a.add_argument('--interval', type=float, default=2.0, help='Chu kỳ poll của trang (giây, 0.5-60).')
        a.add_argument('--project-only', action='store_true', help='Chỉ project của --project (mặc định: mọi project của sổ).')
        a.add_argument('--so', action='append', default=[], metavar='THƯ_MỤC_SỔ',
                       help='Thêm một sổ khác (chỉ đọc) vào trang gộp; lặp được. Thêm vào danh sách "so" của tracking.json.')
        if verb == 'serve':
            a.add_argument('--announce', help=argparse.SUPPRESS)
            a.add_argument('--wait-port', action='store_true', help=argparse.SUPPRESS)      # the background task only
            a.add_argument('--idle-exit', type=float, default=None, help='Tự thoát sau N giây không có request (mặc định: không; `track open` đặt 1800 khi --port 0, cổng cố định thì không).')
        else:
            a.add_argument('--plan', help='Mở lại đúng việc của dự án này, kể cả sau khi trang đã tự thoát.')
            a.add_argument('--no-browser', action='store_true', help='Khởi động/dùng lại server và in URL, không mở trình duyệt.')
    a = sub.add_parser('copy-view', help='Mở trang thử trên bản sao tạm của sổ, tắt so mã hiện tại.')
    a.add_argument('--clone', required=True, type=Path, help='Bản clone Git riêng của --project.')
    a.add_argument('--scratch', required=True, type=Path, help='Thư mục có sẵn để chứa bản sao tạm.')
    a.add_argument('--port', type=int, default=0, help='0 = cổng trống bất kỳ.')
    a.add_argument('--no-browser', action='store_true', help='Chỉ in URL, không mở trình duyệt.')
    a = sub.add_parser('cost', help='CHIPHI45: tiền theo vai và mô hình từ nhật ký phiên (mỗi message.id một lần; giá từ plans/gia-mo-hinh.json hay bảng mặc định). Chỉ đọc.')
    a.add_argument('--file', required=True, type=Path, help='Nhật ký chính của phiên (<phiên>.jsonl); nhật ký vai phụ nằm ở <phiên>/subagents.')
    a.add_argument('--plan', help='Báo thêm vai chạy khác mô hình hợp đồng đã khai.'); a.add_argument('--json', action='store_true')
    a = sub.add_parser('handoff', help='CHIPHI45: bàn giao cho lead mới, dựng từ sổ và git.')
    hs = a.add_subparsers(dest='hcommand', required=True)
    b = hs.add_parser('make', help='Ghi .onecrew/handoff/<plan>.json (mục tiêu, mốc, câu hỏi mở, việc còn lại, bước kế); từ chối khi cây git bẩn.')
    b.add_argument('plan'); b.add_argument('--next', required=True, dest='next_step', help='Bước kế, 1 đến 300 ký tự.'); b.add_argument('--out', type=Path)
    b = hs.add_parser('show', help='Đọc bàn giao, từ chối (KHONG <mã>) khi tệp sửa tay, commit khác, cây bẩn hay hợp đồng đổi bản. Không ghi gì.')
    b.add_argument('plan'); b.add_argument('--file', type=Path)
    a = sub.add_parser('service', help='Trang theo dõi chạy nền (tác vụ OneCrew\\Track của Task Scheduler): on|off|status.')
    a.add_argument('action', choices=['on', 'off', 'status']); a.add_argument('--dry-run', action='store_true')
    a.add_argument('--port', type=int, help='Mặc định: cổng trong tracking.json của sổ, không có thì 8746.')
    a = sub.add_parser('review', help='Xem chi phí token của một việc (một lượt Sonnet, tối đa 0,5 USD, ghi tối đa 3 bài học).')
    a.add_argument('plan')
    sub.add_parser('status', help='Server theo dõi của sổ này (marker + /api/health): có dùng lại được không, vì sao không.')
    a = sub.add_parser('stop', help='Dừng server theo dõi mà `track open` đã mở cho sổ này (chỉ tiến trình khớp định danh; không dừng task).')
    a.add_argument('--url', help='Dừng ĐÚNG server này (đi cùng --instance và --pid): http://127.0.0.1:<cổng>/, kể cả khi marker của sổ đã trỏ sang server khác.')
    a.add_argument('--instance', help='Định danh (instance) của server cần dừng; /api/health ở --url phải báo đúng nó.')
    a.add_argument('--pid', type=int, help='PID của server cần dừng; /api/health ở --url phải báo đúng nó.')
    a.add_argument('--started-at', help='started_at mà server đó tự ghi (marker/ghim): phân biệt tiến trình đã thoát với một PID đã bị tiến trình khác dùng lại.')
    return p


def _state_root(opts):
    from ..ledger import Ledger
    project = opts.project.resolve()
    root = state_root_for(project, opts.state_root)
    ledger = Ledger(project, root)                 # resolves the default state root exactly as every other command does; writes nothing
    return ledger.state_root, ledger.project_id


def _ledger(opts, state_root):
    from . import lint
    return lint.ReadOnlyLedger(opts.project.resolve(), state_root)


def _cost(opts, state_root):
    """`track cost`: read-only. Exit 2 when the log is missing."""
    from . import context_watch, cost_report, lead_handoff
    if not opts.file.is_file(): raise LedgerError(f'--file: {opts.file} is not a file.')
    table, source, checked = cost_report.read_prices(state_root)
    rows = cost_report.aggregate(opts.file)
    warnings = []
    total = 0.0
    for row in rows:
        price = cost_report.price_of(table, row['model'])
        row['usd'] = cost_report.usd(row, price) if price else None
        total += row['usd'] or 0.0
    if cost_report.stale(checked): warnings.append(f'bang gia cu: kiem ngay {checked}, qua {cost_report.STALE_DAYS} ngay')
    if opts.plan: warnings += cost_report.model_drift(rows, lead_handoff.plan_facts(_ledger(opts, state_root), opts.plan).get('contract') or {})
    state = context_watch.tally(opts.file)
    tools = {name: {'calls': state['calls'].get(name, 0), 'chars': state['chars'].get(name, 0)} for name in sorted(set(state['calls']) | set(state['chars']), key=str)}
    value = {'rows': rows, 'total_usd': total, 'prices': source, 'warnings': warnings, 'lead_tools': tools}
    if opts.json: print(json.dumps(value, ensure_ascii=False, indent=1))
    else: print(cost_report.render(value), end='')
    return 0


def _handoff(opts, state_root):
    """`track handoff make|show`. make writes only the handoff file; show writes nothing."""
    from . import lead_handoff as lh
    project = opts.project.resolve()
    ledger = _ledger(opts, state_root)
    if opts.hcommand == 'make':
        if re.search(r'[<>:"/\\|?*\x00-\x1f]|[. ]$', opts.plan) or opts.plan in ('', '.', '..'): raise LedgerError('plan: a name that is a valid file name, not a path.')
        rec = lh.build(ledger, project, opts.plan, opts.next_step)
        dirty = lh.dirty_of(project)
        if dirty:
            print(f'KHONG dirty: {len(dirty)} duong dan chua commit (vi du {dirty[0]}); commit hay bo truoc khi dung ban giao.'); return 1
        path = (opts.out or lh.default_path(project, opts.plan)).resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(rec, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        print(f'DAT {path}')
        return 0
    path = (opts.file or lh.default_path(project, opts.plan)).resolve()
    if not path.is_file(): raise LedgerError(f'no handoff file at {path}.')
    try:
        rec = json.loads(path.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError, RecursionError):
        rec = None
    code = lh.judge(rec, lh.head_of(project), lh.dirty_of(project), lh.ledger_rev(ledger, opts.plan))
    if code == 'ok' and rec['plan'] != opts.plan: code = 'plan'            # a handoff of another plan is not this plan's
    if code != 'ok':
        print('KHONG ' + code); return 1
    print(f'DAT {rec["plan"]} {rec["commit"][:12]}')
    print(lh.render(rec))
    return 0


def _service(opts):
    """`track service on|off|status`: the background page as the Task Scheduler task OneCrew\\Track. Writes no ledger."""
    from . import tracking_service as ts, tracking_web
    from .where import default_state_root
    state_root = Path(state_root_for(opts.project.resolve(), opts.state_root) or default_state_root())
    state_root = state_root.resolve()                  # the task runs from the installed package: a relative path would name another folder
    runtime = Path(__file__).resolve().parents[2]
    if opts.action != 'on' and (opts.port is not None or opts.dry_run):
        raise LedgerError(f'track service {opts.action}: --port và --dry-run chỉ đi với `on`. Không làm gì.')
    if opts.action == 'status':
        print(json.dumps(ts.status(state_root), ensure_ascii=False, indent=1)); return 0
    if opts.action == 'off':
        print(json.dumps(ts.uninstall(state_root), ensure_ascii=False, indent=1)); return 0
    named = tracking_web.default_port(state_root) if opts.port is None else 0      # tracking.json; 0: it names no port
    port = opts.port if opts.port is not None else named or ts.SERVICE_PORT
    if not 1 <= port <= 65535: raise LedgerError('track service on: --port phải từ 1 đến 65535. Không ghi gì.')
    if opts.dry_run:
        print(f'http://127.0.0.1:{port}/'); print(ts.task_xml(runtime, state_root, port)); return 0
    if ts.busy(state_root, port): raise LedgerError(f'track service on: {ts.change_port(port)}. Không ghi gì.')
    if opts.port is not None or not named:      # the task, `status` and `track open` read the port from tracking.json
        path = Path(state_root) / tracking_web.PORT_FILE
        try: value = json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else {}
        except (OSError, ValueError): value = None
        if not isinstance(value, dict):                # the owner's file is never overwritten when it cannot be read
            raise LedgerError(f'{tracking_web.PORT_FILE} của sổ không đọc được: sửa tệp rồi chạy lại (cần cổng). Không ghi gì.')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(dict(value, port=port)), encoding='utf-8')
    print(json.dumps(ts.install(runtime, state_root), ensure_ascii=False, indent=1)); return 0


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    opts = _parser().parse_args(args)
    try:
        if opts.command == 'background':              # reads <project>/.onecrew/background.jsonl only: no ledger, no write
            from . import background
            if not 1 <= opts.stale_minutes <= 10080: raise LedgerError('--stale-minutes: 1-10080.')
            value = background.view(opts.project.resolve(), plan=opts.plan, session=opts.session, stale=opts.stale_minutes * 60)
            print(json.dumps(tracking.outward(value), ensure_ascii=False, indent=1) if opts.json else background.render(tracking.outward(value)), end='')
            return 0
        if opts.command == 'service': return _service(opts)
        state_root, project_id = _state_root(opts)
        if opts.command == 'review':
            from ..ledger import Ledger
            from . import cost_review
            got = cost_review.after_accept(Ledger(opts.project.resolve(), state_root), opts.plan)
            if got['status'] == 'no_data': print(f'{opts.plan}: chưa có số token, không soát.')
            return 0 if got['status'] in ('done', 'no_data') else 2
        if opts.command == 'copy-view':
            from . import tracking_copy
            return tracking_copy.serve(state_root, opts.project, project_id, opts.clone, opts.scratch,
                                       port=opts.port, browser=not opts.no_browser)
        if opts.command == 'list':
            value = tracking.overview(state_root, project_id=None if opts.all_projects else project_id)
            print(json.dumps(value, ensure_ascii=False, indent=1) if opts.json else tracking.render_overview(value), end='')
            return 0
        if opts.command == 'show':
            if not 1 <= opts.timeline <= 5000: raise LedgerError('--timeline: 1-5000.')
            value = tracking.detail(state_root, opts.plan, project_id=None if opts.all_projects else project_id, timeline_limit=opts.timeline)
            print(json.dumps(value, ensure_ascii=False, indent=1) if opts.json else tracking.render_detail(value), end='')
            return 0
        if opts.command == 'evidence':
            value = tracking.evidence(state_root, opts.plan, opts.key, project_id=None if opts.all_projects else project_id)
            print(f"# blob {value['key']} ({value['bytes']} bytes{', cắt' if value['truncated'] else ''}; lọc: {value['redaction']['rule']})")
            print(value['text'])
            return 0
        if opts.command == 'cost': return _cost(opts, state_root)
        if opts.command == 'handoff': return _handoff(opts, state_root)
        from . import tracking_web
        if opts.command == 'status':
            print(json.dumps(tracking_web.status_page(state_root), ensure_ascii=False, indent=1)); return 0
        if opts.command == 'stop':
            named = [value is not None for value in (opts.url, opts.instance, opts.pid)]
            if any(named) or opts.started_at is not None:
                if not all(named):
                    raise LedgerError('track stop: --url, --instance và --pid phải đi cùng nhau (dừng đúng một server đã biết định danh); '
                                      '--started-at chỉ đi kèm ba tham số đó. Không dừng gì.')
                result = tracking_web.stop_target(state_root, opts.url, opts.instance, opts.pid, started_at=opts.started_at)
            else:
                result = tracking_web.stop_page(state_root)
            print(json.dumps(result, ensure_ascii=False, indent=1)); return 0 if result.get('stopped') else 2
        if not 0.5 <= opts.interval <= 60: raise LedgerError('--interval: 0.5-60 giây.')
        scope = project_id if opts.project_only else None
        port = opts.port if opts.port is not None else tracking_web.default_port(state_root)     # URL9692: tracking.json of the ledger, else a free port
        if not 0 <= port <= 65535: raise LedgerError('--port: 0-65535.')
        extra = {'so': [str(Path(path).resolve()) for path in opts.so]} if opts.so else {}
        if opts.command == 'serve':
            import os, time
            while opts.wait_port and port and tracking_web._port_taken(opts.host, port):      # a page opened by hand holds it: take over once it closes
                time.sleep(5)
            idle = opts.idle_exit if opts.idle_exit is not None else (float(os.environ['ONECREW_TRACK_IDLE_EXIT']) if os.environ.get('ONECREW_TRACK_IDLE_EXIT') else None)
            return tracking_web.serve(state_root, host=opts.host, port=port, project_id=scope, interval=opts.interval, announce=opts.announce, idle_exit=idle, **extra)
        result = tracking_web.open_page(state_root, host=opts.host, port=port, project_id=project_id if opts.plan else scope,
                                        plan=opts.plan, interval=opts.interval, **extra,
                                        project=opts.project.resolve(), explicit_state_root=opts.state_root, browser=not opts.no_browser)
        print(json.dumps(result, ensure_ascii=False, indent=1))
        return 0 if result.get('url') else 2
    except PermissionError as error:
        print(json.dumps(tracking.outward({'error': str(error), 'type': 'refused'}), ensure_ascii=False)); return 3
    except (LedgerError, OSError, ValueError) as error:
        print(json.dumps(tracking.outward({'error': str(error), 'type': type(error).__name__}), ensure_ascii=False)); return 2


if __name__ == '__main__':
    sys.exit(main())
