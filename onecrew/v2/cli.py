"""The `onecrew` command of the installed package: the v2 router (plan | verdict | hook).

The same routing the full checkout uses (onecrew/cli.py hands these three groups to `route` here), so there is one definition of it. The v1
groups (job, work, delivery, ...) are not in the wheel; they run from a checkout through onecrew_cli.py (docs/v2-core.vi.md).
"""
import sys

from .messages import t

GROUPS = ('plan', 'verdict', 'hook', 'init', 'doctor', 'owner', 'compat', 'findings', 'executor', 'parts', 'outcome', 'continue', 'context', 'question', 'estimate', 'notifications', 'desktop', 'incident', 'lesson', 'issue', 'unknown', 'engine', 'wiki', 'support', 'track', 'review', 'mau', 'sandbox', 'engine-role', 'release', 'testfirst', 'slack', 'auto', 'rehearsal')
# SQD: `decision` is a group of the installed command only. In a checkout the word is v1's JEV verb (`decision configure|doctor`, onecrew/cli.py),
# which routes GROUPS before it, so it is not listed there; from a checkout: python -m onecrew.v2.cli decision ...
INSTALLED_GROUPS = ('decision',)
DECISION_HELP = "  decision   add / list / show (the owner's decision book of this repository; SQD)\n"
OLD_HELP_LINES = ('  plan       propose / show / approve / accept / amend / enforce (v2 AI work contract; owner-only approval and acceptance)\n'
                  '  verdict    record / run (v2 milestone verdicts with receipts)\n'
                  '  hook       check / prompt / stop / session / sync / export / mode / install --print (v2 Claude Code hooks)\n'
                  '  findings   list / review / import-review / resolve / recheck / reject (namespaced plan finding register)\n'
                  '  outcome    record / show / missing / reconcile / intervene (recorded results)\n'
                  '  continue   read-only resume pack; grants no authority\n'
                  '  context    add / observe / retrieve (project and shared knowledge)\n'
                  '  wiki       show / read / pages (sourced project knowledge chosen for a plan or node; read-only)\n'
                  '  wiki       record / withdraw / archive / summarize / export / history (knowledge with its evidence, 2.3-A2)\n'
                  '  incident   list / observe / finalize (evidence of errors and repairs)\n'
                  '  lesson     list / record / general / withdraw (project lessons and general candidates)\n'
                  '  issue      localize / map (pinned file and method hypotheses)\n'
                  '  unknown    list / open / resolve (scoped execution questions)\n'
                  '  engine     revise / state / ready / step / verify / handoff (common workflow)\n'
                  '  engine     check-runs / reconcile-check / release-check / rerun-order (one check lifecycle)\n'
                  '  engine     batch / resume-paused (explicit parallel capability and managed safe points)\n'
                  '  engine     prepare-tests / repair / diagnose / replan (bounded in-grant work)\n'
                  '  question   list / show / answer (owner-only answers)\n'
                  '  estimate   show / update / additional (sourced ranges)\n'
                  '  notifications pull / ack (plan notices; delivery never answers or accepts)\n'
                  '  desktop    enable / disable / status / show / retry (shared local outbox)\n'
                  '  executor   list / observe / summary (declared capabilities and observed runs)\n'
                  '  executor   state / pause / stop / recover / isolate (managed attempts)\n'
                  '  parts      run / show / recover (parallel sessions of an approved plan on the run machine; BONOI)\n'
                  '  support    report / show / status / list / classify / link / bundle / import-spool / confirm (report an error once, 2.4-S1)\n'
                  '  track      list / show / evidence / serve / open (read-only tracking: task list, detail/timeline, local web page; OBS-1)\n'
                  '  review     advise show / request (stored advice on how to check; a proposal, never a pass; RD-A2)\n'
                  '  slack      token / setup / on / off / status / preview / forget (phone bell when it is your turn; token in Credential Manager)\n'
                  '  release    check (read-only: every work of a release contract was accepted or passed on its pinned tree; KHAIBAN)\n'
                  '  testfirst  cases / tests / red / green (tests first: a case list, a test patch, red on the base for the right reason)\n')


def help_lines():
    """The v2 lines of the top-level help: the three older ones as they were, then init / doctor / owner in the language of ONECREW_LANG."""
    return OLD_HELP_LINES + '  mau        list / lint (versioned prompt templates; read-only)\n' + ''.join(f'  {name:<10} {t("cli.line_" + name)}\n' for name in ('init', 'doctor', 'owner'))


HELP_LINES = help_lines()       # the full v1 router (onecrew/cli.py) imports this


# Verbs Claude Code calls as hooks: their exit 2 means "block", so a busy ledger is not turned into it here.
HOOK_EVENTS = ('check', 'prompt', 'stop', 'session', 'background', 'remind', 'schedule', 'box', 'observe')


def route(args, index):
    """Run the v2 group named by args[index]; `args` still holds the global options (--project, --state-root) before it."""
    if args[index] == 'support':                     # 2.4-S1: before anything imports ledger, which a broken install may not have
        from .support_spool import entry
        return entry(args, index)
    from ..ledger import LedgerBusy
    try:
        return _route(args, index)
    except LedgerBusy as error:                      # KHOASO46: a held ledger reads as the command's own error, never as a traceback
        if args[index] == 'hook' and args[index + 1:index + 2] and args[index + 1] in HOOK_EVENTS: raise
        import json
        print(json.dumps({'error': str(error), 'type': type(error).__name__}, ensure_ascii=False))
        return 2


def _route(args, index):
    if args[index] == 'support':                     # 2.4-S1: the spool path first, so a report survives a broken runtime or ledger
        from .support_spool import entry
        return entry(args, index)
    rest = args[index + 1:]
    if args[index] == 'mau':                         # QLMAU: reads template files only; no owner verb, no ledger
        from .giao_viec import mau_main
        return mau_main(args)
    if args[index] == 'rehearsal':                   # DIENTAP: reads its two files and the repository's git; no ledger
        return rehearsal_main(rest)
    if args[index] == 'testfirst':                   # TESTTRUOC: reads files, runs the test command in a temp folder; no ledger
        return testfirst_main(rest)
    if args[index] == 'owner' and (rest[:1] == ['help'] or rest[-1:] in (['-h'], ['--help'])):
        from .owner_cli import syntax
        return syntax(rest)
    if args[index] == 'owner' and '--human' in args[index + 1:]:
        # The opt-in renderer runs the SAME owner guard and preserves its exit;
        # this route lets a refusal use human text without changing JSON callers.
        from .owner_cli import main as owner_main
        return owner_main(args)
    from .ownership import note_argv_state_root, refuse_argv  # C3: the owner's verbs are refused inside an AI tool session
    note_argv_state_root(args[:index])                        # dev25: the ledger this command opens, before the refusal is decided
    refused = refuse_argv(args[index:])
    if refused: return refused
    if args[index:index + 2] == ['eval', 'plan-metrics']:
        from .metrics import main as metrics_main
        return metrics_main(args)
    if args[index] == 'hook':
        from .hook_cli import main as hook_main
        return hook_main(args)
    if args[index] in ('init', 'doctor'):
        from .install import main as install_main
        return install_main(args)
    if args[index] == 'owner':
        from .owner_cli import main as owner_main
        return owner_main(args)
    if args[index] == 'decision':                    # SQD: the owner's decision book; not an owner verb (D1)
        from .sqd import main as decision_main
        return decision_main(args)
    if args[index] == 'compat':
        from .compat_cli import main as compat_main
        return compat_main(args)
    if args[index] == 'findings':
        from .findings import main as findings_main
        return findings_main(args[:index] + args[index + 1:])
    if args[index] == 'executor':
        from . import managed_cli
        if len(args) > index + 1 and args[index + 1] in managed_cli.COMMANDS:
            return managed_cli.main(args)
        from .executors import main as executor_main
        return executor_main(args)
    if args[index] == 'parts':
        from .session_runner import main as parts_main
        return parts_main(args)
    if args[index] == 'sandbox':                     # PHANCONG: one lead session of a plan with an assignment block, through a sandbox backend
        from .sandbox_run import main as sandbox_main
        return sandbox_main(args)
    if args[index] == 'engine-role':                 # VAINGOAI1: one role of an approved block, run by codex or kiro
        from .engine_role import main as engine_role_main
        return engine_role_main(args)
    if args[index] == 'slack':                       # SLACK1: the phone bell; token, setup, on and forget are owner verbs (ownership.OWNER_VERBS)
        from .slack_cli import main as slack_main
        return slack_main(args)
    if args[index] in ('outcome', 'continue', 'context', 'wiki'):
        from .evidence_cli import main as evidence_main
        return evidence_main(args)
    if args[index] == 'question':
        from .questions import main as question_main
        return question_main(args)
    if args[index] == 'estimate':
        from .estimates import main as estimate_main
        return estimate_main(args)
    if args[index] in ('incident', 'lesson', 'issue'):
        from .learning_cli import main as learning_main
        return learning_main(args)
    if args[index] == 'unknown':
        from .unknown_cli import main as unknown_main
        return unknown_main(args)
    if args[index] == 'engine':
        from .engine_cli import main as engine_main
        return engine_main(args)
    if args[index] == 'review':                      # RD-A2: advice on the check method (one block)
        from .review_advice import main as review_main
        return review_main(args)
    if args[index] == 'track':
        from .tracking_cli import main as track_main
        return track_main(args)
    if args[index] in ('notifications', 'desktop'):
        from .notification_cli import main as notification_main
        return notification_main(args)
    if args[index] == 'auto':                    # VONG1: one round of an owner-approved plan; refused in an AI session
        from .auto_run import main as auto_main
        return auto_main(args)
    if args[index] == 'release':                 # KHAIBAN: read-only
        from .release import main as release_main
        return release_main(args)
    from .plan_cli import main as v2_main
    return v2_main(args)


def rehearsal_main(rest):
    """`rehearsal check --shot <png> --log <jsonl> --commit <ref> [--repo <dir>]` (DIENTAP D5): prints each code of dientap.check_evidence and the
    screenshot's sha256; exit 0 with no code, 1 with a code, 2 on wrong use (a missing file, a ref that is not a commit). Writes nothing."""
    import argparse
    import hashlib
    import shutil
    import subprocess
    from pathlib import Path
    from . import dientap
    parser = argparse.ArgumentParser(prog='onecrew rehearsal')
    sub = parser.add_subparsers(dest='command', required=True)
    check = sub.add_parser('check', help='Check a screenshot and an e2e log (app then api, same trace, 2xx) against a commit. Read-only.')
    check.add_argument('--shot', required=True, type=Path); check.add_argument('--log', required=True, type=Path)
    check.add_argument('--commit', required=True); check.add_argument('--repo', type=Path, default=Path('.'))
    try:
        args = parser.parse_args(rest)
    except SystemExit as stop:
        return 2 if stop.code else 0
    try:
        shot, log = args.shot.read_bytes(), args.log.read_text(encoding='utf-8-sig')
        shot_time = args.shot.stat().st_mtime
    except (OSError, ValueError) as error:
        print(f'rehearsal check: cannot read the evidence files: {error}', file=sys.stderr)
        return 2
    git = shutil.which('git')
    ref = args.commit
    done = None
    if git and ref and not ref.startswith('-'):
        def git_out(*cmd):
            try:
                got = subprocess.run([git, '-C', str(args.repo), *cmd], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60)
            except (OSError, subprocess.TimeoutExpired):
                return ''
            return got.stdout.strip() if got.returncode == 0 else ''
        sha = git_out('rev-parse', '--verify', '--quiet', ref + '^{commit}')        # exactly one commit: a range is refused
        done = git_out('show', '-s', '--format=%ct', sha, '--') if len(sha) in (40, 64) and '\n' not in sha else ''
    stamp = done if done is not None else ''
    if not stamp.isdigit():
        print(f'rehearsal check: {ref!r} is not a commit of {args.repo}' + ('' if git else ' (git not found)'), file=sys.stderr)
        return 2
    codes = dientap.check_evidence(shot, log, {'commit_time': float(stamp), 'shot_time': shot_time})
    for code in codes: print(code)
    print('sha256 ' + hashlib.sha256(shot).hexdigest())
    return 1 if codes else 0


def testfirst_main(rest):
    """`testfirst cases|tests --file F` | `testfirst red --base REF --tests P [--tests P ...] [--repo DIR] [--max-minutes N] -- ARGV`
    | `testfirst green [--max-minutes N] -- ARGV` (TESTTRUOC, V7). Exit 0 pass, 1 refused ("[code] ..." first), 2 wrong use. No ledger."""
    import argparse
    from pathlib import Path
    from . import reply_frame
    argv = rest[rest.index('--') + 1:] if '--' in rest else []
    rest = rest[:rest.index('--')] if '--' in rest else rest
    parser = argparse.ArgumentParser(prog='onecrew testfirst')
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ('cases', 'tests'):
        sub.add_parser(name, help=f'Take the {name} of an answer file.').add_argument('--file', required=True, type=Path)
    red = sub.add_parser('red', help='Run the tests on the base tree: red by a failed assertion, never by an error.')
    red.add_argument('--base', required=True); red.add_argument('--tests', action='append', required=True)
    red.add_argument('--repo', type=Path, default=Path('.')); red.add_argument('--max-minutes', type=int, default=10)
    green = sub.add_parser('green', help='Run the tests here: every test passes.')
    green.add_argument('--max-minutes', type=int, default=10)
    try:
        args = parser.parse_args(rest)
    except SystemExit as stop:
        return 2 if stop.code else 0
    if args.command in ('cases', 'tests'):
        try:
            text = args.file.read_text(encoding='utf-8-sig')
        except (OSError, ValueError) as error:
            print(f'testfirst {args.command}: cannot read {args.file}: {error}', file=sys.stderr)
            return 2
        got = (reply_frame.take_cases if args.command == 'cases' else reply_frame.take_tests)(text)
        if not got['ok']:
            print(f'[{got["code"]}] {got["detail"]}')
            return 1
        fixed = f' (fixed: {", ".join(got["fixed"])})' if got['fixed'] else ''
        if args.command == 'tests':
            print('tests ' + ', '.join(got['files']) + fixed)
            return 0
        print(f'cases {len(got["cases"])}, owner_terminal {sum(c["kind"] == "owner_terminal" for c in got["cases"])}{fixed}')
        for case in got['cases']: print(f'  {case["id"]} {case["kind"]}: {case["given"]} -> {case["expect"]}')
        return 0
    if not argv:
        print(f'testfirst {args.command}: give the test command after --', file=sys.stderr)
        return 2
    try:
        if args.command == 'red':
            got, output = reply_frame.run_on_base(args.repo, args.base, args.tests, argv, max_minutes=args.max_minutes)
            code = {'red': None, 'error': 'red_by_error', 'green': 'not_red', 'none': 'no_tests_ran', 'working_code': 'working_code'}[got['state']]
        else:
            got, output = reply_frame.run_tests(argv, '.', args.max_minutes)
            code = None if got['state'] == 'green' else 'not_green'
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    line = f'{got["state"]} ran={got["ran"]} failures={got["failures"]} errors={got["errors"]}'
    if code is None:
        print(line)
        return 0
    print(f'[{code}] {line}')
    print('\n'.join(output.strip().splitlines()[-12:]))
    return 1


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    index = 0
    while index < len(args):
        if args[index] in ('--project', '--state-root'):
            index += 2
        elif args[index].startswith(('--project=', '--state-root=')):
            index += 1
        else:
            break
    if len(args) > index and args[index] == '--version':
        from importlib import metadata
        from pathlib import Path
        import onecrew
        here = Path(onecrew.__file__).resolve().parent
        project = here.parent / 'pyproject.toml'
        if project.is_file():                          # a checkout: its own pyproject, never a stale egg-info beside it (review dev7 R7-14)
            import re
            found = re.search(r'(?m)^version = "([^"]+)"', project.read_text(encoding='utf-8', errors='replace'))
            print(f'onecrew {found.group(1) if found else "unknown"} (checkout: {here.parent})')
            return 0
        try:
            dist = metadata.distribution('onecrew')
            installed = Path(dist.locate_file('onecrew')).resolve()
            print(f'onecrew {dist.version}' + ('' if installed == here else f' (installed; the code running is {here})'))
        except metadata.PackageNotFoundError:
            print(f'onecrew unknown (not installed: the code running is {here})')
        return 0
    if len(args) <= index or args[index] in ('--help', '-h'):
        print('OneCrew: --project <path> <group> <command> [options]\n' + help_lines() + DECISION_HELP +
              'Use <group> <command> --help for options. Durable commands accept --state-root before group.')
        return 0
    if args[index] == 'support':                     # before route(): route imports ownership -> ledger, which a broken install may not have
        from .support_spool import entry
        return entry(args, index)
    if args[index] in GROUPS + INSTALLED_GROUPS or args[index:index + 2] == ['eval', 'plan-metrics']: return route(args, index)
    print(f'onecrew: unknown group "{args[index]}". This install has: {", ".join(GROUPS + INSTALLED_GROUPS)}. The other groups run from a checkout (onecrew_cli.py).',
          file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main())
