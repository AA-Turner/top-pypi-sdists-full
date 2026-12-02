"""`probe.init(config_file=..., config_inputs={...})` and their launcher twins `PROBE_CONFIG_FILE`,
`PROBE_CONFIG_INPUTS` (JSON): read before the run opens (the file's values join `config=`), acted on once
it is open (the file kept, the named lines linked). Never raises into the script. Plan run-config-inputs."""

from __future__ import annotations

import json
import os
import threading
import time
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

#: The launcher's twins of the two arguments; an argument wins over its variable.
CONFIG_FILE_ENV = "PROBE_CONFIG_FILE"
CONFIG_INPUTS_ENV = "PROBE_CONFIG_INPUTS"
#: At most this long (s), when the run closes or its launcher exits, for the config file to be kept and the
#: config inputs linked.
SETTLE_CONFIG_S = 10.0
#: The run's attribute holding the thread that keeps its config file.
_FILE_THREAD_KEY = "_config_file_thread"


@dataclass
class RunConfigArgs:
    """What `config_file=` / `config_inputs=` asked for, read before the run opens."""

    config_file: Any = None
    config_inputs: Any = None
    #: The effective config as written (credentials and all): what `config_inputs` paths read.
    raw_config: dict[str, Any] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)

    @property
    def is_empty(self) -> bool:
        return self.config_file is None and self.config_inputs is None and not self.errors

    @classmethod
    def load_from(cls, kw: dict, environ: Mapping[str, str] | None = None) -> "RunConfigArgs":
        """Take the two arguments out of ``kw`` (else the environment), read the file, and put the
        effective config (the file's scrubbed values under ``kw['config']``) back in ``kw``."""
        environ = os.environ if environ is None else environ
        args = cls()
        path = kw.pop("config_file", None) or environ.get(CONFIG_FILE_ENV, "").strip() or None
        inputs = kw.pop("config_inputs", None)
        if inputs is None and environ.get(CONFIG_INPUTS_ENV, "").strip():
            try:
                inputs = json.loads(environ[CONFIG_INPUTS_ENV])
            except ValueError as exc:
                args.errors.append(f"config_inputs: {CONFIG_INPUTS_ENV} is not JSON ({exc})")
        args.config_inputs = inputs
        if path is None and inputs is None:
            return args
        user_config = _get_user_config(kw.get("config"), args.errors)
        if kw.get("config") is not None and user_config is None:
            return args  # `config=` itself is unreadable: the run's own check refuses it, as without a file
        if path is not None:
            from ..run.config_file import load_config_file, merge_config

            found = load_config_file(path)
            args.config_file = found
            if found.error is not None:
                args.errors.append(found.error)
                _warn(f"probe: {found.error}; the run goes on without it")
            else:
                kw["config"] = merge_config(found.scrubbed_values, user_config)
                args.raw_config = merge_config(found.values, user_config)
                return args
        args.raw_config = dict(user_config or {})
        return args

    def start(self, run: Any) -> None:
        """Once the run is open, from its owner writer only: keep the file and link the named lines, on
        background threads. Never raises."""
        try:
            if self.is_empty or getattr(run, "disabled", False):
                return
            if getattr(run, "_sends_terminal_status", True) is False:
                return  # another rank of the job owns the run: its rank 0 does this once
            from ..run.config_file import merge_config
            from ..run.config_inputs import start_config_inputs

            stored = (getattr(run, "_data", None) or {}).get("config")
            config = merge_config(stored if isinstance(stored, dict) else {}, self.raw_config)
            if self.config_file is not None or self.errors:
                thread = threading.Thread(target=self._keep_file, args=(run,), name="probe-config-file", daemon=True)
                run.__dict__[_FILE_THREAD_KEY] = thread
                thread.start()
            if self.config_inputs is not None:
                start_config_inputs(run, self.config_inputs, config)
        except Exception:  # noqa: BLE001 -- never into the job
            pass

    def _keep_file(self, run: Any) -> None:
        from ..run.config_file import upload_config_file
        from ..run.launch.fields import get_launch_fields

        errors = list(self.errors)
        found = self.config_file
        if found is not None and found.error is None:
            failed = upload_config_file(run, found)
            if failed is not None:
                errors.append(failed)
                _warn(f"probe: {failed}")
        if errors:
            get_launch_fields(run).add(run, errors=errors)


def settle_run_config(run: Any, until: float) -> None:
    """At the run's close: wait, until ``until``, for its config file to be kept and its config inputs
    linked, so both are queued ahead of the close. Never raises."""
    try:
        thread = run.__dict__.get(_FILE_THREAD_KEY)
        if thread is not None:
            thread.join(max(0.0, 0.5 * (until - time.monotonic())))
        sender = run.__dict__.get("_config_inputs_sender")
        if sender is not None:
            sender.settle(until)
    except Exception:  # noqa: BLE001 -- a close never raises over a launch note
        pass


def _get_user_config(config: Any, errors: list[str]) -> dict[str, Any] | None:
    """`config=` as plain JSON, or None (an unreadable one is left for the run's own check)."""
    if config is None:
        return None
    try:
        from ..values.values import to_config

        return to_config(config)
    except Exception as exc:  # noqa: BLE001
        errors.append(f"config_file: config= could not be merged ({exc})")
        return None


def _warn(text: str) -> None:
    from ...foundation.safe_warn import safe_warn

    safe_warn.warn(text)
