"""Delta-chained Badger indexes.

A full Badger checkpoint copies the whole metadata store, so its cost grows
with the volume, not with what a commit changed. With delta commits (the
default; ``UNION_VOLUME_DELTA_COMMITS=0`` turns them off) a commit may instead
publish only what
changed since the version it was mounted from: the version's index is then a
small JSON *manifest* naming a full checkpoint (the chain's base) and the
deltas to apply on top of it, in order. Mounting downloads the parts and
restores ``base + deltas``; every part is an ordinary immutable object, shared
by every version whose chain includes it.

A chain is only ever extended from a base this plugin wrote (so its creation
time is known) and is rebased -- the next commit writes a full checkpoint --
when it gets long, when its deltas add up to a large share of the base, or
when its base gets old: every descendant depends on the base object still
existing, so an old base is a retention risk, not just a performance one.
"""

from __future__ import annotations

import dataclasses
import datetime as _dt
import json
import os
from typing import List, Optional, Tuple

CHAIN_FORMAT = "juicefs-badger-chain/1"
DELTA_COMMITS_ENV = "UNION_VOLUME_DELTA_COMMITS"

# Rebase thresholds (see should_delta).
MAX_DELTAS = 8
MAX_DELTA_RATIO = 0.5
MAX_BASE_AGE = _dt.timedelta(days=7)


def delta_commits_enabled() -> bool:
    """On unless ``UNION_VOLUME_DELTA_COMMITS`` is set to 0/false/no/off.

    A commit only chains when the bundled JuiceFS client supports delta
    checkpoints too, and a chain is only extended from a base this plugin
    wrote, so turning this on never changes how an existing version mounts.
    """
    return (os.environ.get(DELTA_COMMITS_ENV) or "").strip().lower() not in ("0", "false", "no", "off")


def _now() -> _dt.datetime:
    return _dt.datetime.now(_dt.timezone.utc)


def now_iso() -> str:
    return _now().isoformat(timespec="seconds")


@dataclasses.dataclass(frozen=True)
class ChainPart:
    path: str
    bytes: int
    # ISO-8601 UTC; None when unknown (an index published before chains).
    created: Optional[str] = None

    def to_json(self) -> dict:
        return {"path": self.path, "bytes": self.bytes, "created": self.created}

    @staticmethod
    def from_json(d: dict) -> "ChainPart":
        path, size = d.get("path"), d.get("bytes")
        if not isinstance(path, str) or not path or not isinstance(size, int) or size < 0:
            raise ValueError(f"bad chain part {d!r}")
        created = d.get("created")
        if created is not None and not isinstance(created, str):
            raise ValueError(f"bad chain part creation time {created!r}")
        return ChainPart(path, size, created)


@dataclasses.dataclass(frozen=True)
class Chain:
    """``base`` then ``deltas`` in apply order."""

    base: ChainPart
    deltas: Tuple[ChainPart, ...] = ()

    @property
    def delta_bytes(self) -> int:
        return sum(d.bytes for d in self.deltas)

    def extended(self, delta: ChainPart) -> "Chain":
        return Chain(self.base, (*self.deltas, delta))

    def to_bytes(self) -> bytes:
        doc = {"format": CHAIN_FORMAT, "base": self.base.to_json(), "deltas": [d.to_json() for d in self.deltas]}
        return (json.dumps(doc, sort_keys=True) + "\n").encode()

    @staticmethod
    def from_bytes(raw: bytes) -> "Chain":
        doc = json.loads(raw)
        if not isinstance(doc, dict) or doc.get("format") != CHAIN_FORMAT:
            raise ValueError(f"not a {CHAIN_FORMAT} manifest")
        deltas = doc.get("deltas")
        if not isinstance(deltas, list):
            raise ValueError("chain manifest without a deltas list")
        return Chain(ChainPart.from_json(doc["base"]), tuple(ChainPart.from_json(d) for d in deltas))


def is_chain_manifest(path: str) -> bool:
    """Whether the local file at ``path`` is a chain manifest (not a store
    archive or a legacy backup stream)."""
    try:
        with open(path, "rb") as f:
            head = f.read(4096)
    except OSError:
        return False
    if not head.lstrip().startswith(b"{"):
        return False
    try:
        with open(path, "rb") as f:
            Chain.from_bytes(f.read())
        return True
    except (ValueError, KeyError, TypeError, UnicodeDecodeError):
        return False


def read_chain(path: str) -> Chain:
    with open(path, "rb") as f:
        return Chain.from_bytes(f.read())


def should_delta(
    chain: Optional[Chain],
    *,
    max_deltas: int = MAX_DELTAS,
    max_delta_ratio: float = MAX_DELTA_RATIO,
    max_base_age: _dt.timedelta = MAX_BASE_AGE,
    now: Optional[_dt.datetime] = None,
) -> Tuple[bool, str]:
    """Whether the next commit on top of ``chain`` may be a delta, and why not."""
    if chain is None:
        return False, "no chain to extend (fresh volume, or its index was not recorded at mount)"
    if chain.base.created is None:
        return False, "the base predates delta commits (its age is unknown)"
    try:
        created = _dt.datetime.fromisoformat(chain.base.created)
    except ValueError:
        return False, f"unparseable base creation time {chain.base.created!r}"
    if created.tzinfo is None:
        created = created.replace(tzinfo=_dt.timezone.utc)
    age = (now or _now()) - created
    if age > max_base_age:
        return False, f"the base is {age} old (limit {max_base_age}); a lost base breaks every descendant"
    if len(chain.deltas) >= max_deltas:
        return False, f"the chain already has {len(chain.deltas)} deltas (limit {max_deltas})"
    if chain.base.bytes > 0 and chain.delta_bytes > max_delta_ratio * chain.base.bytes:
        return False, (
            f"the deltas add up to {chain.delta_bytes} bytes, over {max_delta_ratio:.0%} of the "
            f"{chain.base.bytes}-byte base"
        )
    return True, "ok"


def parts_in_order(chain: Chain) -> List[ChainPart]:
    return [chain.base, *chain.deltas]
