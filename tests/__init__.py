"""SOTHU (#67): every process that imports a test module gets its own temporary folder under TEMP, removed when it ends.

Several test modules write a fixed-name folder under tempfile.gettempdir() (tests/test_trange3.py: `onecrew-trange3-c01`, emptied first); two runs at the same
time (two worktrees, a check next to a manual run) emptied each other's folder and read a false red. The folder stays inside TEMP, so the ledgers
opened in it are still temporary ones for onecrew.v2.ownership. Set ONECREW_TEST_SHARED_TEMP to keep TEMP itself."""
import atexit
import os
import random
import shutil
import stat
import string
import tempfile

def _remove(path):
    def writable(function, target, _):          # a git object file is read-only
        try:
            os.chmod(target, stat.S_IWRITE)
            function(target)
        except OSError:
            pass
    shutil.rmtree(path, onerror=writable)


def _own_folder(parent):
    """A new folder 'o' + 3 characters: every character here counts against Windows' 260-character path limit."""
    for _ in range(1000):
        path = os.path.join(parent, 'o' + ''.join(random.SystemRandom().choices(string.ascii_lowercase + string.digits, k=3)))
        try:
            os.mkdir(path, 0o700)       # atomic: two runs never get the same folder
            return path
        except FileExistsError:
            pass
    raise FileExistsError('no free per-process folder under ' + parent)


if 'ONECREW_TEST_SHARED_TEMP' not in os.environ:
    _own = _own_folder(tempfile.gettempdir())
    tempfile.tempdir = _own
    atexit.register(_remove, _own)
