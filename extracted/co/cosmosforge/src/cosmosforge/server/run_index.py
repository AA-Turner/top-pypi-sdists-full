"""An incremental index of immutable run ownership and task membership."""

import json
import os
from collections import defaultdict
from functools import lru_cache
from threading import Lock


def directory_entries(root):
    try:
        with os.scandir(root) as entries:
            return {entry.name: entry.inode() for entry in entries if entry.is_dir()}
    except FileNotFoundError:
        return {}


class RunIndex:
    def __init__(self):
        self.lock = Lock()
        self.entries = {}
        self.records = {}
        self.owners = {}
        self.pending = set()

    def runs(self, root, owner):
        with self.lock:
            entries = directory_entries(root)
            changed = entries != self.entries
            if changed:
                for run_id in self.entries.keys() - entries.keys():
                    self.records.pop(run_id, None)
                    self.pending.discard(run_id)
                for run_id, inode in entries.items():
                    if self.entries.get(run_id) != inode:
                        self.records.pop(run_id, None)
                        self.pending.add(run_id)
                self.entries = entries
            for run_id in tuple(self.pending):
                try:
                    meta = json.loads((root / run_id / "meta.json").read_text())
                    user = meta.get("user")
                    kind = meta.get("kind", "eval")
                    members = meta.get("task_ids")
                    if members is None:
                        members = [meta.get("task_id")]
                    members = frozenset(members)
                except (OSError, ValueError, AttributeError, TypeError):
                    # A new run directory can appear before its metadata is published.
                    continue
                self.records[run_id] = user, kind, members
                self.pending.remove(run_id)
                changed = True
            if changed:
                owners = defaultdict(list)
                for run_id, (user, kind, members) in sorted(self.records.items()):
                    if isinstance(user, str):
                        owners[user].append((run_id, kind, members))
                self.owners = {user: tuple(rows) for user, rows in owners.items()}
            return self.owners.get(owner, ())


@lru_cache(maxsize=4)
def for_root(root):
    return RunIndex()
