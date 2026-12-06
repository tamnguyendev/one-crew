"""Common workflow CLI; installed storage/inspection and explicit host ports."""
import argparse
import json
import sys
from pathlib import Path

from ..ledger import Ledger, LedgerError
from . import engine, internal_plan, node_actions_cli
from .lint import ReadOnlyLedger
from .where import state_root_for

_AUTO = object()


def main(argv=None, *, native_executor=_AUTO, checker=_AUTO, handoff=_AUTO):
    args = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(prog='onecrew engine', allow_abbrev=False)
    parser.add_argument('--project', type=Path, default=Path.cwd())
    parser.add_argument('--state-root', type=Path)
    parser.add_argument('group', choices=['engine'])
    sub = parser.add_subparsers(dest='command', required=True)
    for verb in ('state', 'ready', 'handoff', 'check-runs', 'review-trace'):
        sub.add_parser(verb).add_argument('plan')
    p = sub.add_parser('step'); p.add_argument('plan')
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--docker-task', metavar='TASK', help='Run one sealed local read-only Docker task in the foreground.')
    mode.add_argument('--managed', action='store_true', help='Use the existing managed executor journal and safe-point controls for this node.')
    p.add_argument('--checks', action='store_true', help='2.4-C (root capability execution-mode): first run the checks of a produced node that need '
                                                         'no model (command/adapter milestones) through the connected checker; no child task, no attempt.')
    p=sub.add_parser('batch');p.add_argument('plan');p.add_argument('--slots',type=int,choices=(1,2),default=2)
    p.add_argument('--checks',action='store_true',help='2.4-C: model-free checks of produced nodes run beside the worker slots.')
    p = sub.add_parser('measure', help='2.4-C: time to first useful action, admission/preparation/execution spans, waits, verification, rework '
                                       'from the ledger (read-only; unknown stays unknown, overlapping attempts are joined by union).')
    p.add_argument('plan')
    p=sub.add_parser('resume-paused');p.add_argument('plan');p.add_argument('node')
    p = sub.add_parser('revise'); p.add_argument('plan'); p.add_argument('--file', type=Path, required=True)
    for verb in ('verify', 'accept-node'):
        p = sub.add_parser(verb); p.add_argument('plan'); p.add_argument('node')
    p = sub.add_parser('review-optional', help='W26: run the rule-based decision (SKIP/DEFER/HOLD/REVIEW) for one sealed optional review of a produced node; '
                                               'REVIEW calls the connected checker, the result is an observation and never the mandatory gate.')
    p.add_argument('plan'); p.add_argument('node'); p.add_argument('review')
    p.add_argument('--investigate', type=Path, help='2.5-B: a JSON file {provider, model, question, paths, max_minutes?}: a limited investigation of named paths in an isolated copy '
                                                    'of the candidate, not a full review; the result stays an observation.')
    p = sub.add_parser('reconcile-check', help='2.5-B: settle one check run from what is known: its issued result is published or closed stale; '
                                               'a run without a result is pending or held. Nothing is run again.')
    p.add_argument('plan'); p.add_argument('run')
    p = sub.add_parser('rerun-order', help='2.5-A/B: what to run again for one open node finding after a repair: the evidence comes from the ledger '
                                           'and the production check port; a node whose pass still stands is listed reusable. Read-only.')
    p.add_argument('plan'); p.add_argument('finding')
    p = sub.add_parser('release-check', help='2.5-B: the recorded decision that lets a held check (unknown outcome) run again; spent budget stays spent, '
                                             'exactly-once is not promised.')
    p.add_argument('plan'); p.add_argument('run'); p.add_argument('--reason', required=True)
    node_actions_cli.register(sub)
    p = sub.add_parser('docker-history', help='Read durable Docker evidence by task id.')
    p.add_argument('task')
    p.add_argument('--attempt', help='Require this reserved attempt id.')
    p.add_argument('--session', help='Require this Claude session id.')
    p = sub.add_parser('synthesis-repair', help='Continue a blocked archive with one lead and one review.')
    p.add_argument('--plan', default='plan-ns:tong-hop-repair-1')
    for field in ('task', 'attempt', 'session'):
        p.add_argument(field)
    sub.add_parser('synthesis-run', help='Run the approved local Docker synthesis once.').add_argument('--plan', default='plan-ns:tong-hop-he-thong-docker')
    p = sub.add_parser('synthesis-archive-blocked', help='Archive a finished negative review without running any model.')
    for field in ('task', 'attempt', 'session'):
        p.add_argument(field)
    p = sub.add_parser('synthesis-open', help='Export a verified, removed Docker run for /onecrew.')
    for field in ('task', 'attempt', 'session', 'directory'):
        p.add_argument(field)
    for verb in ('team-check', 'team-run', 'team-request'):
        p = sub.add_parser(verb, help='Inspect, run, or request authority for a sealed research team.')
        p.add_argument('task')
        p.add_argument('--packet', required=True, help='Directory relative to the task project.')
        if verb in ('team-check', 'team-request'):
            p.add_argument('--capacity', type=Path, help='Optional measured preflight receipt for this packet and host.')
    opts = parser.parse_args(args)
    try:
        if opts.command in ('team-check', 'team-run', 'team-request'):
            from . import research_packet, team_runner
            project = opts.project.resolve()
            ledger = Ledger(project, state_root_for(project, opts.state_root))
            if opts.command == 'team-run':
                result = team_runner.execute(ledger, opts.task, opts.packet)
            else:
                result = team_runner.check(ledger, opts.task, research_packet.load(project, opts.packet),
                                           json.loads(opts.capacity.read_bytes()) if opts.capacity else None)
                if opts.command == 'team-request':
                    result = team_runner.execution_request(ledger, result)
            print(json.dumps(result, ensure_ascii=False))
            return 2 if result.get('blockers') or result.get('review', {}).get('verdict') == 'BLOCK' else 0
        if opts.command == 'synthesis-repair':
            from .synthesis_repair import launch
            project = opts.project.resolve()
            report = launch(Ledger(project, state_root_for(project, opts.state_root)), (opts.task,opts.attempt,opts.session), opts.plan)
            print(json.dumps({k:report.get(k) for k in ('task_id','attempt','session_id','status','cleanup','error')}))
            return 0 if report['status'] == 'PASS' else 2
        if opts.command == 'synthesis-run':
            from .docker_synthesis import launch
            project = opts.project.resolve()
            report = launch(Ledger(project, state_root_for(project, opts.state_root)), opts.plan)
            print(json.dumps({key: report.get(key) for key in ('task_id','attempt','session_id','status','cleanup','error')}, ensure_ascii=False))
            return 0 if report['status'] == 'PASS' else 2
        if opts.command == 'synthesis-archive-blocked':
            from .docker_synthesis import archive_completed_review
            project = opts.project.resolve()
            report = archive_completed_review(Ledger(project, state_root_for(project, opts.state_root)), opts.task, opts.attempt, opts.session)
            print(json.dumps({key: report[key] for key in ('task_id','attempt','session_id','status','cleanup')}))
            return 0
        if opts.command == 'synthesis-open':
            from .docker_executor import history_by_task
            from .synthesis_history import export
            project = opts.project.resolve()
            ledger = ReadOnlyLedger(project, state_root_for(project, opts.state_root))
            expected = (opts.task, opts.attempt, opts.session)
            report = history_by_task(ledger, *expected)
            if 'parent' in report:
                from .synthesis_repair import export_repair
                export_repair(ledger, report, expected, opts.directory)
            else:
                export(report, expected, opts.directory)
            print(Path(opts.directory).resolve())
            return 0
        if opts.command == 'docker-history':
            from .docker_executor import history_by_task
            project = opts.project.resolve()
            ledger = ReadOnlyLedger(project, state_root_for(project, opts.state_root))
            report = history_by_task(ledger, opts.task, opts.attempt, opts.session)
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 0
        if getattr(opts, 'docker_task', None):
            from .docker_executor import run_task
            if opts.checks:
                raise LedgerError('--checks and --docker-task are separate operations.')
            project = opts.project.resolve()
            report = run_task(Ledger(project, state_root_for(project, opts.state_root)), opts.plan, opts.docker_task)
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 0 if report['status'] == 'PASS' else 2
        if opts.command == 'step' and native_executor is _AUTO:
            if opts.managed:
                from .managed_executor import ManagedExecutor
                native_executor = ManagedExecutor
            else:
                from ..common_executor import NativeExecutor
                native_executor = NativeExecutor
        if (opts.command in ('verify', 'review-optional') or getattr(opts, 'checks', False)) and checker is _AUTO:
            from ..common_verification import CandidateChecker
            checker = CandidateChecker
        if opts.command == 'handoff' and handoff is _AUTO:
            from ..common_handoff import handoff as apply_candidate
            handoff = apply_candidate
        if ((opts.command == 'step' and native_executor is None)
                or ((opts.command in ('verify', 'review-optional') or getattr(opts, 'checks', False)) and checker is None)
                or (opts.command == 'handoff' and handoff is None)):
            raise LedgerError('This operation needs a connected native host adapter; the supplied host port is disabled.')
        project = opts.project.resolve()
        ledger_class = ReadOnlyLedger if opts.command in ('state', 'ready', 'measure', 'check-runs', 'review-trace', 'rerun-order') else Ledger
        ledger = ledger_class(project, state_root_for(project, opts.state_root))
        if getattr(opts, 'checks', False) and 'execution-mode' not in engine.state(ledger, opts.plan)['capabilities']:
            # review C-R11: --checks never falls back to a plain step or batch that starts a model worker
            raise LedgerError('--checks needs the root capability execution-mode; nothing was run (no check, no worker).')
        if opts.command in node_actions_cli.ACTIONS: result = node_actions_cli.execute(opts, ledger)
        elif opts.command == 'state': result = engine.state(ledger, opts.plan)
        elif opts.command == 'ready': result = engine.ready(ledger, opts.plan)
        elif opts.command == 'check-runs':
            from . import review_dispatch
            result = [{k: v for k, v in row.items() if k != 'request'} for row in review_dispatch.check_runs(ledger, opts.plan)]
        elif opts.command == 'rerun-order':
            from . import repair_tasks
            result = repair_tasks.rerun_recorded(ledger, opts.plan, opts.finding)
        elif opts.command == 'review-trace':
            from . import tracking_work
            result = tracking_work.review_trace(ledger, opts.plan)
        elif opts.command == 'revise':
            body = json.loads(opts.file.read_text(encoding='utf-8-sig'))
            if not isinstance(body, dict) or set(body) - {'nodes', 'reason', 'evidence', 'expected_revision', 'roles'}:     # NHANVAI D8: roles table
                raise LedgerError('Internal revision file takes nodes, reason, evidence and optional expected_revision and roles.')
            result = internal_plan.revise(ledger, opts.plan, **body)
        elif opts.command == 'measure':
            from . import execution_mode
            result = execution_mode.measure(ledger, opts.plan)
        elif opts.command == 'step':
            result = engine.step(ledger, opts.plan, native_executor(ledger), **({'checker': checker(ledger, opts.plan)} if opts.checks else {}))
        elif opts.command == 'batch':
            from .managed_executor import ManagedExecutor
            result=engine.run_batch(ledger,opts.plan,ManagedExecutor(ledger),slots=opts.slots,**({'checker':checker(ledger,opts.plan)} if opts.checks else {}))
        elif opts.command == 'resume-paused':
            from .managed_executor import ManagedExecutor
            result=engine.release_paused(ledger,opts.plan,opts.node,ManagedExecutor(ledger,initialize=False))
        elif opts.command == 'verify': result = engine.verify(ledger, opts.plan, opts.node, checker(ledger, opts.plan))
        elif opts.command == 'accept-node': result = engine.accept_node(ledger, opts.plan, opts.node)
        elif opts.command == 'reconcile-check':
            from . import review_dispatch
            result = review_dispatch.reconcile_check(ledger, opts.plan, opts.run)
        elif opts.command == 'release-check':
            from . import review_dispatch
            result = review_dispatch.release_check(ledger, opts.plan, opts.run, opts.reason)
        elif opts.command == 'review-optional':
            record = engine.state(ledger, opts.plan)['nodes'].get(opts.node)
            if not record or not record.get('artifact'):
                raise LedgerError('Optional review needs a produced node (no current artifact).')
            if opts.investigate:
                from ..common_verification import InvestigationChecker
                port = InvestigationChecker(ledger, opts.plan, opts.review, json.loads(opts.investigate.read_text(encoding='utf-8-sig')))
            else:
                port = checker(ledger, opts.plan)
            result = engine.review_optional(ledger, opts.plan, opts.node, opts.review, port, record['artifact'])
        else: result = handoff(ledger, opts.plan)
        print(json.dumps(result, ensure_ascii=False, indent=2)); return 0
    except (LedgerError, OSError, ValueError, KeyError, TypeError) as error:
        print(json.dumps({'error': str(error), 'type': type(error).__name__}, ensure_ascii=False)); return 2
