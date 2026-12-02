"""BONOI: the adapter table, the ONE place under onecrew/ that names a vendor or a vendor's CLI.

`TABLE = {name: Executor}`. The core asks an adapter's declaration (features, capabilities, token_unit, provider) through
`executors.declaration_of`, and sends it commands only through `Dispatcher.send`. The only command is `open_unattended`: the adapter RETURNS how to
open a session (the argv, and a function that reads the result); it opens nothing. Running, stopping the whole tree and recovering a session is the
old run machine's (process_core.Supervisor), the same for every vendor. Attaching another vendor later is one more row here.
"""
import json
import os

from ..ledger import LedgerError
from . import claude_cli, executors

TOOLS = 'Read,Glob,Grep,Edit,Write,Bash'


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
        return {'argv': argv, 'parse': parse_result}


TABLE = {a.declaration.name: a for a in (ClaudeCodeSession(),)}
