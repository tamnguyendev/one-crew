"""Load the exact research instructions and source ranges which the owner reviewed."""
import hashlib
import json
import re
from collections import defaultdict
from pathlib import PurePosixPath

from ..ledger import LedgerError


def require(condition, message):
    if not condition:
        raise LedgerError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def member(root, name):
    require(isinstance(name, str) and name and not PurePosixPath(name).is_absolute()
            and all(part not in ('', '.', '..') for part in name.split('/')) and '\\' not in name,
            'Đường dẫn ngoài hồ sơ.')
    path = root
    for part in name.split('/'):
        path = path / part
        require(not path.is_symlink(), 'Hồ sơ chứa liên kết ngoài bản đã trình.')
    return path


def load(project, directory):
    root = member(project, str(directory))
    raw = (member(root, 'team-plan.json')).read_bytes()
    manifest = json.loads(raw)
    roles = manifest['roles']
    require(type(manifest['revision']) is int and manifest['revision'] > 0
            and isinstance(roles, list) and roles and len(set(roles)) == len(roles)
            and all(re.fullmatch(r'[a-z][a-z0-9-]{0,63}', role) for role in roles), 'Danh sách vai không hợp lệ.')
    names = {'CLAUDE.md', 'onecrew-context.md', 'sources.json', 'batches.json',
             *[f'.claude/agents/{role}.md' for role in roles]}
    require(set(manifest['files']) == names, 'Danh sách tệp khác cấu trúc hồ sơ nghiên cứu.')
    files = {}
    for name, sha in manifest['files'].items():
        data = member(project if name == 'sources.json' else root, name).read_bytes()
        require(digest(data) == sha, 'Tệp đã đổi sau khi trình: ' + name)
        files[name] = data.decode()
    sources = {}
    for source in json.loads(files['sources.json']):
        name = source['path']
        require(name.startswith('corpus/') and name not in sources, 'Trang nguồn trùng hoặc ngoài corpus.')
        data = member(project, name).read_bytes()
        require(len(data) == source['bytes'] and digest(data) == source['sha256'], 'Nguồn đã đổi: ' + name)
        sources[name] = data.decode().splitlines(keepends=True)
    batches = json.loads(files['batches.json'])
    ranges = defaultdict(list)
    ids = set()
    readers = set()
    for batch in batches:
        key, role = batch['id'], batch['role']
        require(re.fullmatch(r'[A-Za-z0-9_-]{1,64}', key) and key not in ids and role in roles and batch['parts'],
                'Lô không hợp lệ.')
        ids.add(key)
        readers.add(role)
        size = 0
        for name, start, end in batch['parts']:
            require(name in sources and type(start) is int and type(end) is int
                    and 1 <= start <= end <= len(sources[name]), 'Khoảng dòng không thuộc nguồn.')
            ranges[name].append((start, end))
            size += len(''.join(sources[name][start-1:end]).encode())
        require(size == batch['input_bytes'], 'Số byte của lô sai: ' + key)
    for name, lines in sources.items():
        next_line = 1
        for start, end in sorted(ranges[name]):
            require(start == next_line, 'Khoảng bị thiếu hoặc trùng: ' + name)
            next_line = end + 1
        require(next_line == len(lines)+1 and lines, 'Trang chưa được phân công: ' + name)
    reviewers = [role for role in roles if role not in readers]
    require(batches and len(reviewers) == 1, 'Cần các lô đọc và một vai soát kết quả cuối.')
    limits = manifest.get('preflight')
    if limits is None and digest(raw)=='e4249f8610018ee4d181c357f867d69fdf73988fbb465954df037480d95d2981':
        # Earlier Mac packets expressed these measured admission conditions only in CLAUDE.md §6.
        limits = dict(reserve_calls=19, reserve_seconds=2250)
    if limits is not None:
        require(isinstance(limits,dict) and all(type(limits.get(k)) is int and limits[k]>0
                for k in ('reserve_calls','reserve_seconds')), 'Thiếu điều kiện ngân sách của hồ sơ.')
    return dict(limits=limits, sha=digest(raw), revision=manifest['revision'], sources=sources, batches=batches,
                roles=roles, reviewer=reviewers[0], files=files)
