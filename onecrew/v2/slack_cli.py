"""slack_cli: `onecrew slack token | setup | replies | on | preview | status | off | forget` (the phone bell); `run` is the scheduled task's own command.

token, setup, on and forget are the owner's own verbs: each refuses inside an AI session before anything else. preview, status and off are open to
everyone; preview and status use no network and never read the token store; run reads it, so an AI session is refused there too. One JSON line
out; exit 0 done, 2 refused or failed. The token is never printed, in an error text included: every failure text is fixed."""
import argparse
import json
import os
import sys
from pathlib import Path

from ..ledger import LedgerError
from . import ownership, slack_config, slack_filter, slack_inbox, slack_send, slack_token, slack_turns, where

USAGE = 'Lệnh slack chưa có: dùng token, setup, on, preview, status, off hay forget'
BAD_ARGS = 'Tham số lệnh slack không đúng: dùng token, setup --channel C... --user U... hay setup --threads on|off [--threads-channel C...], setup --replies on|off, setup --reply-folder <thư mục>|off, replies [--plan TÊN], on, preview, status, off hay forget'
NO_TOKEN = 'Chưa có token Slack: chạy slack token trước'
NO_SCOPE = 'Slack thiếu quyền chat:write.customize: thêm quyền này ở Bot Token Scopes của ứng dụng rồi bấm Reinstall to Workspace'
NO_TASK = 'Không xoá được tác vụ hẹn giờ Slack'
UNKNOWN = 'Lệnh slack gặp lỗi không rõ'
NO_READ_SCOPE = ('Slack thiếu quyền đọc trả lời, chưa bật: thêm channels:history (kênh công khai) hoặc groups:history (kênh riêng) ở Bot Token Scopes, '
                 'bấm Reinstall to Workspace rồi chạy lại lệnh này')


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise LedgerError(BAD_ARGS)


def _strip(args):
    """`args` without the group word: the global options come first, as in cli.main."""
    index = 0
    while index < len(args):
        if args[index] in ('--project', '--state-root'): index += 2
        elif args[index].startswith(('--project=', '--state-root=')): index += 1
        else: break
    return args[:index] + args[index + 1:] if index < len(args) and args[index] == 'slack' else args


def _parse(args):
    parser = _Parser(prog='onecrew slack', allow_abbrev=False, add_help=False)
    parser.add_argument('--project', type=Path, default=Path.cwd())
    parser.add_argument('--state-root', type=Path)
    parser.add_argument('--channel')
    parser.add_argument('--user')
    parser.add_argument('--threads', nargs='?', const='show')
    parser.add_argument('--threads-channel')
    parser.add_argument('--replies')
    parser.add_argument('--reply-folder')
    parser.add_argument('--plan')
    parser.add_argument('--again', action='store_true')
    parser.add_argument('command', nargs='?')
    return parser.parse_args(args)


def _root(parsed):
    return where.state_root_for(parsed.project, parsed.state_root) or where.default_state_root()


def _token(getpass, store):
    ownership.refuse_in_ai_session('slack token')
    slack_token.write(slack_token.prompt_token(getpass) if getpass is not None else slack_token.prompt_token(), store)
    return {'saved': True}


def _client(client, store):
    """The injected client (tests), else one made from the stored token; None when there is no token."""
    if client is not None: return client
    token = slack_token.read(store)
    return slack_send.SlackClient(token) if token else None


def _setup(parsed, client, store):
    ownership.refuse_in_ai_session('slack setup')
    slack_config.require_real_local()
    if parsed.reply_folder is not None: return _reply_folder(parsed)
    if parsed.replies is not None: return _replies(parsed, client, store)
    if parsed.threads is not None: return _threads(parsed, client, store)
    if parsed.threads_channel is not None: raise LedgerError(BAD_ARGS)
    channel, user = slack_config.check_channel(parsed.channel), slack_config.check_user(parsed.user)
    client = _client(client, store)
    if client is None: raise LedgerError(NO_TOKEN)
    dm = slack_send.open_dm(client, user)
    slack_send.post(client, dm, 'Thử OneCrew: tin riêng nhận được.')
    slack_send.post(client, channel, slack_filter.channel_line(user, 'Thử OneCrew: tin kênh có gắn tên bạn.'))
    from . import slack_sync
    root = _root(parsed)
    old = slack_config.load(root)
    if old: slack_sync.stamp(root, old.get('threads_channel') or old['channel'])
    slack_config.save(root, channel, user)
    slack_turns.board_retry(root)
    return {'saved': True, 'dm': True, 'channel': True}


def _threads(parsed, client, store):
    """`slack setup --threads on|off` (the owner's verb: already refused in an AI session above). On sends a test head message and one test line under it, and
    turns the thread sync on only when both arrive; off sends nothing."""
    if parsed.threads not in ('on', 'off'): raise LedgerError(BAD_ARGS)
    if parsed.channel or parsed.user: raise LedgerError('--threads dùng kênh đã lưu: không kèm --channel hay --user')
    if parsed.threads_channel is not None:
        if parsed.threads != 'on': raise LedgerError(BAD_ARGS)
        slack_config.check_channel(parsed.threads_channel)
    root = _root(parsed)
    config = slack_config.load(root)
    if config is None: raise LedgerError(slack_turns.NO_CONFIG)
    if parsed.threads == 'off':
        slack_config.set_threads(root, False)
        return {'threads': False}
    client = _client(client, store)
    if client is None: raise LedgerError(NO_TOKEN)
    if config.get('threads'): slack_config.set_threads(root, False)     # off while the test goes: a failed test leaves it off
    try:
        target = parsed.threads_channel or config.get('threads_channel') or config['channel']
        head = slack_send.post(client, target, 'Thử OneCrew: luồng thử.', username='Lead (AI)', icon_emoji=':compass:')
        slack_send.post(client, target, 'Thử OneCrew: dòng của một vai.', thread_ts=head, username='Dev (AI)', icon_emoji=':hammer_and_wrench:')
    except slack_send.SendError as problem:
        if 'missing_scope' in str(problem): raise LedgerError(NO_SCOPE) from None
        raise
    from . import slack_sync
    slack_sync.reseed(root, target, config.get('threads_channel') or config['channel'])
    #                                                 off then on again: what the stories hold now is not sent back; the switch goes on last
    slack_config.set_threads(root, True, parsed.threads_channel)
    return {'threads': True}


def _reply_folder(parsed):
    """`slack setup --reply-folder <folder>|off` (the owner's verb): sessions started in that one folder may take notes too."""
    if any(v is not None for v in (parsed.replies, parsed.threads, parsed.threads_channel, parsed.channel, parsed.user)): raise LedgerError(BAD_ARGS)
    where_ = None
    if parsed.reply_folder != 'off':
        if not Path(parsed.reply_folder).is_dir(): raise LedgerError('Không thấy thư mục đó')
        where_ = os.path.realpath(parsed.reply_folder)
    slack_inbox.set_extra(_root(parsed), where_)
    return {'reply_folder': where_}


def _replies(parsed, client, store):
    """`slack setup --replies on|off` (the owner's verb). On needs the threads: a notice is posted, the read scope is tried on it, and only messages after it
    are ever read. On when it is already on changes nothing, so no waiting message is skipped."""
    if parsed.replies not in ('on', 'off') or parsed.channel or parsed.user or parsed.threads is not None or parsed.threads_channel is not None: raise LedgerError(BAD_ARGS)
    root = _root(parsed)
    config = slack_config.load(root)
    if config is None: raise LedgerError(slack_turns.NO_CONFIG)
    if parsed.replies == 'off':
        slack_config.set_replies(root, False)
        return {'replies': False}
    if not config.get('threads'): raise LedgerError('Bật luồng trước: slack setup --threads on')
    if config.get('replies') and slack_inbox.ready(root): return {'replies': True}
    client = _client(client, store)
    if client is None: raise LedgerError(NO_TOKEN)
    channel = config.get('threads_channel') or config['channel']
    since = slack_inbox.open_reading(client, channel)
    if since is None: raise LedgerError(NO_READ_SCOPE)
    slack_inbox.start(root, since)
    slack_config.set_replies(root, True)
    return {'replies': True}


def _pull(parsed):
    """`slack replies`: open to an AI session, no network and no token: the waiting notes, marked handed over."""
    from .hook_cli import utf8_streams
    utf8_streams()                                  # before a note is claimed: a pipe with a code page would lose what it cannot write
    reader = os.environ.get('CLAUDE_CODE_SESSION_ID', '') if ownership.in_ai_session() else None
    return slack_inbox.pull(_root(parsed), parsed.project, parsed.plan, reader=reader, again=parsed.again)


def _preview(parsed):
    root = _root(parsed)
    if parsed.threads is not None:
        from . import slack_sync
        return {'threads': slack_sync.preview(root)}
    return {'messages': [{'dm': m['dm'], 'channel': m['channel']} for m in slack_turns.messages(root, slack_config.load(root))]}


def _off(parsed, runner):
    if not slack_turns.delete_task(_root(parsed), runner): raise LedgerError(NO_TASK)
    return {'off': True, 'token_kept': True}


def _on(parsed, runner, store):
    ownership.refuse_in_ai_session('slack on')
    slack_config.require_real_local()
    root = _root(parsed)
    if slack_config.load(root) is None: raise LedgerError(slack_turns.NO_CONFIG)
    if not slack_token.exists(store): raise LedgerError(NO_TOKEN)
    slack_turns.create_task(root, runner)           # the sent table is kept: turning it on again after a runtime upgrade sends no new summary
    return {'on': True, 'every_minutes': 1}


def _status(parsed, runner):
    return slack_turns.status(_root(parsed), runner)


def _run(parsed, client, store):
    made = _client(client, store)                   # the stored token is read here: an AI session is refused before the store is touched
    if made is None: raise LedgerError(NO_TOKEN)
    return slack_turns.run_once(_root(parsed), made)


def _forget(parsed, client, runner, store):
    ownership.refuse_in_ai_session('slack forget')
    revoked = False
    try:
        held = slack_token.exists(store)
        if held:
            made = _client(client, store)
            revoked = bool(made is not None and slack_send.revoke(made))
    except (LedgerError, OSError):
        revoked = False                 # the store cannot be read, no network or Slack refused: nothing is revoked, the local copy is still removed below
    failure = None
    for step in (lambda: slack_token.forget_local(store), lambda: slack_turns.delete_task(_root(parsed), runner) or _no_task(),
                 lambda: slack_config.clear(_root(parsed)), lambda: slack_inbox.clear(_root(parsed))):
        try:
            step()                      # every step runs even when an earlier one failed; the first failure is reported at the end
        except LedgerError as error:
            failure = failure or error
    if failure: raise failure
    return {'forgotten': True, 'revoked': revoked}


def _no_task():
    raise LedgerError(NO_TASK)


def main(args=None, client=None, runner=None, getpass=None, store=None):
    args = list(sys.argv[1:] if args is None else args)
    try:
        parsed = _parse(_strip(args))
        if (parsed.plan is not None or parsed.again) and parsed.command != 'replies': raise LedgerError(BAD_ARGS)
        if parsed.command == 'token': value = _token(getpass, store)
        elif parsed.command == 'setup': value = _setup(parsed, client, store)
        elif parsed.command == 'on': value = _on(parsed, runner, store)
        elif parsed.command == 'preview': value = _preview(parsed)
        elif parsed.command == 'status': value = _status(parsed, runner)
        elif parsed.command == 'off': value = _off(parsed, runner)
        elif parsed.command == 'forget': value = _forget(parsed, client, runner, store)
        elif parsed.command == 'run': value = _run(parsed, client, store)
        elif parsed.command == 'replies': value = _pull(parsed)
        else: raise LedgerError(USAGE)
    except LedgerError as error:
        print(json.dumps({'error': str(error), 'type': 'LedgerError'}, ensure_ascii=False))
        return 2
    except Exception:                    # noqa: BLE001 - a fixed text: the cause may hold the token
        print(json.dumps({'error': UNKNOWN, 'type': 'LedgerError'}, ensure_ascii=False))
        return 2
    print(json.dumps(value, ensure_ascii=False))
    return 0


if __name__ == '__main__': sys.exit(main())
