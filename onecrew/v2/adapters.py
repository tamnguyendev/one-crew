"""BONOI: the adapter table, the ONE place under onecrew/ that names a vendor or a vendor's CLI.

`TABLE = {name: Executor}`. The core asks an adapter's declaration (features, capabilities, token_unit, provider) through
`executors.declaration_of`, and sends it commands only through `Dispatcher.send`. The only command is `open_unattended`: the adapter RETURNS how to
open a session (the argv, a function that reads the result, and one that reads the tokens a session without a result had used); it opens nothing.
Running, stopping the whole tree and recovering a session is the old run machine's (process_core.Supervisor), the same for every vendor. The
format of a vendor's session log is read only here. Attaching another vendor later is one more row here.
"""
import json
import os
import re
import threading
import time
from pathlib import Path

from ..ledger import LedgerError
from . import claude_cli, executors

TOOLS = 'Read,Glob,Grep,Edit,Write,Bash'
LOG_LIMIT = 50 * 1024 * 1024       # the most of a session log that is read; a longer one gives no figure, never a total of its beginning
TOKENS = {'input': 'input_tokens', 'output': 'output_tokens', 'cache_write': 'cache_creation_input_tokens', 'cache_read': 'cache_read_input_tokens'}
LOG_NAME = 200      # a longer encoded folder name is cut there by the CLI, which then adds a dash and a short hash
READ_SECONDS = 2.0      # D6: the Stop hook and the runner never wait longer than this for a session log
READ_BLOCK = 1 << 20


def in_time(work):
    """`work(deadline)` in a daemon thread -> its result when it was done by the deadline, READ_SECONDS after this call; else None, also when
    it fails or no thread can be started. It never raises. D6: the caller (the Stop hook, the runner for every adapter's reader) waits for
    what is left until the deadline and no longer, also when the system blocks in a listing, an open or a read; a result that comes later is
    not used, and a thread left behind ends with the process."""
    try:
        deadline = time.monotonic() + READ_SECONDS
        found = []

        def read():
            try:
                value = work(deadline)
                found.append((time.monotonic(), value))      # when it was done: a late result counts for nothing
            except BaseException:
                pass

        thread = threading.Thread(target=read, daemon=True)
        thread.start()
        thread.join(max(0.0, deadline - time.monotonic()))
        if not found: return None
        done, value = found[0]
        return value if done <= deadline else None
    except Exception:
        return None


def _log_usage(path, deadline):
    """read_usage without the bound on the wait: read in blocks, given up past LOG_LIMIT or past `deadline`."""
    data = bytearray()
    with open(path, 'rb') as stream:
        while len(data) <= LOG_LIMIT:
            if time.monotonic() > deadline: return None
            block = stream.read(min(READ_BLOCK, LOG_LIMIT + 1 - len(data)))
            if not block: break
            data += block
    if len(data) > LOG_LIMIT: return None
    seen, model = {}, None
    for number, line in enumerate(data.split(b'\n')):
        if b'"usage"' not in line: continue
        if time.monotonic() > deadline: return None      # never a total of the beginning
        try: row = json.loads(line)
        except (ValueError, RecursionError): continue      # a session that was stopped may leave half a line
        message = row.get('message') if isinstance(row, dict) and row.get('type') == 'assistant' else None
        usage = message.get('usage') if isinstance(message, dict) else None
        if not isinstance(usage, dict): continue
        counts = {name: usage.get(key) for name, key in TOKENS.items()}
        counts = {name: n if type(n) is int and 0 <= n <= 10**15 else 0 for name, n in counts.items()}
        seen[message['id'] if isinstance(message.get('id'), str) else number] = counts
        named = message.get('model')
        if isinstance(named, str) and named and not named.startswith('<'): model = named
    total = {name: sum(counts[name] for counts in seen.values()) for name in TOKENS}
    return {'tokens': total, 'model': model} if any(total.values()) else None


def read_usage(path):
    """The tokens a session log (.jsonl) records -> {'tokens': {input, output, cache_write, cache_read}, 'model': str or None}: the usage of its
    assistant rows, each message.id once (its last row). None when the file cannot be read, is longer than LOG_LIMIT, records no usage or is
    not read within READ_SECONDS. It never raises and never waits longer."""
    return in_time(lambda deadline: _log_usage(path, deadline))


def log_folder(workdir):
    """Where the CLI keeps the logs of the sessions of one working folder: <config>/projects/<the path, every other character a dash>."""
    projects = Path(os.environ.get('CLAUDE_CONFIG_DIR') or Path.home() / '.claude') / 'projects'
    name = re.sub(r'[^A-Za-z0-9]', '-', os.path.abspath(workdir))
    if len(name) <= LOG_NAME: return projects / name
    found = list(projects.glob(name[:LOG_NAME] + '-*'))
    return found[0] if len(found) == 1 else None      # two folders share the cut name: neither is taken


def partial_usage(workdir):
    """The tokens of the newest session log of `workdir`, also of a session that was stopped before it printed its result; None when there is
    no log, it cannot be read or is not found and read within READ_SECONDS. It never raises and never waits longer."""
    def work(deadline):
        newest = max(log_folder(workdir).glob('*.jsonl'), key=lambda p: p.stat().st_mtime_ns)
        found = _log_usage(newest, deadline)
        return found['tokens'] if found else None

    return in_time(work)


def parse_result(text):
    """The JSON a `claude -p --output-format json` run prints -> {'text', 'spent'} (spent in USD, or None)."""
    try:
        body = json.loads(text)
    except ValueError as error:
        raise LedgerError('the session did not print JSON: ' + str(error)) from error
    if not isinstance(body, dict) or body.get('is_error') or not isinstance(body.get('result'), str):
        raise LedgerError('the session ended in an error: ' + str(body.get('result') if isinstance(body, dict) else body)[:300])
    return {'text': body['result'], 'spent': body.get('total_cost_usd')}


class ClaudeCodeSession(executors.Executor):
    declaration = executors.Declaration(
        'claude-code', 'session', ('open_unattended',), (), provider='claude', token_unit='usd',
        features=('unattended', 'subagents', 'peer_messaging', 'pre_tool_block', 'observe_events', 'token_report', 'identity_observed'))

    def open_unattended(self, spec):
        """spec = {run, part, workdir, brief, files, model, minutes}. The brief goes through stdin, never the command line."""
        argv = [*claude_cli.cli_argv(dict(os.environ)), '-p', '--output-format', 'json', '--model', spec['model'],
                '--permission-mode', 'acceptEdits', '--allowedTools', TOOLS]
        return {'argv': argv, 'parse': parse_result, 'partial': partial_usage}


TABLE = {a.declaration.name: a for a in (ClaudeCodeSession(),)}
