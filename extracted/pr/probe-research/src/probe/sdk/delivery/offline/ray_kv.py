"""Ray's cluster key-value store (GCS) as a deferred launch's driver and workers share it (outbox T9.9, E9): the run
token under the launch id, and each tokenless worker's note beside it. Read `STORE` at call time: tests replace it."""

from __future__ import annotations

import threading
from typing import Any, Callable, TypeVar

_T = TypeVar("_T")

#: Ray's KV namespace for Probe's entries.
KV_NAMESPACE = "probe"
#: The KV answer's and notes' shape. A worker takes only this version: a newer driver's answer is skipped, warned once.
ANSWER_VERSION = 1


def get_token_key(launch_id: str) -> str:
    return f"run-token:{launch_id}"


def get_left_prefix(launch_id: str) -> str:
    """Where workers of ``launch_id`` that have no token yet keep a note for the driver."""
    return f"run-token-left:{launch_id}:"


class RayTokenStore:
    """Ray's cluster key-value store (GCS). It has no expiry, so the driver deletes its entries when the launch ends
    (`end_token_publish`, and at exit). Does nothing in a process not connected to Ray."""

    def is_ready(self) -> bool:
        return _connect() is not None

    def put(self, key: str, value: bytes) -> bool:
        kv = _connect()
        if kv is None:
            return False
        kv._internal_kv_put(key, value, overwrite=True, namespace=KV_NAMESPACE)
        return True

    def get(self, key: str) -> bytes | None:
        kv = _connect()
        return kv._internal_kv_get(key, namespace=KV_NAMESPACE) if kv is not None else None

    def delete(self, key: str) -> None:
        kv = _connect()
        if kv is not None:
            kv._internal_kv_del(key, namespace=KV_NAMESPACE)

    def list_keys(self, prefix: str) -> list[str]:
        kv = _connect()
        found = kv._internal_kv_list(prefix, namespace=KV_NAMESPACE) if kv is not None else []
        return [key.decode() if isinstance(key, bytes) else str(key) for key in found or []]


class KVTimeout(TimeoutError):
    """Ray's KV did not answer within the caller's bound (`call_within`)."""


def call_within(seconds: float, call: Callable[[], _T]) -> _T:
    """``call()``'s result, or what it raised, if it ends within ``seconds``; else `KVTimeout`, the call left running
    on its daemon thread. Ray's internal KV takes no timeout of its own (its GCS client retries a hung call for
    `gcs_rpc_server_reconnect_timeout_s`, 60 s by default), so a close or a release that must not outlast its own
    deadline runs its KV calls here (#6859 R4-M1)."""
    outcome: dict[str, Any] = {}

    def run() -> None:
        try:
            outcome["value"] = call()
        except BaseException as exc:  # noqa: BLE001 -- handed to the caller
            outcome["error"] = exc

    thread = threading.Thread(target=run, name="probe-ray-kv-call", daemon=True)
    thread.start()
    thread.join(max(seconds, 0.0))
    if thread.is_alive():
        raise KVTimeout(f"Ray's KV did not answer within {seconds:g} s")
    if "error" in outcome:
        raise outcome["error"]
    return outcome["value"]


def get_node_id() -> str | None:
    """This process's Ray node id (one raylet per machine or container, kept across worker restarts), else None:
    not on Ray, or unreadable. Read locally, not from the KV."""
    try:
        import ray

        if not ray.is_initialized():
            return None
        node_id = ray.get_runtime_context().get_node_id()
    except Exception:  # noqa: BLE001 -- unreadable: nothing is adopted on it
        return None
    return str(node_id) if node_id else None


def _connect() -> Any:
    try:
        import ray
        from ray.experimental import internal_kv
    except ImportError:
        return None
    if not ray.is_initialized() or not internal_kv._internal_kv_initialized():
        return None
    return internal_kv


STORE = RayTokenStore()
