"""Subscription-only, ephemeral, tools-free Codex calls for the Mac research worker."""
import json
import os
import shutil
import signal
import subprocess
import tempfile
from pathlib import Path

from ..ledger import LedgerError
from ..subscription import CODEX_AUTH_ARGS, environment
from .providers import parse_codex
from .research_packet import require


def call(model, prompt, timeout):
    binary = shutil.which('codex')
    if not binary:
        bundled = Path('/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex')
        if bundled.is_file() and os.access(bundled, os.X_OK):
            binary = str(bundled)
    require(binary, 'Thiếu Codex CLI trên máy chạy.')
    argv = [binary, 'exec', '--ephemeral', '--ignore-user-config', '--ignore-rules', '--skip-git-repo-check',
            '-s', 'read-only', *CODEX_AUTH_ARGS, '-c', 'web_search="disabled"', '--json', '-m', model]
    for feature in ('shell_tool', 'unified_exec', 'apps', 'plugins', 'hooks', 'multi_agent', 'multi_agent_v2'):
        argv.extend(['--disable', feature])
    with tempfile.TemporaryDirectory(prefix='onecrew-team-') as temp:
        # A clean Codex home prevents inherited MCP servers, skills and project configuration.
        home = Path(temp)/'codex'
        home.mkdir(mode=0o700)
        env = environment()
        auth = Path(env.get('CODEX_HOME') or Path.home()/'.codex')/'auth.json'
        if auth.is_file():
            shutil.copyfile(auth, home/'auth.json')
            (home/'auth.json').chmod(0o600)
        env['CODEX_HOME'] = str(home)
        cwd = Path(temp)/'work'
        cwd.mkdir()
        proc = subprocess.Popen([*argv, '-'], cwd=cwd, env=env, stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        try:
            stdout, stderr = proc.communicate(prompt.encode(), timeout=timeout)
        except BaseException:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.communicate()
            raise
    stream = stdout.decode(errors='replace')
    answer, usage, error = parse_codex(stream)
    events = [json.loads(line) for line in stream.splitlines() if line.startswith('{')]
    turns = sum(e.get('type') == 'turn.completed' for e in events)
    tools = [e for e in events if (e.get('item') or {}).get('type') not in (None, 'reasoning', 'agent_message')]
    if proc.returncode or error or tools or turns != 1 or not answer:
        detail = error or stderr.decode(errors='replace')[-500:] or 'Lượt trả thiếu hoặc có gọi công cụ.'
        return dict(answer=answer or '', error=str(detail), turns=turns, usage=usage)
    return dict(answer=answer, usage=usage, turns=turns)
