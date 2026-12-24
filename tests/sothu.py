"""SOTHU (#67): a short temporary parent for a test that needs a short path, without leaving its ledgers in the process.

onecrew.v2.ownership remembers every state root a process opens and, in a process started by a OneCrew check, refuses owner verbs once one of them is
outside TEMP. A test that moved its ledgers to a short folder next to the drive root (`C:\\osk`) left them in that memory, so every later module of the
same process read false reds. The rule itself is not changed: this only forgets the roots of a folder that the test has removed."""
import os
import tempfile
from pathlib import Path
from unittest import mock

import tests
from onecrew.v2 import ownership

LONG_TEMP = 24


def forget_opened(folder):
    """Drop from the process memory of opened ledgers the state roots that lay in `folder` (already removed)."""
    real = ownership._real(folder)
    for root in [r for r in ownership._OPENED if r == real or r.startswith(real.rstrip(os.sep) + os.sep)]:
        ownership._OPENED.discard(root)


def short_parent(case, limit=LONG_TEMP):
    """When TEMP is longer than `limit`, the temporary folders of `case` go under a folder of its own beside the drive root (unique to this call, so two
    runs never share one), removed and forgotten after. Returns that folder, or None when TEMP is short."""
    current = tempfile.gettempdir()
    if os.name != 'nt' or len(current) <= limit: return None      # the short path is a Windows MAX_PATH measure: no folder at a POSIX root
    short = Path(tempfile.mkdtemp(prefix='osk', dir=os.path.splitdrive(current)[0] + os.sep))
    patch_dir = mock.patch.object(tempfile, 'tempdir', str(short))
    patch_dir.start()
    case.addCleanup(forget_opened, short)
    case.addCleanup(tests._remove, str(short))      # git object files are read-only: a plain rmtree would leave the folder beside the drive root
    case.addCleanup(patch_dir.stop)
    return short
