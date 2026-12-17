"""Host-only handoff for a function warming up for its startup snapshot."""

from __future__ import annotations

import importlib
import os
import time
from pathlib import Path

_GATE_DIR_ENV = "CHALK_FUNCTION_SNAPSHOT_GATE_DIR"
_ACTIVATION_ID = "CHALK_FUNCTION_SNAPSHOT_ACTIVATION_ID"
_EXCHANGE_TOKEN = "CHALK_REMOTE_AUTH_EXCHANGE_TOKEN"
_EXCHANGE_TOKEN_PATH = "CHALK_REMOTE_AUTH_EXCHANGE_TOKEN_PATH"
_FNQ_CONSUMER_ENDPOINT = "CHALK_FNQ_CONSUMER_ENDPOINT"
_FNQ_FUNCTION_NAME = "CHALK_FNQ_FUNCTION_NAME"
_FNQ_TOKEN_FILE = "CHALK_FUNCTION_QUEUE_TOKEN_FILE"
_DEFAULT_FNQ_TOKEN_FILE = "/var/run/secrets/chalk-function-queue/identity-token"


def prepare_startup_snapshot() -> bool:
    """Check that the installed SDK can authenticate using the mounted credential."""
    if not os.environ.get(_GATE_DIR_ENV):
        return False
    fallback = os.environ.pop(_EXCHANGE_TOKEN, None)
    try:
        # The function image supplies its SDK independently of the remote-call runtime.
        sdk = importlib.import_module("chalkcompute._remote_call_client")
        resolve_auth = getattr(sdk, "resolve_service_auth_context", None)
        if callable(resolve_auth) and resolve_auth() is not None:
            return True
    except (ImportError, RuntimeError):
        pass

    if fallback is not None:
        os.environ[_EXCHANGE_TOKEN] = fallback
        os.environ.pop(_EXCHANGE_TOKEN_PATH, None)
    return False


def _require_credential(path: str | None, name: str) -> None:
    try:
        if path:
            with Path(path).open("rb") as token:
                if token.read(1):
                    return
    except OSError:
        pass
    raise RuntimeError(f"Function snapshot activation requires a mounted {name} credential")


def _activate(activation_id: str) -> None:
    container, _, generation = activation_id.rpartition(":")
    if not container or not generation.isascii() or not generation.isdecimal():
        raise RuntimeError("Invalid function snapshot activation generation")
    _require_credential(os.environ.get(_EXCHANGE_TOKEN_PATH), "outbound auth")
    if not os.environ.get(_FNQ_CONSUMER_ENDPOINT) or not os.environ.get(_FNQ_FUNCTION_NAME):
        raise RuntimeError("Function snapshot activation requires the authenticated queue consumer")
    _require_credential(os.environ.get(_FNQ_TOKEN_FILE) or _DEFAULT_FNQ_TOKEN_FILE, "function queue")
    # Invalidate SDK caches from warm-up after checking the mounts for this replica.
    os.environ[_ACTIVATION_ID] = activation_id


def await_startup_snapshot_activation() -> None:
    """Mark warm-up complete and wait for the host before enabling admission."""
    if not (gate_dir := os.environ.get(_GATE_DIR_ENV)):
        return
    gate = Path(gate_dir)
    destination = gate / "destination" / "activate"
    (gate / "ready" / "checkpoint-ready-v2").touch(exist_ok=False)

    # A checkpoint can be kept longer than a startup timeout. The host owns the
    # deadline and publishes the generation atomically after capture or restore.
    while True:
        try:
            activation_id = destination.read_text(encoding="ascii")
        except FileNotFoundError:
            time.sleep(0.1)
            continue
        _activate(activation_id)
        return
