"""MOHINH45A: force the roles of Claude Code by files (pure: text in, text out, no I/O).

What it builds: the file of the lead (`onecrew-lead.md`, which loses the four tools that edit a file), the two override files of the built-in roles
`general-purpose` and `Explore` (read only, the cheap helper model), the marker line that tells a file OneCrew wrote from the owner's own file, and
the rule of the SubagentStop hook (a role must open its answer with one line `Kết quả: ...`; at most two blocks per role call).
The block of the contract (`assignment`, with its `lead` key) is read by engine_role.apply; the hook reads it through engine_role.plan_block.
"""
import re
import unicodedata

LEAD_NAME = 'onecrew-lead'
OVERRIDES = ('general-purpose', 'Explore')
LEAD_DENIED = ('Edit', 'Write', 'MultiEdit', 'NotebookEdit')
OVERRIDE_TOOLS = ('Read', 'Glob', 'Grep')
DEFAULT_HELPER = 'claude-sonnet-5-5'
MARK = '<!-- onecrew:generated'
RESULT_WORD = 'Kết quả:'
RESULT = re.compile(r'Kết quả:[ \t]*(\S[^\r\n]{0,299})')
MAX_BLOCKS = 2                    # a role call is stopped at most this many times, then let go
AGENTS_DIR = '.claude/agents'
EXCLUDE_LINE = '/.claude/agents/'


def has_result_line(text):
    """True when the first non-empty line of `text` (NFC, trimmed) is `Kết quả:` and 1 to 300 characters, one line, case as written."""
    if not isinstance(text, str): return False
    lines = [line for line in unicodedata.normalize('NFC', text).splitlines() if line.strip()]
    return bool(lines) and RESULT.fullmatch(lines[0].strip()) is not None


def stop_decision(text, blocked):
    """'block' or 'pass' for a role that stops: pass when the answer cannot be judged (not a string), when it opens with the result line, or
    when it was blocked MAX_BLOCKS times already."""
    if not isinstance(text, str) or has_result_line(text): return 'pass'
    return 'pass' if isinstance(blocked, int) and blocked >= MAX_BLOCKS else 'block'


def mark_line(plan):
    return f'{MARK} {plan} -->'


def is_generated(text):
    """True when a file carries the marker of OneCrew (anywhere): OneCrew may write it again."""
    return isinstance(text, str) and MARK in text


def helper_model(lead):
    return (lead or {}).get('helper_model') or DEFAULT_HELPER


def _yaml(text):
    from .assignment import _yaml as quote
    return quote(text)


def _file(head, body, plan):
    return '\n'.join(['---', *head, '---', '', body.rstrip('\n'), '', mark_line(plan), ''])


def lead_file(plan, lead):
    """The text of .claude/agents/onecrew-lead.md: no `tools` line (every tool, the MCP ones too, stays) and `disallowedTools` the four editing tools."""
    head = [f'name: {LEAD_NAME}', 'description: ' + _yaml('Lead của hợp đồng OneCrew: chỉ điều phối, giao việc cho vai phụ, không tự sửa tệp.'),
            f'model: {_yaml(lead["model"])}', 'disallowedTools: ' + ', '.join(LEAD_DENIED)]
    body = ('Bạn là lead của hợp đồng OneCrew. Bạn chỉ điều phối: giao từng việc cho một vai phụ trong assignment.roles bằng công cụ Agent, '
            'đọc dòng `Kết quả:` đầu lời trả của họ, giao vai phụ chạy test và lệnh kiểm (bạn chỉ chạy lệnh `onecrew`), rồi báo chủ. Bạn không có công cụ sửa tệp (Edit, Write, MultiEdit, NotebookEdit); '
            'muốn sửa tệp thì giao vai phụ, không viết thay họ.')
    return _file(head, body, plan)


def override_file(plan, name, lead):
    """The text of .claude/agents/<general-purpose|Explore>.md: it replaces the built-in role by the same name: read only, the helper model."""
    head = [f'name: {name}', 'description: ' + _yaml(f'Vai {name} chỉ đọc, chạy mô hình rẻ cho việc tìm và đọc.'),
            'tools: ' + ', '.join(OVERRIDE_TOOLS), f'model: {_yaml(helper_model(lead))}']
    body = ('Bạn chỉ đọc và tìm: Read, Glob, Grep; không sửa tệp, không chạy lệnh. Mở lời trả bằng đúng một dòng '
            '`Kết quả: <một câu tiếng Việt ngắn>`, rồi mới đến chi tiết kèm đường dẫn và số dòng.')
    return _file(head, body, plan)


def role_text(plan, role_file_text):
    """A role file of the contract (assignment.role_file) with the marker line after its body."""
    return '\n'.join([role_file_text.rstrip('\n'), '', mark_line(plan), ''])


def clash(names):
    """The role names that collide with a file this module writes (compared without case: Windows files are)."""
    taken = {LEAD_NAME.casefold(), *(n.casefold() for n in OVERRIDES)}
    return sorted(n for n in names if n.casefold() in taken)


def covered(block):
    """The agent_type values of the SubagentStop hook that must answer with a result line: the Claude roles of the block and the two built-in ones."""
    roles = {r['name'] for r in (block or {}).get('roles') or [] if isinstance(r, dict) and r.get('engine') in (None, 'claude') and isinstance(r.get('name'), str)}
    return roles | set(OVERRIDES)
