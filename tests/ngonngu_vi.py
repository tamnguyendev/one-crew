"""NGONNGU: the tracking pages are English unless something says otherwise. A test that builds pages on a temporary ledger and compares
Vietnamese words keeps that ledger Vietnamese with keep_vietnamese(<temporary state root>)."""
import json
from pathlib import Path


def keep_vietnamese(state_root):
    """Merge "lang": "vi" into <state_root>/tracking.json; every other key stays."""
    path = Path(state_root) / 'tracking.json'
    value = json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else {}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(dict(value, lang='vi'), ensure_ascii=False), encoding='utf-8')
