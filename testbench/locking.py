# SPDX-License-Identifier: MIT
"""Advisory file locks that coordinate processes sharing one build directory."""

import contextlib
import sys

try:
    import fcntl
except ImportError:  # native Windows: unsupported platform, run uncoordinated
    fcntl = None


@contextlib.contextmanager
def file_lock(lock_path, what):
    """Hold an exclusive lock on ``lock_path`` for the duration of the block.

    Blocks until the lock is free, saying so once on stderr. The kernel drops
    the lock when the holder exits, so a killed process never leaves it stuck;
    the (empty) lock file itself is left in place and is safe to delete.
    """
    if fcntl is None:
        yield
        return
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with open(lock_path, "a", encoding="utf-8") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(f"waiting for another process using {what} ...", file=sys.stderr, flush=True)
            fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)
