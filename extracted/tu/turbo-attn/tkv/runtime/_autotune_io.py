# SPDX-License-Identifier: Apache-2.0
"Helpers for fingerprint hashing and atomic cache-file writes."

from __future__ import annotations

import contextlib
import hashlib
import os
import tempfile
from pathlib import Path


def _fingerprint_sha8(fp: tuple) -> str:
    """Return a short stable hex digest of the fingerprint tuple."""
    h = hashlib.sha256(repr(fp).encode()).hexdigest()
    return h[:16]


def _atomic_write_text(path: Path, payload: str) -> None:
    "Write text to a file atomically."
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=path.parent,
        prefix=path.name + ".",
        suffix=".tmp",
        delete=False,
    )
    tmp_path = Path(tmp.name)
    try:
        tmp.write(payload)
        tmp.flush()
        os.fsync(tmp.fileno())
        tmp.close()
        # NamedTemporaryFile creates 0600, and a table is read by users other
        # than its writer: a shared tune dir, and the image build that ships
        # tables a root container swept (docker/tune_engine.sh).
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, path)
    except Exception:
        tmp.close()
        with contextlib.suppress(FileNotFoundError):
            tmp_path.unlink()
        raise
