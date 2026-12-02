"""SSH-into-task debug helpers.

Public surface:

- ``debug(...)`` / ``with_debugcontext(...)`` — re-exported from ``flyteplugins.union``.
- ``SSHDebug`` — resolve the connection; import it from ``flyteplugins.union.remote``.

`debug(...)` is the convenience for the two common cases (it just wraps `with_debugcontext`):

```python
import flyte
from flyteplugins.union import debug
from flyteplugins.union.remote import SSHDebug

flyte.init_from_config()

run = debug(my_task, x=1)          # launch a NEW task in debug mode
run = debug("some-prior-run")      # relaunch an EXISTING run in debug mode (fetches its code+inputs)

print(SSHDebug.connect(run.name).ssh_config)   # paste into ~/.ssh/config, then `ssh flyte-debug`
```

The `flyte debug <run>` CLI relaunches **and** connects in one shot.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, Optional

import flyte

if TYPE_CHECKING:
    from flyte import TaskTemplate
    from flyte.remote import Run

__all__ = ["debug", "with_debugcontext"]


def with_debugcontext(
    mode: Any = None,
    *,
    env_vars: Optional[Dict[str, str]] = None,
    ssh_host_name: Optional[str] = None,
    custom_context: Optional[Dict[str, str]] = None,
    **kwargs,
):
    """Like `flyte.with_runcontext`, but preconfigured for ssh-into-task debug.

    Ensures the auto-managed debug keypair exists and merges the ssh-debug env
    (``_F_E_SSH`` / ``_F_SSH_PK`` / ``_F_E_VS``) into *env_vars*; all other
    arguments are forwarded unchanged. Returns the same runner as
    `with_runcontext`, so call ``.run(task, ...)`` / ``.rerun(run, ...)`` on it.

    *ssh_host_name* records the intended ssh Host alias on the run's *custom_context*
    (under ``ssh-host-name``); it is propagation/record only — the alias used to build
    the local ssh-config is the one threaded directly to `SSHDebug.connect`.
    """
    from flyteplugins.union.remote._ssh_debug import SSH_HOST_NAME_CONTEXT_KEY, launch_env

    cc = dict(custom_context or {})
    if ssh_host_name:
        cc[SSH_HOST_NAME_CONTEXT_KEY] = ssh_host_name
    return flyte.with_runcontext(mode, env_vars=launch_env(env_vars), custom_context=cc or None, **kwargs)


def debug(
    target: "str | TaskTemplate",
    *args: Any,
    action_name: str = "a0",
    name: Optional[str] = None,
    ssh_host_name: Optional[str] = None,
    custom_context: Optional[Dict[str, str]] = None,
    task_template: "Optional[TaskTemplate]" = None,
    inputs: Optional[Dict[str, Any]] = None,
    env_vars: Optional[Dict[str, str]] = None,
    **kwargs: Any,
) -> "Run":
    """Launch a task, or relaunch an existing run, with ssh-into-task debug enabled. Returns the `Run`.

    Two forms (mirroring `flyte.run` / `flyte.rerun`), both with the ssh-debug env injected so the new
    run comes up with sshd:

    - **`debug(task, x=1)`** — run ``task`` in debug mode (= `with_debugcontext().run(task, x=1)`).
    - **`debug("run-name")`** — relaunch an existing run in debug mode, fetching its code + inputs
      (= `with_debugcontext().rerun("run-name")`). Pass ``inputs={...}`` to change parameters or
      ``task_template=`` to substitute code.

    Then connect with `SSHDebug.connect(run.name)` (or use the `flyte debug <run>` CLI, which relaunches
    **and** connects in one shot).

    :param target: a `TaskTemplate` to launch, or a prior run name (str) to relaunch.
    :param action_name: (run-name form) action to source the task + inputs from (default ``a0``).
    :param name: explicit name for the new run; omit to let the platform assign one. A fixed name
        makes the launch idempotent — relaunching with the same name re-uses the existing run.
    :param ssh_host_name: record the intended ssh Host alias on the run's custom_context
        (``ssh-host-name``); record/propagation only (see `with_debugcontext`).
    :param custom_context: extra custom-context key/values to attach to the run (merged with
        ``ssh-host-name`` when *ssh_host_name* is given).
    :param task_template: (run-name form) substitute task to run instead of the prior run's code.
    :param inputs: (run-name form) native input overrides; omit to reuse the prior run's inputs.
    :param env_vars: extra env vars to set on the run (merged with the ssh-debug env).
    :param args, kwargs: (task form) inputs to pass to ``target`` (like `flyte.run(task, *args, **kwargs)`).
    :return: the new ssh-debug Run.
    """
    # TODO: add a `recover=` param (recover from the run being relaunched) once the flyteidl2
    # RunSpec.recover field + backend support ship.
    ctx = with_debugcontext(name=name, env_vars=env_vars, ssh_host_name=ssh_host_name, custom_context=custom_context)
    if isinstance(target, str):
        return ctx.rerun(target, action_name, task_template=task_template, inputs=inputs)
    return ctx.run(target, *args, **kwargs)
