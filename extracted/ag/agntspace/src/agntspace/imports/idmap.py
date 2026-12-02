"""Profile-scoped id-map — the idempotency anchor for re-syncable imports.

Maps a source row's stable id → the AgntSpace identifier it produced, per
substrate kind (``item`` → collection slug, ``transaction`` → txn_id,
``task`` → task path). Kinds are open (any string) since profiles decide what
they write. Persisted as an atomic JSON sidecar per profile at
``agntspace/system/imports/<profile>-idmap.json`` so re-runs update instead of
duplicating, and a crash mid-write can't corrupt it.
"""

from __future__ import annotations

import json
import logging
import os
from collections import defaultdict
from pathlib import Path

log = logging.getLogger(__name__)

__all__ = ["IdMap"]


class IdMap:
    def __init__(self, path: Path) -> None:
        self._path = Path(path)
        self._data: dict[str, dict[str, str]] = defaultdict(dict)

    def load(self) -> IdMap:
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return self
        except (json.JSONDecodeError, OSError) as exc:
            log.warning("import id-map unreadable (%s) — starting fresh", exc)
            return self
        if isinstance(raw, dict):
            for kind, bucket in raw.items():
                if isinstance(bucket, dict):
                    self._data[kind] = {str(k): str(v) for k, v in bucket.items()}
        return self

    def save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_suffix(self._path.suffix + ".tmp")
        tmp.write_text(json.dumps(self._data, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self._path)

    def get(self, kind: str, source_id: str) -> str | None:
        return self._data.get(kind, {}).get(str(source_id))

    def put(self, kind: str, source_id: str, target_id: str) -> None:
        self._data[kind][str(source_id)] = str(target_id)

    def has(self, kind: str, source_id: str) -> bool:
        return str(source_id) in self._data.get(kind, {})

    def count(self, kind: str) -> int:
        return len(self._data.get(kind, {}))
