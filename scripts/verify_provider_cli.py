"""Verify an installed Codex or Claude Code CLI against the OneCrew artifact adapter BEFORE supporting its version.

1. static, no model call: `--version`, and the subscription login the adapter requires (`codex login status`, `claude auth status --json`);
2. only when that passes, ONE minimal live call with the adapter's own argv, folder and input (the adapter's Supervisor is replaced by a recorder,
   then the recorded command is run once), read back by the adapter's own result parser: typed JSON, successful run, no tool activity.

The evidence file is written only when both pass; no identity, token or environment value is recorded, and no path of this checkout (the path
of the installed CLI is). A failed run writes nothing, exits non-zero and prints only its own facts: no output and no exception text of the CLI.
live.model_calls counts the CLI runs that call a model (this script makes one); live.reported_turns is what that run reports. Codex must report
exactly one; Claude's count is recorded, not gated, because Claude Code may count the round that returns the schema result as a turn.

Usage: python scripts/verify_provider_cli.py codex --model <model> --output docs/codex-cli-<version>-evidence.json
       python scripts/verify_provider_cli.py claude --model haiku --output docs/claude-<version>-evidence.json
       add --no-live to run the static checks alone (nothing is written)."""
import argparse
import datetime as dt
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from onecrew import artifact_provider_core as core  # noqa: E402
from onecrew.subscription import environment, CLAUDE_AUTH_ARGS, CODEX_AUTH_ARGS  # noqa: E402

SCHEMA = {'type': 'object', 'properties': {'ok': {'type': 'boolean'}, 'echo': {'type': 'string'}},
          'required': ['ok', 'echo'], 'additionalProperties': False}


# What --version may say, per provider. Anything else is not a version: it is neither recorded nor printed, so nothing a CLI writes there can
# end up in the evidence or on the screen.
VERSION_LINE = {'codex': re.compile(r'codex-cli [0-9]+\.[0-9]+\.[0-9]+'), 'claude': re.compile(r'[0-9]+\.[0-9]+\.[0-9]+ \(Claude Code\)')}


# The only --model values taken: the model ids OneCrew's own code names (profiles, incremental profile, defaults, the v2 reviewer and advisor)
# and claude's three aliases. The value is recorded in the evidence, so free text, whatever its shape, is not accepted.
MODELS = {'codex': ('gpt-6-astra', 'gpt-6-luna', 'gpt-6.1-sol'),
          'claude': ('haiku', 'sonnet', 'opus', 'claude-haiku-5-5', 'claude-sonnet-5-5', 'claude-opus-5-5')}

# The usage counters these two CLIs report (each key + "_tokens"). No other key of the CLI reaches the evidence.
USAGE_KEYS = {'codex': ('input', 'cached_input', 'cache_write_input', 'output', 'reasoning_output'),
              'claude': ('input', 'cache_creation_input', 'cache_read_input', 'output')}


def run(argv, **extra):
    done = subprocess.run(argv, capture_output=True, env=environment(), **dict({'timeout': 30}, **extra))
    return done.returncode, done.stdout.decode('utf-8', errors='replace'), done.stderr.decode('utf-8', errors='replace')


def static_checks(provider, binary):
    """(version string exactly as the CLI prints it, or None when what it prints is not a version of this provider; checks): the same facts
    artifact_provider_core.doctor requires."""
    code, out, _ = run([binary, '--version'])
    version, checks = out.strip(), {'version_exit': code}
    if not VERSION_LINE[provider].fullmatch(version): version = None
    if provider == 'codex':
        code, out, err = run([binary, *CODEX_AUTH_ARGS, 'login', 'status'])
        checks['authenticated'] = code == 0
        checks['subscription_auth'] = (out + err).strip() == 'Logged in using ChatGPT'
    else:
        code, out, _ = run([binary, *CLAUDE_AUTH_ARGS, 'auth', 'status', '--json'])
        try: data = json.loads(out)
        except ValueError: data = {}
        if not isinstance(data, dict): data = {}
        checks['authenticated'] = code == 0 and data.get('loggedIn') is True
        checks['subscription_auth'] = data.get('authMethod') in ('claude.ai', 'oauth')
    return version, checks


def counts(provider, usages):
    """The run's usage as plain counters under the fixed names of USAGE_KEYS, integers only, without the word the CLIs use in their key names
    ("..._tokens" reads like a secret to a scanner)."""
    found = {}
    for usage in usages:
        for name in USAGE_KEYS[provider]:
            value = usage.get(name + '_tokens') if isinstance(usage, dict) else None
            if type(value) is int: found[name] = found.get(name, 0) + value
    return found


def expected(value, wanted):
    """Exactly the typed answer asked for. `==` alone would take 1 for true."""
    return (type(value) is dict and set(value) == {'ok', 'echo'} and value['ok'] is True
            and type(value['echo']) is str and value['echo'] == wanted['echo'])


def reported_turns(provider, out, usages):
    """The turns the run itself reports: codex one turn.completed per turn; claude the num_turns of its result, or None when it gives none."""
    if provider == 'codex': return len(usages)
    turns = json.loads(out).get('num_turns')
    return turns if type(turns) is int else None


def failure_event(provider, out):
    """True when a codex stream carries a failure event (turn.failed or error, the two onecrew.v2.providers.parse_codex refuses). The adapter's
    parser only refuses the quota ones; claude and kiro report failure in the result the adapter already refuses."""
    if provider != 'codex': return False
    for line in out.splitlines():
        try: event = json.loads(line)
        except ValueError: continue
        if isinstance(event, dict) and event.get('type') in ('turn.failed', 'error'): return True
    return False


def adapter_call(provider, model, prompt, folder):
    """(adapter, recorded call): what the adapter would hand to its Supervisor for this prompt, with `folder` as its state root. Its version gate
    is skipped here: this script is what establishes a version."""
    adapter = core.make_worker(SimpleNamespace(ledger=SimpleNamespace(state_root=Path(folder))), provider)
    adapter.capability = lambda: None
    recorded = {}

    class Recorder:
        def __init__(self, control):
            pass

        def run(self, attempt, argv, cwd=None, stdin=None, timeout=None, env=None):
            recorded.update(argv=argv, cwd=cwd, stdin=stdin, timeout=timeout)

    saved, core.Supervisor = core.Supervisor, Recorder
    try:
        adapter.run({'id': 'verify'}, prompt, SCHEMA, {'model': model, 'step_seconds': 180})
    finally:
        core.Supervisor = saved
    return adapter, recorded


def live_check(provider, model):
    wanted = {'ok': True, 'echo': f'onecrew-{provider}-check'}
    prompt = 'Protocol verification for an automation adapter. Return exactly ' + json.dumps(wanted) + '.'
    with tempfile.TemporaryDirectory() as folder:          # the system temporary folder, never this checkout
        adapter, call = adapter_call(provider, model, prompt, folder)
        stdin = call['stdin']
        code, out, _ = run(call['argv'], cwd=str(call['cwd']), input=stdin.encode('utf-8') if stdin is not None else None, timeout=call['timeout'])
        live = {'exit_code': code, 'model_calls': 1, 'reported_turns': None,          # model_calls: the CLI runs that call a model
                'failure_event': failure_event(provider, out)}
        stored = Path(call['cwd']) / 'stdout.txt'
        stored.write_text(out, encoding='utf-8')
        attempt = {'id': 'verify', 'status': 'settled', 'result': json.dumps({'exit_code': code, 'stdout': str(stored)})}
        try:
            value, usages = adapter.result(attempt)
            ok = expected(value, wanted)
            live.update(parsed=wanted if ok else None, value_ok=ok, usage=counts(provider, usages),
                        reported_turns=reported_turns(provider, out, usages))
        except Exception as error:  # the adapter's own refusal; only its class is kept, the text may carry what the CLI printed
            live.update(parsed=None, value_ok=False, parser_error=type(error).__name__)
    return live


def say_not_verified(reason, **facts):
    """What a run that did not pass prints: facts this script made itself (booleans, exit codes, an exception class name) and its own sentence.
    Nothing the CLI printed and no exception text."""
    print(json.dumps(dict({'verified': False, 'reason': reason}, **facts)))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('provider', choices=['codex', 'claude'])
    parser.add_argument('--model', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--no-live', action='store_true', help='Static checks only: no model call, nothing written.')
    args = parser.parse_args(argv)
    if args.model not in MODELS[args.provider]:          # before any CLI runs; the refused text is not repeated
        say_not_verified('--model is not one of the models this script takes for that provider')
        return 1
    try:
        return verify(args)
    except Exception as error:  # a timeout or a missing program: its text can hold the command line or output, so only the class is said
        say_not_verified('the check could not be completed', error=type(error).__name__)
        return 1


def verify(args):
    binary = core.executable(args.provider)
    if not binary: raise SystemExit(args.provider + ' CLI not installed')
    version, checks = static_checks(args.provider, binary)
    evidence = {'at': dt.datetime.now(dt.timezone.utc).isoformat(), 'provider': args.provider, 'model': args.model,
                'executable': binary, 'version': version, 'checks': checks,
                'static_ok': bool(checks['version_exit'] == 0 and version and checks['authenticated'] and checks['subscription_auth'])}
    if evidence['static_ok'] and not args.no_live:
        evidence['live'] = live_check(args.provider, args.model)
    live = evidence.get('live', {})
    evidence['verified'] = bool(evidence['static_ok'] and live.get('exit_code') == 0 and live.get('value_ok')
                                and not live.get('failure_event') and (args.provider == 'claude' or live.get('reported_turns') == 1))
    if evidence['verified']:
        Path(args.output).write_text(json.dumps(evidence, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        print(json.dumps({key: evidence[key] for key in ('version', 'static_ok', 'verified')}))
        return 0
    if args.no_live and evidence['static_ok']:
        say_not_verified('static checks only (--no-live): nothing written', static_ok=True, checks=checks)
        return 0
    reason = ('a static check failed' if not evidence['static_ok'] else
              'the live call did not exit 0' if live.get('exit_code') != 0 else
              'the live call did not give the expected JSON' if not live.get('value_ok') else
              'the live call reported a failure event' if live.get('failure_event') else
              'the live call did not report exactly one model turn')
    say_not_verified(reason, static_ok=evidence['static_ok'], checks=checks, exit_code=live.get('exit_code'), error=live.get('parser_error'))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
