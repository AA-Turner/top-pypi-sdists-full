from __future__ import annotations

from bisect import bisect_left
from collections.abc import Collection, Iterator, Mapping
from dataclasses import dataclass
from threading import Lock
from time import monotonic
from types import MappingProxyType
from uuid import UUID, uuid4

from asgi_webdav.constants import (
    DAVDepth,
    DAVLockObj,
    DAVLockScope,
    DAVLockTimeoutMaxValue,
    DAVPath,
    DAVPathImpl,
)

_EMPTY_LOCKS: tuple[DAVLockObj, ...] = ()


@dataclass(frozen=True, slots=True)
class DAVLockCreateResult:
    lock_obj: DAVLockObj | None
    path_had_locks: bool
    blocked_by: DAVPath | None = None


@dataclass(frozen=True, slots=True)
class DAVLockSnapshot:
    _by_token: Mapping[UUID, DAVLockObj]
    _by_path: Mapping[tuple[str, str], tuple[DAVLockObj, ...]]
    _paths_sorted: tuple[tuple[str, str], ...]
    _order: Mapping[UUID, int]

    @classmethod
    def empty(cls) -> DAVLockSnapshot:
        return cls(
            MappingProxyType({}),
            MappingProxyType({}),
            (),
            MappingProxyType({}),
        )

    @classmethod
    def _from_maps(
        cls,
        by_token: dict[UUID, DAVLockObj],
        by_path: dict[tuple[str, str], tuple[DAVLockObj, ...]],
        order: dict[UUID, int],
    ) -> DAVLockSnapshot:
        return cls(
            MappingProxyType(dict(by_token)),
            MappingProxyType(dict(by_path)),
            tuple(sorted(by_path)),
            MappingProxyType(dict(order)),
        )

    @property
    def is_empty(self) -> bool:
        return not self._by_token

    def _sorted_locks(self, locks: list[DAVLockObj]) -> tuple[DAVLockObj, ...]:
        if not locks:
            return _EMPTY_LOCKS
        if len(locks) == 1:
            return (locks[0],)
        locks.sort(key=lambda lock: self._order[lock.token])
        return tuple(locks)

    def _iter_descendant_raw_paths(
        self, path: DAVPath, namespace: str = ""
    ) -> Iterator[str]:
        if path.parts_count == 0:
            for lock_namespace, raw_path in self._paths_sorted:
                if lock_namespace == namespace and raw_path != "/":
                    yield raw_path
            return

        prefix = path.raw + "/"
        index = bisect_left(self._paths_sorted, (namespace, prefix))
        while index < len(self._paths_sorted):
            lock_namespace, raw_path = self._paths_sorted[index]
            if lock_namespace != namespace or not raw_path.startswith(prefix):
                break
            yield raw_path
            index += 1

    def _locks_at_raw_path(
        self, namespace: str, raw_path: str
    ) -> tuple[DAVLockObj, ...]:
        return self._by_path.get((namespace, raw_path), _EMPTY_LOCKS)

    def get(
        self,
        token: UUID,
        *,
        now: float | None = None,
        namespace: str = "",
    ) -> DAVLockObj | None:
        if now is None:
            now = monotonic()
        lock_obj = self._by_token.get(token)
        if lock_obj is None or lock_obj.is_expired(now=now):
            return None
        if lock_obj.namespace != namespace:
            return None
        return lock_obj

    def is_valid_lock_token(
        self,
        token: UUID,
        path: DAVPath,
        *,
        now: float | None = None,
        namespace: str = "",
    ) -> bool:
        lock_obj = self.get(token, now=now, namespace=namespace)
        if lock_obj is None:
            return False
        return lock_obj.is_locking_path(path)

    def locks_for_path(
        self,
        path: DAVPath,
        *,
        now: float | None = None,
        namespace: str = "",
    ) -> tuple[DAVLockObj, ...]:
        if not self._by_token:
            return _EMPTY_LOCKS
        if now is None:
            now = monotonic()

        result: list[DAVLockObj] = []
        current = path
        for lock_obj in self._locks_at_raw_path(namespace, current.raw):
            if not lock_obj.is_expired(now=now) and lock_obj.is_locking_path(path):
                result.append(lock_obj)

        while current.parts_count > 0:
            current = current.parent
            for lock_obj in self._locks_at_raw_path(namespace, current.raw):
                if (
                    lock_obj.depth == DAVDepth.INFINITY
                    and not lock_obj.is_expired(now=now)
                    and lock_obj.is_locking_path(path)
                ):
                    result.append(lock_obj)

        return self._sorted_locks(result)

    def locks_for_path_tree(
        self,
        path: DAVPath,
        *,
        now: float | None = None,
        namespace: str = "",
    ) -> tuple[DAVLockObj, ...]:
        if not self._by_token:
            return _EMPTY_LOCKS
        if now is None:
            now = monotonic()

        locks_by_token: dict[UUID, DAVLockObj] = {
            lock_obj.token: lock_obj
            for lock_obj in self.locks_for_path(path, now=now, namespace=namespace)
        }
        for lock_obj in self._locks_at_raw_path(namespace, path.raw):
            if not lock_obj.is_expired(now=now):
                locks_by_token[lock_obj.token] = lock_obj
        for raw_path in self._iter_descendant_raw_paths(path, namespace):
            for lock_obj in self._locks_at_raw_path(namespace, raw_path):
                if not lock_obj.is_expired(now=now):
                    locks_by_token[lock_obj.token] = lock_obj

        if not locks_by_token:
            return _EMPTY_LOCKS
        return self._sorted_locks(list(locks_by_token.values()))

    def blocking_descendant_locks(
        self,
        path: DAVPath,
        *,
        now: float | None = None,
        namespace: str = "",
    ) -> tuple[DAVLockObj, ...]:
        if not self._by_token:
            return _EMPTY_LOCKS
        if now is None:
            now = monotonic()

        result: list[DAVLockObj] = []
        for raw_path in self._iter_descendant_raw_paths(path, namespace):
            for lock_obj in self._locks_at_raw_path(namespace, raw_path):
                if not lock_obj.is_expired(now=now):
                    result.append(lock_obj)
        return self._sorted_locks(result)

    def locks_rooted_at_or_under(
        self, path: DAVPath, namespace: str = ""
    ) -> tuple[DAVLockObj, ...]:
        if not self._by_token:
            return _EMPTY_LOCKS
        result = list(self._locks_at_raw_path(namespace, path.raw))
        for raw_path in self._iter_descendant_raw_paths(path, namespace):
            result.extend(self._locks_at_raw_path(namespace, raw_path))
        return self._sorted_locks(result)

    def has_lock(
        self,
        path: DAVPath,
        *,
        now: float | None = None,
        namespace: str = "",
    ) -> bool:
        return bool(self.locks_for_path(path, now=now, namespace=namespace))

    def contains_token(self, token: UUID, namespace: str = "") -> bool:
        lock_obj = self._by_token.get(token)
        if lock_obj is None:
            return False
        return lock_obj.namespace == namespace

    def without_expired(self, now: float) -> DAVLockSnapshot:
        expired_tokens = {
            token
            for token, lock_obj in self._by_token.items()
            if lock_obj.is_expired(now=now)
        }
        if not expired_tokens:
            return self

        new_by_token = {
            token: lock_obj
            for token, lock_obj in self._by_token.items()
            if token not in expired_tokens
        }
        new_by_path: dict[tuple[str, str], tuple[DAVLockObj, ...]] = {}
        for path_key, locks in self._by_path.items():
            remaining = tuple(
                lock_obj for lock_obj in locks if lock_obj.token not in expired_tokens
            )
            if remaining:
                new_by_path[path_key] = remaining
        new_order = {
            token: value
            for token, value in self._order.items()
            if token not in expired_tokens
        }
        return DAVLockSnapshot._from_maps(new_by_token, new_by_path, new_order)

    def with_lock(self, lock_obj: DAVLockObj, order: int) -> DAVLockSnapshot:
        new_by_token = dict(self._by_token)
        new_by_path = dict(self._by_path)
        new_order = dict(self._order)
        new_by_token[lock_obj.token] = lock_obj
        path_key = (lock_obj.namespace, lock_obj.path.raw)
        new_by_path[path_key] = self._locks_at_raw_path(
            lock_obj.namespace, lock_obj.path.raw
        ) + (lock_obj,)
        new_order[lock_obj.token] = order
        return DAVLockSnapshot._from_maps(new_by_token, new_by_path, new_order)

    def with_replaced(self, lock_obj: DAVLockObj) -> DAVLockSnapshot:
        old_lock_obj = self._by_token.get(lock_obj.token)
        if old_lock_obj is None:  # pragma: no cover - callers guarantee presence
            return self
        new_by_token = dict(self._by_token)
        new_by_path = dict(self._by_path)
        new_by_token[lock_obj.token] = lock_obj
        path_key = (old_lock_obj.namespace, old_lock_obj.path.raw)
        new_by_path[path_key] = tuple(
            lock_obj if item.token == lock_obj.token else item
            for item in new_by_path[path_key]
        )
        return DAVLockSnapshot._from_maps(new_by_token, new_by_path, dict(self._order))

    def without_tokens(self, tokens: Collection[UUID]) -> DAVLockSnapshot:
        tokens_to_remove = {token for token in tokens if token in self._by_token}
        if not tokens_to_remove:
            return self
        new_by_token = {
            token: lock_obj
            for token, lock_obj in self._by_token.items()
            if token not in tokens_to_remove
        }
        new_by_path: dict[tuple[str, str], tuple[DAVLockObj, ...]] = {}
        for path_key, locks in self._by_path.items():
            remaining = tuple(
                lock_obj for lock_obj in locks if lock_obj.token not in tokens_to_remove
            )
            if remaining:
                new_by_path[path_key] = remaining
        new_order = {
            token: value
            for token, value in self._order.items()
            if token not in tokens_to_remove
        }
        return DAVLockSnapshot._from_maps(new_by_token, new_by_path, new_order)


class DAVLockKeeper:
    _write_lock: Lock
    _snapshot: DAVLockSnapshot
    _next_order: int

    def __init__(self) -> None:
        self._write_lock = Lock()
        self._snapshot = DAVLockSnapshot.empty()
        self._next_order = 0

    def snapshot(self) -> DAVLockSnapshot:
        return self._snapshot

    def create(
        self,
        owner: str,
        path: DAVPath,
        depth: DAVDepth = DAVDepth.INFINITY,
        scope: DAVLockScope = DAVLockScope.EXCLUSIVE,
        timeout: int = DAVLockTimeoutMaxValue,
        namespace: str = "",
    ) -> DAVLockCreateResult:
        canonical_path = DAVPathImpl(path.raw)
        with self._write_lock:
            now = monotonic()
            snapshot = self._snapshot.without_expired(now)

            target_locks = snapshot.locks_for_path(
                canonical_path, now=now, namespace=namespace
            )
            path_had_locks = bool(target_locks)
            conflict = bool(target_locks) and (
                scope == DAVLockScope.EXCLUSIVE
                or any(
                    lock_obj.scope == DAVLockScope.EXCLUSIVE
                    for lock_obj in target_locks
                )
            )
            blocked_by: DAVPath | None = None
            if not conflict and depth == DAVDepth.INFINITY:
                descendant_locks = snapshot.blocking_descendant_locks(
                    canonical_path, now=now, namespace=namespace
                )
                blocking_descendants = [
                    lock_obj
                    for lock_obj in descendant_locks
                    if scope == DAVLockScope.EXCLUSIVE
                    or lock_obj.scope == DAVLockScope.EXCLUSIVE
                ]
                if blocking_descendants:
                    conflict = True
                    blocked_by = blocking_descendants[0].path

            if conflict:
                self._snapshot = snapshot
                return DAVLockCreateResult(None, path_had_locks, blocked_by)

            new_lock_obj = DAVLockObj(
                owner=owner,
                path=canonical_path,
                depth=depth,
                token=uuid4(),
                scope=scope,
                timeout=timeout,
                namespace=namespace,
            )
            self._snapshot = snapshot.with_lock(new_lock_obj, self._next_order)
            self._next_order += 1
            return DAVLockCreateResult(new_lock_obj, path_had_locks)

    def new(
        self,
        owner: str,
        path: DAVPath,
        depth: DAVDepth = DAVDepth.INFINITY,
        scope: DAVLockScope = DAVLockScope.EXCLUSIVE,
        timeout: int = DAVLockTimeoutMaxValue,
        lock_objs_of_path: list[DAVLockObj] | None = None,
        namespace: str = "",
    ) -> DAVLockObj | None:
        del lock_objs_of_path
        return self.create(
            owner=owner,
            path=path,
            depth=depth,
            scope=scope,
            timeout=timeout,
            namespace=namespace,
        ).lock_obj

    def get(self, token: UUID, namespace: str = "") -> DAVLockObj | None:
        return self._snapshot.get(token, namespace=namespace)

    def refresh(
        self,
        token: UUID,
        timeout: int | None = None,
        namespace: str = "",
    ) -> DAVLockObj | None:
        with self._write_lock:
            now = monotonic()
            snapshot = self._snapshot.without_expired(now)
            old_lock_obj = snapshot.get(token, now=now, namespace=namespace)
            if old_lock_obj is None:
                self._snapshot = snapshot
                return None

            new_timeout = old_lock_obj.timeout
            if timeout is not None and timeout > 0:
                new_timeout = timeout
            new_lock_obj = old_lock_obj.with_timeout(new_timeout)
            self._snapshot = snapshot.with_replaced(new_lock_obj)
            return new_lock_obj

    def release(self, token: UUID, namespace: str = "") -> bool:
        with self._write_lock:
            now = monotonic()
            snapshot = self._snapshot
            existed = snapshot.contains_token(token, namespace=namespace)
            snapshot = snapshot.without_expired(now)
            if existed and snapshot.contains_token(token, namespace=namespace):
                snapshot = snapshot.without_tokens({token})
            self._snapshot = snapshot
            return existed

    def release_locks_rooted_under(self, path: DAVPath, namespace: str = "") -> int:
        with self._write_lock:
            now = monotonic()
            snapshot = self._snapshot
            matched = snapshot.locks_rooted_at_or_under(path, namespace=namespace)
            snapshot = snapshot.without_expired(now)
            snapshot = snapshot.without_tokens([lock_obj.token for lock_obj in matched])
            self._snapshot = snapshot
            return len(matched)
