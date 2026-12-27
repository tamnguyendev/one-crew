"""`onecrew owner approve|accept|enforce|record` (G2): the owner's verbs under one name, in place of the four scripts/owner/*.ps1.

Each one is the older command with `--by owner` fixed, run through the same code, so the output and the checks are the same:
  owner approve <plan> --reference R [--choose X] [--tick I]... [--revision N]   = plan approve --by owner
  owner accept <plan> --artifact-sha S --reference R                            = plan accept --by owner
  owner enforce <plan> [--mode log|enforce] [--reference R]                     = hook mode <mode> --by owner --plan <plan>
  owner record --plan P --milestone M --result pass|fail|inconclusive --artifact-sha S --receipt-file F --reference R
                                                                                = verdict record --by owner
  owner close <plan> --reference R [--dry-run]                                  = plan close --by owner (DONGVIEC)
  owner batch-confirm --reference R --page-sha S                                = plan batch-confirm --by owner (BAMTHAT)
  owner card <plan> --revision N [--choose X]                                   = read only: the approval card of the plan box (DUYETALLOW)
They are refused inside an AI tool session: ownership.OWNER_VERBS names the first four, and the code they call refuses too (C3, C11); owner close is
refused by the code it calls (plan.close -> require_owner -> refuse_in_ai_session), its dry run included.
"""
import argparse
import contextlib
import datetime as dt
import hashlib
import io
import json
import os
from pathlib import Path

from ..display_core import safe
from .messages import OWNER_HUMAN, t


def _option(glob, name):
    """The value of a global option (--project, --state-root) given before `owner`, or None."""
    for index, word in enumerate(glob):
        if word == name and index + 1 < len(glob): return glob[index + 1]
        if word.startswith(name + '='): return word.split('=', 1)[1]
    return None


def standing_note(glob, plan, value):
    """GSDP-A (D6): the giao_viec.STANDING_HUMAN line of an approved standing plan, else None. The expiry is read back from the ledger
    (active_plan.build: the approval time + budget.time), shown in the machine's local time; when it cannot be read, the rule itself is shown."""
    contract = value.get('contract') if isinstance(value, dict) else None
    if not isinstance(contract, dict) or not contract.get('standing'): return None
    from . import giao_viec
    minutes = (contract.get('budget') or {}).get('time')
    expires = None
    try:
        from ..ledger import Ledger
        from . import active_plan, where
        project = Path(_option(glob, '--project') or os.environ.get('CLAUDE_PROJECT_DIR') or Path.cwd())
        state = value.get('state_root') or where.state_root_for(project, _option(glob, '--state-root'))
        document = active_plan.build(Ledger(project, state), plan)
        expires = dt.datetime.fromisoformat(document['expires']).astimezone().strftime('%Y-%m-%d %H:%M') + giao_viec.LOCAL_TIME
    except Exception:                                    # noqa: BLE001 - the approval is recorded; only the date is not shown
        pass
    return giao_viec.STANDING_HUMAN.format(plan=plan, expires=expires or giao_viec.EXPIRY_RULE.format(minutes=minutes), minutes=minutes)


def _parser():
    parser = argparse.ArgumentParser(prog='onecrew owner', description=t('owner.description'))
    verbs = parser.add_subparsers(dest='verb', required=True)
    p = verbs.add_parser('approve', help=t('owner.approve'))
    p.add_argument('plan'); p.add_argument('--reference', required=True, help=t('owner.reference')); p.add_argument('--choose', metavar=t('owner.metavar_option'))
    p.add_argument('--side', action='append', default=[], metavar='CODE=lead|covan')
    p.add_argument('--tick', action='append', default=[], metavar=t('owner.metavar_item')); p.add_argument('--revision', type=int)
    p.add_argument('--estimate-file', type=Path)
    p = verbs.add_parser('answer', help='Record a choice on a current request; it does not approve a plan.')
    p.add_argument('request'); p.add_argument('--revision', required=True)
    p.add_argument('--choice', required=True); p.add_argument('--reference', required=True)
    p = verbs.add_parser('accept', help=t('owner.accept'))
    p.add_argument('plan'); p.add_argument('--artifact-sha', required=True); p.add_argument('--reference', required=True, help=t('owner.reference'))
    p.add_argument('--revision', type=int, help='Refuse acceptance when the current revision differs.')
    p = verbs.add_parser('enforce', help=t('owner.enforce'))
    p.add_argument('plan'); p.add_argument('--mode', choices=['enforce', 'log'], default='enforce'); p.add_argument('--reference', default=t('owner.enforce_reference'))
    p = verbs.add_parser('close', help=t('owner.close'))
    p.add_argument('plan'); p.add_argument('--reference', required=True, help=t('owner.close_reference'))
    p.add_argument('--dry-run', action='store_true', help=t('owner.close_dry_run'))
    p = verbs.add_parser('batch-confirm', help=t('owner.batch_confirm'))
    p.add_argument('--reference', required=True, help=t('owner.reference')); p.add_argument('--page-sha', required=True, help=t('owner.page_sha'))
    p = verbs.add_parser('revert-record', help=t('owner.revert_record'))
    p.add_argument('plan'); p.add_argument('--reference', required=True, help=t('owner.reference'))
    p = verbs.add_parser('record', help=t('owner.record'))
    p.add_argument('--plan', required=True); p.add_argument('--milestone', required=True); p.add_argument('--result', required=True, choices=['pass', 'fail', 'inconclusive'])
    p.add_argument('--artifact-sha', required=True); p.add_argument('--receipt-file', required=True, type=Path); p.add_argument('--reference', required=True, help=t('owner.reference'))
    p = verbs.add_parser('release-accept', help='Accept every listed work of a release and the release plan with one sentence (see: release status).')
    p.add_argument('plan'); p.add_argument('--artifact-sha', required=True); p.add_argument('--status-sha', required=True)
    p.add_argument('--reference', required=True, help=t('owner.reference'))
    p = verbs.add_parser('card', help='Read only: check that a plan is ready for the plan box and print its approval card (DUYETALLOW)')
    p.add_argument('plan'); p.add_argument('--revision', type=int, required=True); p.add_argument('--choose')
    parser.add_argument('--human', action='store_true', default=argparse.SUPPRESS, help='Human-readable result; JSON remains the default.')
    for command in verbs.choices.values():
        command.add_argument('--human', action='store_true', default=argparse.SUPPRESS)
    return parser


def syntax(rest):
    """Render argparse help only. 'owner help approve' also works under the host's owner-command deny patterns."""
    parser = _parser()
    if rest[:1] == ['help']:
        if len(rest) > 2:
            parser.print_usage()
            return 2
        rest = rest[1:] + ['--help']
    try:
        parser.parse_args(rest)
    except SystemExit as result:
        return result.code
    # For example, '-- --help' supplied as a positional value. No mutation route here.
    return 2


def translate(args):
    """(module, argv) of the older command a parsed `owner` verb stands for (--by owner fixed)."""
    if args.verb == 'answer':
        return 'questions', ['question', 'answer', args.request, '--revision', str(args.revision), '--choice', args.choice, '--reference', args.reference]
    if args.verb == 'approve':
        argv = ['plan', 'approve', args.plan, '--by', 'owner', '--reference', args.reference]
        argv += ['--revision', str(args.revision)] if args.revision is not None else []
        argv += [x for tick in args.tick for x in ('--tick', tick)]
        argv += ['--choose', args.choose] if args.choose else []
        argv += [w for s in args.side for w in ('--side', s)]
        argv += ['--estimate-file', str(args.estimate_file)] if args.estimate_file else []
        return 'plan_cli', argv
    if args.verb == 'accept':
        argv = ['plan', 'accept', args.plan, '--by', 'owner', '--reference', args.reference, '--artifact-sha', args.artifact_sha]
        return 'plan_cli', argv + (['--revision', str(args.revision)] if args.revision is not None else [])
    if args.verb == 'release-accept':  # MOTLENH47
        return 'release', ['release', 'accept', args.plan, '--by', 'owner', '--reference', args.reference,
                           '--artifact-sha', args.artifact_sha, '--status-sha', args.status_sha]
    if args.verb == 'enforce':
        return 'hook_cli', ['hook', 'mode', args.mode, '--by', 'owner', '--plan', args.plan, '--reference', args.reference]
    if args.verb == 'batch-confirm':   # BAMTHAT
        return 'plan_cli', ['plan', 'batch-confirm', '--by', 'owner', '--reference', args.reference, '--page-sha', args.page_sha]
    if args.verb == 'revert-record':   # DUYETMUC47
        return 'plan_cli', ['plan', 'revert-record', args.plan, '--by', 'owner', '--reference', args.reference]
    if args.verb == 'close':           # DONGVIEC
        return 'plan_cli', ['plan', 'close', args.plan, '--by', 'owner', '--reference', args.reference] + (['--dry-run'] if args.dry_run else [])
    return 'plan_cli', ['verdict', 'record', '--plan', args.plan, '--milestone', args.milestone, '--result', args.result, '--by', 'owner',
                        '--artifact-sha', args.artifact_sha, '--receipt-file', str(args.receipt_file), '--reference', args.reference]


def _human_result(parsed, code, output, errors='', *, refused=False, glob=()):
    """Only a typed receipt supports success; an exit code alone never does."""
    try: value = json.loads(output)
    except (ValueError, TypeError): value = None
    success = None
    if code == 0 and isinstance(value, dict) and not value.get('error'):
        revision = value.get('approved_revision')
        if parsed.verb == 'release-accept' and value.get('release_accepted') == parsed.plan and not value.get('not_done'):
            success = OWNER_HUMAN['accepted'].format(plan=parsed.plan, revision=value.get('revision'), artifact=parsed.artifact_sha)
            for line in value.get('listed') or (): print(safe(line, 1000))
        if parsed.verb == 'approve' and value.get('status') in ('approved', 'accepted') and revision is not None and (parsed.revision is None or parsed.revision == revision):
            success = OWNER_HUMAN['approved'].format(plan=parsed.plan, revision=revision)
        elif parsed.verb == 'accept' and value.get('status') == 'accepted':
            success = OWNER_HUMAN['accepted'].format(plan=parsed.plan, revision=value.get('revision'), artifact=parsed.artifact_sha)
        elif parsed.verb == 'answer' and value.get('request_id') == parsed.request and str(value.get('revision')) == str(parsed.revision) and value.get('choice') == parsed.choice:
            success = OWNER_HUMAN['answered'].format(choice=parsed.choice, request=parsed.request)
        elif parsed.verb == 'enforce' and value.get('mode') == parsed.mode and value.get('exported') is True:
            success = OWNER_HUMAN['enforced'].format(mode=parsed.mode, plan=parsed.plan)
        elif parsed.verb == 'close' and parsed.dry_run and value.get('dry_run') is True and value.get('written') is False:
            success = OWNER_HUMAN['close_dry_run'].format(plan=value.get('plan'), status=value.get('status'))
        elif parsed.verb == 'close' and not parsed.dry_run and value.get('status') == 'closed' and value.get('closed_now'):
            success = OWNER_HUMAN['closed'].format(plan=parsed.plan, status=value['closed_now'].get('previous_status'))
        elif parsed.verb == 'batch-confirm' and value.get('page_sha') == parsed.page_sha:
            success = OWNER_HUMAN['batch_confirmed'].format(seen=len(value.get('seen') or ()), accepted=len(value.get('accepted') or ()),
                                                            refused=len(value.get('refused') or ()))
            for item in value.get('refused') or ():
                success += OWNER_HUMAN['batch_refused'].format(plan=item.get('plan'), why=item.get('why'))
        elif parsed.verb == 'revert-record' and value.get('status') == 'approved' and value.get('approved_revision'):
            success = OWNER_HUMAN['reverted'].format(plan=parsed.plan, revision=value['approved_revision'])
        elif parsed.verb == 'record':
            last = next((m.get('last_verdict') or {} for m in value.get('milestones', [])
                         if m.get('id') == parsed.milestone), {})
            try:
                receipt = hashlib.sha256(parsed.receipt_file.read_bytes()).hexdigest()
            except OSError:
                receipt = None
            if (receipt and receipt == last.get('receipt') and last.get('by') == 'owner' and
                    last.get('result') == parsed.result and last.get('artifact_sha') == parsed.artifact_sha):
                success = OWNER_HUMAN['recorded'].format(plan=parsed.plan, milestone=parsed.milestone, result=parsed.result)
    if success:
        print(safe(success, 1000))
        note = standing_note(list(glob), parsed.plan, value) if parsed.verb == 'approve' else None
        if note: print(safe(note, 1000))
        for _code, text in value.get('warnings') or ():           # dev14: words that may be technical; a warning, never a refusal
            print(safe(OWNER_HUMAN['warning'].format(text=text), 1000))
        if value.get('post_commit_errors'):
            print(safe(OWNER_HUMAN['sync_error'].format(error=json.dumps(value['post_commit_errors'], ensure_ascii=False)), 2000))
        print(OWNER_HUMAN['next'])
        if value.get('state_root'): print(safe(OWNER_HUMAN['ledger'].format(root=value['state_root']), 1000))
        for line in (value.get('chat_approval') or {}).get('report') or ():      # BANDUYET: enforce and doctor, as the owner's script printed them
            print(safe(line, 1000))
    else:
        detail = value.get('error') if isinstance(value, dict) else output
        if parsed.verb == 'enforce' and isinstance(value, dict) and value.get('mode_committed') is True:
            print(safe(OWNER_HUMAN['export_error'].format(mode=value.get('mode')), 1000))
        elif parsed.verb == 'enforce' and 'no mode was changed' in str(detail):
            print(OWNER_HUMAN['mode_refused'])
        elif parsed.verb == 'approve' and code and isinstance(value, dict) and value.get('type') == 'LedgerError' and (
                str(detail).startswith('Approve refused: step 0 is not done') or '[owner_view_' in str(detail)):
            if '[owner_view_' in detail:
                print(OWNER_HUMAN['presentation'])
            else:
                print(OWNER_HUMAN['step0'])
            if '[advice_missing]' in detail:
                print(safe(OWNER_HUMAN['advice'].format(plan=parsed.plan), 1000))
            if '[options_not_chosen]' in detail or '[choose_unknown]' in detail:
                print(OWNER_HUMAN['choose'])
        elif refused and 'AI tool session' in str(detail):
            print(OWNER_HUMAN['terminal'])
        elif refused:
            print(OWNER_HUMAN['missing'])
        elif str(detail).startswith(('Only the latest revision (', 'Cannot accept: expected revision ', 'Stale request revision')):
            print(OWNER_HUMAN['stale'])
        else:
            print(OWNER_HUMAN['unknown'])
        if detail: print(safe(detail, 2000))
        if errors: print(safe(errors, 2000))
        if refused: print(OWNER_HUMAN['retry'])
        if code == 0: code = 1  # No valid receipt: never offer a successful process exit to another consumer.
    return code


def main(args):
    """`args` is the whole command line, global options (--project, --state-root) first, then `owner <verb> ...`."""
    index = 0
    while index < len(args) and args[index] != 'owner': index += 1
    glob, rest = list(args[:index]), list(args[index + 1:])
    human = '--human' in rest
    if human:
        errors = io.StringIO()
        try:
            with contextlib.redirect_stderr(errors): parsed = _parser().parse_args(rest)
        except SystemExit as result:
            if result.code:
                print(OWNER_HUMAN['invalid'])
                print(safe(errors.getvalue(), 2000))
            return result.code
    else:
        parsed = _parser().parse_args(rest)
    if parsed.verb == 'card':        # DUYETALLOW: read only, not an owner verb, so it runs in an AI session
        from .chat_approval import owner_card
        return owner_card(glob, parsed)
    module, argv = translate(parsed)
    chat = False
    if parsed.verb == 'approve':     # BANDUYET: in an AI session the approval is the chat one, which checks the owner's own words
        from . import ownership
        ownership.note_argv_state_root(glob)
        chat = ownership.owner_refused()
    if chat:
        from .chat_approval import approve
        run = lambda _argv: approve(glob, parsed)
    elif module == 'questions':
        from .questions import main as run
    elif module == 'hook_cli':
        from .hook_cli import main as run
    elif module == 'release':
        from .release import main as run
    else:
        from .plan_cli import main as run
    if not human: return run(glob + argv)
    from . import ownership
    output, errors = io.StringIO(), io.StringIO()
    ownership.note_argv_state_root(glob)             # dev25: before the refusal is decided
    with contextlib.redirect_stdout(output): refused = ownership.refuse_argv(['owner', *rest])
    if refused: return _human_result(parsed, refused, output.getvalue(), refused=True)
    from .tracking import REFERENCE_PLACEHOLDER
    if getattr(parsed, 'reference', None) == REFERENCE_PLACEHOLDER or getattr(parsed, 'choose', None) == '<option-id>':
        return _human_result(parsed, 2, json.dumps({'error': OWNER_HUMAN['placeholder']}), refused=True)
    try:
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors): code = run(glob + argv)
    except SystemExit as result:
        code = result.code
    except Exception as error:
        code = 1
        output.write(json.dumps({'error': str(error), 'type': type(error).__name__}, ensure_ascii=False))
    return _human_result(parsed, code, output.getvalue(), errors.getvalue(), refused=chat and bool(code), glob=glob)
