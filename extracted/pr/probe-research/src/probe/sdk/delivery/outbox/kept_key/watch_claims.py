"""WatchClaims: the runs whose process the box watcher still watches, each of which needs its queue's kept key after the
queue's last write went: the watcher reports a death with it (DESIGN.md, "While a run's process is watched")."""

from __future__ import annotations

import contextlib
import json
import os
import shutil
import time
from pathlib import Path

from probe.foundation.durable.durable import write_text_atomic

#: In the credential queue's folder: one file per watched run, holding the path of its watch entry.
CLAIMS_DIR = "watched"


class WatchClaims:
    """One credential queue's claims. A claim stands while its watch entry is there and names this queue."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.path = folder / CLAIMS_DIR

    def save(self, entry_path: Path) -> bool:
        try:
            self.path.mkdir(parents=True, exist_ok=True, mode=0o700)
            write_text_atomic(self.path / entry_path.stem, os.path.abspath(entry_path), mode=0o600)
        except OSError:
            return False
        return True

    def has_claim_of(self, entry_path: str) -> bool:
        """Whether the run of the watch entry at ``entry_path`` itself asked for this queue's key: an entry only naming
        the queue is somebody else's word."""
        try:
            return os.path.samefile((self.path / Path(entry_path).stem).read_text(), entry_path)
        except (OSError, ValueError):
            return False

    def has_any(self) -> bool:
        """Whether one stands. Those that ended are removed."""
        try:
            claims = [path for path in self.path.iterdir() if not path.name.startswith(".")]  # not one being written
        except OSError:
            return False
        is_claimed = False
        for claim in claims:
            if self._is_standing(claim):
                is_claimed = True
            else:
                with contextlib.suppress(OSError):
                    claim.unlink()
        return is_claimed

    def clear(self) -> None:
        shutil.rmtree(self.path, ignore_errors=True)

    def _is_standing(self, claim: Path) -> bool:
        """A claim whose process cannot be seen alive here (it is gone and no watcher runs, or it is another machine's on
        a shared home) ends `RETRY_LIFE_SECONDS` after the run registered: how long Probe sends a refused write again by
        itself, so as long as a queue nobody looks at uses its key anyway."""
        from probe.sdk.delivery.journal.failures.auto_retries import RETRY_LIFE_SECONDS
        from probe.sdk.run.watcher import registry

        try:
            entry = json.loads(Path(claim.read_text()).read_text())
        except FileNotFoundError:
            return False
        except ValueError:
            return False  # damaged: no watcher reads it either
        except OSError:
            return True  # a home that does not answer says nothing
        if not isinstance(entry, dict) or entry.get("queue_dir") != str(self.folder.absolute()):
            return False
        if registry.is_local(entry) and registry.process_is_alive(entry):
            return True
        registered_at = entry.get("registered_at")
        return isinstance(registered_at, (int, float)) and time.time() - registered_at < RETRY_LIFE_SECONDS
