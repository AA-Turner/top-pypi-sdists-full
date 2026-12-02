"""Fork a prior run: reuse its succeeded actions, but replay it with your current code.

`fork` is the one thing recovery refuses: `flyte rerun(run, recover=True)` replays the source
run's code as-is (durability against infrastructure failures), while `fork(run,
task_template=...)` recovers that run while substituting your code. It is the Union-only half
of that pair.

```python
import flyte
from flyteplugins.union import fork, with_forkcontext

flyte.init_from_config()

run = fork("ul56wcvgqrb9vzhzz5l2", task_template=my_task)                   # replay with new code
run = with_forkcontext(name="fix-1").fork("ul56...", task_template=my_task)  # ...with run context
run = fork("ul56wcvgqrb9vzhzz5l2", task_template=my_task, x=2)              # ...and a new input
```

Keyword inputs change the root action's parameters; any input not passed keeps the source
run's value, so passing none replays the source inputs as they were. Actions recovered from the
source run keep the outputs they produced under its inputs, so pass `force_rerun_actions` for
the ones that must re-execute against the new ones. Pass
`task_action_inputs={action_name: {input: value}}` to change the inputs of any other task action
in the run: that action and everything that depends on it re-run, its ancestors re-run to call
it again, and everything else is reused.

`task_template` is the run's new code by default. Pass `target_action="<action name>"` to apply
the code update to that one task action instead: only that action and the tasks it calls run the
updated code, and the rest of the run keeps the source run's. A fork updates the code of one
action, the root or any other; input overrides can go on any number of actions alongside it.

`with_forkcontext(...)` takes the same keyword arguments as `flyte.with_runcontext` and adds
`fork()` to the runner it returns; `flyte fork <run> <file.py> <task>` is the CLI
counterpart.

The source run may still be running (where the organization allows it). Recovery is decided per
action as the fork reaches it: an action the source has already finished successfully is reused,
and one the source is still running runs again in the fork, so it can run twice. The source keeps
running unless `abort_source=True`; `wait_for=[...]` waits for named source actions to succeed
first, so the fork reuses them instead. `fork_plan(...)` shows what a fork would reuse, without
forking:

```python
plan = fork_plan("ul56wcvgqrb9vzhzz5l2")                       # what is reused / in flight
run = fork("ul56...", wait_for=["n3-build_features"], abort_source=True)
```
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import (
    TYPE_CHECKING,
    Any,
    Awaitable,
    Callable,
    Dict,
    Iterable,
    List,
    Mapping,
    Optional,
    Sequence,
    get_origin,
)

from flyte._logging import logger
from flyte._run import _Runner
from flyte.models import ActionPhase
from flyte.syncify import syncify

from flyteplugins.union.errors import ForkWaitFailedError, ForkWaitTimeoutError, SourceActionNotStartedError

if TYPE_CHECKING:
    from flyte import TaskTemplate
    from flyte.remote import Run

__all__ = ["ForkPlan", "PlannedAction", "fork", "fork_plan", "with_forkcontext"]

#: Root action name. Overrides keyed by it are the root's inputs, not an overrides-file entry.
ROOT_ACTION = "a0"

#: Phases whose output a fork reuses: the source's final attempt succeeded, or it was itself
#: recovered from an earlier run.
REUSABLE_PHASES = frozenset({ActionPhase.SUCCEEDED, ActionPhase.RECOVERED})

#: Seconds between polls of the source run while waiting for `wait_for` actions. Module-level
#: so tests (and impatient callers) can shrink it.
WAIT_POLL_INTERVAL = 5.0

# Indirections the wait loop goes through, so tests can drive time without sleeping.
_sleep = asyncio.sleep
_monotonic = time.monotonic


class _Unset:
    """The default of `fork()`'s options, so an option passed explicitly, even with the value it
    defaults to, can be told from one left out."""

    def __repr__(self) -> str:
        return "<unset>"

    def __bool__(self) -> bool:
        return False


UNSET: Any = _Unset()


def _check_option_collisions(
    task_name: str, input_names: Iterable[str], target_action: Optional[str], explicit: Iterable[str]
) -> None:
    """Refuse a fork option passed explicitly for a task that has an input of the same name.

    `fork(..., wait_for=x)` binds `x` to the option, never to a task input called `wait_for`, so
    the call is ambiguous; the input is reachable through `task_action_inputs` instead.
    """
    clash = sorted(set(explicit) & set(input_names))
    if clash:
        key = target_action or ROOT_ACTION
        example = ", ".join(f"{n!r}: ..." for n in clash)
        raise ValueError(
            f"{clash} {'is' if len(clash) == 1 else 'are'} both a fork option and an input of task "
            f"{task_name!r}; as a keyword it means the fork option. To set the task input, pass "
            f"task_action_inputs={{{key!r}: {{{example}}}}}."
        )


def _fork_options(abort_source: Any, wait_for: Any, wait_timeout: Any) -> tuple[bool, Optional[List[str]], Any]:
    """`fork()`'s options with their defaults filled in and their types checked."""
    if abort_source is UNSET:
        abort_source = False
    elif not isinstance(abort_source, bool):
        raise TypeError(f"abort_source must be a bool, got {type(abort_source).__name__}.")
    if wait_for is UNSET or wait_for is None:
        wait_for = None
    elif isinstance(wait_for, str):
        wait_for = [wait_for]
    elif isinstance(wait_for, (list, tuple)) and all(isinstance(n, str) for n in wait_for):
        wait_for = list(wait_for)
    else:
        raise TypeError(f"wait_for must be an action name or a list of them, got {wait_for!r}.")
    if wait_timeout is UNSET:
        wait_timeout = None
    elif wait_timeout is not None and not isinstance(wait_timeout, timedelta):
        raise TypeError(f"wait_timeout must be a datetime.timedelta, got {type(wait_timeout).__name__}.")
    return abort_source, wait_for, wait_timeout


def _abort_reason(new_run: str) -> str:
    return f"superseded by fork {new_run}"


def format_duration(td: timedelta) -> str:
    """A compact duration: `45s`, `3m05s`, `1h12m`, `2d3h`."""
    total = max(int(td.total_seconds()), 0)
    days, rem = divmod(total, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, seconds = divmod(rem, 60)
    if days:
        return f"{days}d{hours}h" if hours else f"{days}d"
    if hours:
        return f"{hours}h{minutes:02d}m" if minutes else f"{hours}h"
    if minutes:
        return f"{minutes}m{seconds:02d}s" if seconds else f"{minutes}m"
    return f"{seconds}s"


class _ForkReporter:
    """Where a fork reports its progress around the submission. Logs by default; the CLI swaps in
    one that prints."""

    def waiting(self, run_name: str, action: str) -> None:
        logger.info(f"Waiting for {action} to succeed in {run_name} ...")

    def waited(self, run_name: str, action: str, phase: ActionPhase, elapsed: timedelta) -> None:
        logger.info(f"{action} {phase.value} in {run_name} after {format_duration(elapsed)}")

    def wait_skipped(self, run_name: str, phase: ActionPhase) -> None:
        logger.info(f"Source run {run_name} already finished ({phase.value}); nothing to wait for.")

    def aborted(self, run_name: str, reason: str) -> None:
        logger.info(f'Aborted {run_name} (reason: "{reason}")')

    def abort_skipped(self, run_name: str, phase: ActionPhase) -> None:
        logger.info(f"Source run {run_name} already finished ({phase.value}); not aborting it.")

    def abort_failed(self, run_name: str, new_run: str, error: BaseException) -> None:
        logger.warning(abort_failed_message(run_name, new_run, error))


def abort_failed_message(run_name: str, new_run: str, error: BaseException) -> str:
    """The warning when the fork exists but its source could not be aborted (the console's wording)."""
    message = getattr(error, "message", None) or str(error) or type(error).__name__
    return (
        f"Fork {new_run} was created, but run {run_name} couldn't be aborted: {message}. It may still be "
        f"running; check its page."
    )


#: `fork()`'s keyword-only options. A root task input with one of these names cannot be passed as a
#: keyword input; it goes through `task_action_inputs={"a0": {...}}` instead.
FORK_OPTION_NAMES = frozenset({"abort_source", "wait_for", "wait_timeout"})


@dataclass(frozen=True)
class PlannedAction:
    """One source-run action, as a fork plan sees it."""

    name: str
    task_name: Optional[str]
    phase: ActionPhase
    started_at: Optional[datetime] = None

    @property
    def short_task_name(self) -> Optional[str]:
        """The task's name without its environment prefix: `slow_features` for `env.slow_features`."""
        return self.task_name.rsplit(".", 1)[-1] if self.task_name else None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "task_name": self.task_name,
            "phase": self.phase.value,
            "started_at": self.started_at.isoformat() if self.started_at else None,
        }


@dataclass(frozen=True)
class ForkPlan:
    """What a fork of *source_run* would reuse, as of *as_of*. Built client-side from the source
    run's action list; see `fork_plan`.

    Buckets (the root action `a0` is in none of them; it always runs):

    - `reused`: succeeded (or recovered) in the source; the fork reuses their outputs. With a
      code change (`task_template`), any of them whose code changed re-runs instead, which only
      the fork itself can tell, so this is an upper bound.
    - `in_flight`: still queued, running or paused in the source. Each runs again in the fork
      unless it finishes in the source before the fork reaches it — so it may run twice.
    - `rerun`: failed, aborted or timed out in the source; they run again in the fork.
    - `overridden`: `task_action_inputs` keys (and a non-root `target_action`): they re-run with
      the new inputs or code. `override_inputs` names the inputs each one changes.
    - `implied_reruns`: other actions the fork re-runs on purpose: the ancestors of the overridden
      actions, which re-run to call them again, and `force_rerun_actions` (`forced_reruns`).
    - `truncated`: the source has more actions than the plan listed (see `fork_plan`'s
      *max_actions*), so the buckets cover only the first ones.
    """

    source_run: str
    source_phase: ActionPhase
    as_of: datetime
    reused: List[PlannedAction] = field(default_factory=list)
    in_flight: List[PlannedAction] = field(default_factory=list)
    overridden: List[str] = field(default_factory=list)
    implied_reruns: List[str] = field(default_factory=list)
    rerun: List[PlannedAction] = field(default_factory=list)
    forced_reruns: List[str] = field(default_factory=list)
    override_inputs: Dict[str, List[str]] = field(default_factory=dict)
    truncated: bool = False

    @property
    def source_is_running(self) -> bool:
        return not self.source_phase.is_terminal

    def to_dict(self) -> Dict[str, Any]:
        return {
            "source_run": self.source_run,
            "source_phase": self.source_phase.value,
            "source_is_running": self.source_is_running,
            "as_of": self.as_of.isoformat(),
            "reused": [a.to_dict() for a in self.reused],
            "in_flight": [a.to_dict() for a in self.in_flight],
            "rerun": [a.to_dict() for a in self.rerun],
            "overridden": list(self.overridden),
            "override_inputs": {k: list(v) for k, v in self.override_inputs.items()},
            "implied_reruns": list(self.implied_reruns),
            "forced_reruns": list(self.forced_reruns),
            "truncated": self.truncated,
        }

    def __rich__(self) -> Any:
        from rich.console import Group
        from rich.table import Table
        from rich.text import Text

        def count(n: int) -> str:
            return f"{n} action" if n == 1 else f"{n} actions"

        as_of = self.as_of.astimezone().strftime("%H:%M:%S")
        grid = Table.grid(padding=(0, 2))
        grid.add_column(no_wrap=True)
        grid.add_column(justify="right", no_wrap=True)
        grid.add_column()
        grid.add_row("  [green]✓[/green] reused", count(len(self.reused)), "succeeded in the source")
        if self.in_flight or self.source_is_running:
            grid.add_row(
                "  [yellow]⟳[/yellow] in flight",
                count(len(self.in_flight)),
                "still running in the source; they re-run in the fork\nunless they finish before the fork reaches them",
            )
            shown = self.in_flight[:10]
            width = max((len(a.short_task_name or "") for a in shown), default=0)
            for a in shown:
                since = f" {format_duration(self.as_of - a.started_at)}" if a.started_at else ""
                task = f"{(a.short_task_name or ''):<{width}}  " if width else ""
                grid.add_row("", "", Text(f"  {task}{a.name}  {a.phase.value}{since}", style="dim"))
            if len(self.in_flight) > len(shown):
                grid.add_row("", "", Text(f"  ... and {len(self.in_flight) - len(shown)} more", style="dim"))
        if self.overridden:
            detail = ", ".join(
                f"{name} · {', '.join(self.override_inputs[name])}" if self.override_inputs.get(name) else name
                for name in self.overridden
            )
            grid.add_row("  [cyan]✎[/cyan] overridden", count(len(self.overridden)), detail)
        ancestors = [a for a in self.implied_reruns if a not in self.forced_reruns]
        reasons = []
        if ancestors:
            reasons.append(f"ancestors of overrides: {', '.join(ancestors)}")
        if self.forced_reruns:
            reasons.append(f"forced: {', '.join(self.forced_reruns)}")
        if self.rerun:
            reasons.append(f"did not succeed in the source: {', '.join(a.name for a in self.rerun)}")
        n_rerun = len(self.implied_reruns) + len(self.rerun)
        if n_rerun:
            grid.add_row("  [magenta]↻[/magenta] re-run", count(n_rerun), "; ".join(reasons))
        parts = [Text(f"Reuse plan (as of {as_of})", style="bold"), grid]
        if self.truncated:
            parts.append(Text("  Plan truncated: the source has more actions than were listed.", style="dim"))
        return Group(*parts)


@dataclass
class _ResolvedOverrides:
    """Per-action overrides validated against the source run, ready to upload."""

    # Action name -> its override inputs (flyteidl2.task.common_pb2.Inputs). Each is uploaded to its
    # own file, which the overrides file references by path (ActionOverridesData.input_uris).
    inputs: Dict[str, Any] = field(default_factory=dict)
    ancestors: Dict[str, List[str]] = field(default_factory=dict)
    warnings: List[str] = field(default_factory=list)
    # Overridden actions a running source has not reached yet, left to resolve after a wait.
    unreached: List[str] = field(default_factory=list)

    def merged_with(self, other: "_ResolvedOverrides") -> "_ResolvedOverrides":
        """These overrides plus *other*'s, resolved later for the actions these left unreached."""
        ancestors = {**self.ancestors, **other.ancestors}
        return _ResolvedOverrides(
            inputs={**self.inputs, **other.inputs},
            ancestors=ancestors,
            warnings=_rename_warnings(ancestors),
            unreached=list(other.unreached),
        )

    @property
    def implied(self) -> List[str]:
        """Ancestors (excluding the root) that will re-run so the overridden actions are called again."""
        seen: Dict[str, None] = {}
        for chain in self.ancestors.values():
            for a in chain:
                if a != ROOT_ACTION:
                    seen.setdefault(a, None)
        return list(seen)


class _ForkRunner(_Runner):
    """A `flyte` run context that can `fork()` a prior run.

    Everything `flyte.with_runcontext(...)` offers, plus `fork(...)`: a recovery run of a prior
    run — its succeeded actions are reused — whose code is yours.
    """

    #: Progress around the submission (waiting, aborting). The CLI replaces it to print.
    _reporter: _ForkReporter = _ForkReporter()
    #: Set by the CLI, whose fork options and task inputs never share a name on the command line
    #: (task inputs named like a fork option are routed through `task_action_inputs`).
    _options_disambiguated: bool = False

    @syncify
    async def fork(
        self,
        run_name: str,
        task_template: TaskTemplate | None = None,
        force_rerun_actions: Sequence[str] | None = None,
        allow_missing_source_outputs: bool = False,
        task_action_inputs: Mapping[str, Mapping[str, Any]] | None = None,
        target_action: str | None = None,
        *,
        abort_source: bool = UNSET,
        wait_for: Sequence[str] | None = UNSET,
        wait_timeout: timedelta | None = UNSET,
        **inputs: Any,
    ) -> Run:
        """Fork run *run_name*, replaying it with new code and/or inputs. Returns a `Run`.

        Actions that succeeded in *run_name* and are unchanged are reused; the ones whose code
        you edited re-execute, and so does anything downstream of them, since a changed output
        changes its consumers' inputs. Remote-only.

        Args:
            run_name: Name of the run to fork.
            task_template: Substitute task to run instead of the source run's code. Omit it and
                the source run's code is replayed as-is.
            force_rerun_actions: Names of actions that must re-execute even though they
                succeeded in the source run (escape hatch). A listed parent action re-enqueues
                its children — list them too to force the whole subtree. Unknown names are
                ignored.
            allow_missing_source_outputs: Proceed when the source run's outputs were cleaned up
                from storage, using its inputs URI directly. Forking needs only the inputs, but
                the client cannot verify those still exist — if they were deleted too, the
                forked run fails at runtime.
            task_action_inputs: Input overrides for task actions of the source run, keyed by action
                name: `{"<action name>": {"<input>": <native value>}}`. Each value is converted
                against that action's own interface; inputs left out keep the value the new run
                computes. The overridden action re-runs, so does anything that consumes its
                outputs, and its ancestors re-run to call it again. `a0` is the root action and is
                the same as passing keyword inputs. Only task actions accept overrides.
            target_action: The task action to apply the code update to: it runs *task_template*,
                which must be that action's task. It and the tasks it calls run the updated code;
                its ancestors re-run to call it, on their own code. Defaults to the root action,
                whose code is the whole run's.
            inputs: Native keyword inputs to change the root action's parameters. Any input not
                passed keeps the source run's value, so passing none replays the source inputs
                wholesale. Every action recovered from the source run keeps the output it
                produced under the *original* inputs — pass `force_rerun_actions` for the ones
                that must re-execute against the new ones. With a non-root *target_action*, they
                are that action's inputs instead, since *task_template* is its task.
            abort_source: Abort the source run after the fork is created, if it is still running,
                with the reason "superseded by fork <new run>". The fork is created first, so a
                failed submission never leaves the source aborted. A source that already finished
                is left alone.
            wait_for: Names of source-run actions to wait for before forking, so the fork reuses
                them instead of running them a second time. Each must succeed: one that fails,
                is aborted or times out raises `ForkWaitFailedError` and nothing is forked. A no-op
                when the source run has finished. The fork is checked before the wait (its inputs,
                its code, and the overrides of actions the source has reached), so a mistake there
                fails right away; overrides of actions the source reaches during the wait, and
                whether the organization allows forking a running run, are checked when the fork
                is submitted, after the wait.
            wait_timeout: How long to wait for *wait_for* in all; `ForkWaitTimeoutError` (with
                `.pending`) when it elapses. Waits indefinitely by default.

        A source run that is still running can be forked where the organization allows it. Each
        action the source already succeeded at is reused; one it is still running runs again in
        the fork, unless it succeeds in the source before the fork reaches it. See `fork_plan`.

        Returns:
            the new Run.
        """
        explicit = (
            frozenset()
            if self._options_disambiguated
            else frozenset(
                name
                for name, value in (
                    ("abort_source", abort_source),
                    ("wait_for", wait_for),
                    ("wait_timeout", wait_timeout),
                )
                if value is not UNSET
            )
        )
        if task_template is not None:
            interface = getattr(task_template, "native_interface", None)
            _check_option_collisions(
                getattr(task_template, "name", "?"),
                getattr(interface, "inputs", None) or (),
                target_action,
                explicit,
            )
        abort_source, wait_for, wait_timeout = _fork_options(abort_source, wait_for, wait_timeout)
        if wait_timeout is not None and not wait_for:
            raise ValueError("wait_timeout needs wait_for: the source actions to wait for.")
        task_action_inputs = {k: dict(v) for k, v in (task_action_inputs or {}).items()}
        if target_action and task_template is None:
            raise ValueError(f"target_action={target_action!r} needs a task_template: the code to run on that action.")
        if target_action and target_action != ROOT_ACTION:
            own = task_action_inputs.setdefault(target_action, {})
            both = sorted(set(own) & set(inputs))
            if both:
                raise ValueError(f"Input(s) {both} were given both as keyword inputs and under {target_action!r}.")
            own.update(inputs)
            inputs = {}
        root_overrides = task_action_inputs.pop(ROOT_ACTION, {})
        both = sorted(set(root_overrides) & set(inputs))
        if both:
            raise ValueError(f"Input(s) {both} were given both as keyword inputs and under {ROOT_ACTION!r}.")
        inputs = {**inputs, **root_overrides}
        if not run_name:
            raise ValueError(
                "fork() requires the name of the run to fork, e.g. fork('ul56wcvgqrb9', task_template=my_task)"
            )
        if self._mode != "remote":
            raise NotImplementedError(
                f"fork is only supported in remote mode, got mode={self._mode!r}. Forking reuses a prior "
                f"run's actions from the control plane, which has no local equivalent."
            )

        if inputs:
            # Recovery reuses succeeded actions by name, and those actions ran under the source
            # run's inputs. Whether any reused output depends on the changed inputs is not
            # something the client can tell, and often none does, so this states the fact at
            # info rather than warning on every fork with inputs.
            logger.info(
                f"Forking {run_name} with inputs {sorted(inputs)} changed. Actions recovered from "
                f"{run_name} keep the outputs they produced under its inputs; pass "
                f"force_rerun_actions=[...] for any that must re-execute against the new ones."
            )

        async def wait() -> None:
            await _wait_for_source_actions(run_name, wait_for or (), wait_timeout, self._reporter)

        # The wait happens inside the launch, once everything that does not depend on the source's
        # progress is checked, so a bad override, interface or bundle fails before a long wait.
        run = await self._launch(
            run_name,
            task_template,
            force_rerun_actions,
            allow_missing_source_outputs,
            inputs,
            task_action_inputs,
            target_action if target_action != ROOT_ACTION else None,
            before_submit=wait if wait_for else None,
            explicit_options=explicit if task_template is None else frozenset(),
        )
        if abort_source:
            # Only now that the fork exists: a failed submission must not cost the source run. And
            # the fork does exist, so failing to abort is a warning, never an error that loses it.
            new_run = getattr(run, "name", None) or "?"
            try:
                await _abort_source(run_name, new_run, self._reporter)
            except Exception as e:
                self._reporter.abort_failed(run_name, new_run, e)
        return run

    async def _launch(
        self,
        run_name: str,
        task_template: TaskTemplate | None,
        force_rerun_actions: Sequence[str] | None,
        allow_missing_source_outputs: bool,
        inputs: Dict[str, Any],
        task_action_inputs: Optional[Dict[str, Dict[str, Any]]] = None,
        target_action: Optional[str] = None,
        *,
        before_submit: Optional[Callable[[], Awaitable[None]]] = None,
        explicit_options: frozenset = frozenset(),
    ) -> Run:
        """Submit the forked run: local code (or the source run's), its inputs, RECOVER relation.

        *before_submit* (the `wait_for` wait) is awaited once the fork is checked and before it is
        submitted. While the source is running, an override or *target_action* it has not reached
        yet is then resolved after the wait instead of failing. *explicit_options* are the fork
        options the caller passed, checked against the source's root inputs when the fork replays
        the source's own code.

        flyte 2.6 dropped `task_template` from `rerun` (replaying a run with new code is fork's
        job), and `rerun` refuses to recover a run whose inputs changed, which fork supports. So
        fork owns the whole submission, new code and changed inputs alike, rather than
        delegating half of it. Everything below the assembly (RunSpec inheritance, ids,
        submission) is the SDK's.
        """
        from flyte._initialize import get_init_config
        from flyte._internal.runtime.convert import prepare_new_run_inputs
        from flyte.remote._run import RunDetails
        from flyteidl2.common import identifier_pb2

        cfg = get_init_config()
        project = self._project or cfg.project
        domain = self._domain or cfg.domain

        run_details = await RunDetails.get.aio(name=run_name)
        base_run_spec = run_details.pb2.run_spec
        action_details = run_details.action_details
        # A running source may not have reached an action the fork names yet, which is a different
        # mistake from naming one it never had.
        source_running = not _is_done(run_details)

        # Only an action the source can still reach is worth resolving again after the wait.
        defer_unreached = before_submit is not None and source_running

        # A non-root target action's bundle travels in the overrides file; the root keeps its own code.
        code_bundles: Dict[str, Any] = {}
        target_template = task_template
        target_deferred = False
        if target_action:
            try:
                code_bundles[target_action] = await self._build_action_code_bundle(
                    run_name, target_action, task_template, source_running=source_running
                )
            except SourceActionNotStartedError:
                if not defer_unreached:
                    raise
                target_deferred = True
            task_template = None

        if task_template is not None:
            task_spec, _code_bundle, version = await self._build_task_spec_from_template(task_template)
            interface = task_template.native_interface
        else:
            if not action_details.pb2.HasField("task"):
                raise ValueError(f"Run {run_name}'s root action has no task spec to fork.")
            task_spec = action_details.pb2.task
            version = task_spec.task_template.id.version
            from flyte.types._interface import guess_interface

            interface = guess_interface(task_spec.task_template.interface)
            if explicit_options:
                _check_option_collisions(
                    task_spec.task_template.id.name, interface.inputs, target_action, explicit_options
                )

        proto_inputs, offloaded_input_data = await self._resolve_inputs(
            run_name, action_details, interface, inputs, allow_missing_source_outputs
        )

        run_id, project_id = self._resolve_run_target(project, domain, cfg.org)

        # A freshly-built spec may carry empty ids; fill them like _run_remote does.
        tt_id = task_spec.task_template.id
        tt_id.project = tt_id.project or project or ""
        tt_id.domain = tt_id.domain or domain or ""
        tt_id.org = tt_id.org or cfg.org or ""
        tt_id.version = tt_id.version or version

        # Every overridden action and its ancestors must re-execute rather than be recovered, so
        # they join the caller's force_rerun_actions; the overrides file's URI rides on the root
        # inputs' context, which every action of the run inherits.
        rerun: Dict[str, None] = dict.fromkeys(force_rerun_actions or ())
        overrides_uri: Optional[str] = None
        resolved: Optional[_ResolvedOverrides] = None
        if task_action_inputs:
            resolved = await _resolve_action_overrides(
                run_name, task_action_inputs, source_running=source_running, defer_unreached=defer_unreached
            )

        if before_submit is not None:
            await before_submit()
            if target_deferred or (resolved is not None and resolved.unreached):
                # The source may have reached them while waiting; if it has not, they fail now.
                still_running = not _is_done(await RunDetails.get.aio(name=run_name))
                if target_deferred:
                    code_bundles[target_action] = await self._build_action_code_bundle(
                        run_name, target_action, target_template, source_running=still_running
                    )
                if resolved is not None and resolved.unreached:
                    late = await _resolve_action_overrides(
                        run_name,
                        {name: task_action_inputs[name] for name in resolved.unreached},
                        source_running=still_running,
                    )
                    resolved = resolved.merged_with(late)

        if resolved is not None:
            if inputs:
                # Every task action descends from the root, so new root inputs can rename them.
                resolved.warnings.append(
                    f"Changing the root inputs {sorted(inputs)} may rename the overridden actions "
                    f"{list(resolved.inputs)}; their overrides may not apply."
                )
            for warning in resolved.warnings:
                logger.warning(warning)
            if resolved.implied:
                logger.info(f"Forking {run_name}: ancestors re-run to apply the overrides: {resolved.implied}")
            overrides_uri = await _upload_overrides(resolved.inputs, code_bundles, resolved.implied)
            rerun.update(dict.fromkeys([*resolved.inputs, *resolved.implied]))

        # Overrides belong to one fork: the root inputs carry this fork's key, never the source's.
        proto_inputs, offloaded_input_data = await prepare_new_run_inputs(
            proto_inputs, offloaded_input_data, base_run_spec, overrides_uri
        )

        relation = (
            identifier_pb2.RunIdentifier(org=cfg.org, project=project, domain=domain, name=run_name),
            "recover",
        )
        run_spec = self._apply_overrides(
            base_run_spec,
            relation=relation,
            force_rerun_actions=tuple(rerun) or None,
        )
        # Mark the run as a fork, so a fork that only changes code is not shown as a plain recover.
        run_spec.recover.fork = True
        return await self._submit_remote(
            task_spec=task_spec,
            task_id=None,
            proto_inputs=proto_inputs,
            run_spec=run_spec,
            run_id=run_id,
            project_id=project_id,
            offloaded_input_data=offloaded_input_data,
        )

    async def _build_action_code_bundle(
        self, run_name: str, action_name: str, task_template: TaskTemplate, source_running: bool = False
    ) -> Any:
        """Bundle the local code for one task action, as an ActionCodeBundle.

        The action's parent launches it from the bundle, so only the code in the bundle changes:
        the parent's pod keeps serializing the action's other settings (its image, for one).
        """
        from flyte.remote._action import ActionDetails
        from flyteidl2.task import common_pb2

        try:
            action = await ActionDetails.get.aio(run_name=run_name, name=action_name)
        except Exception as e:
            if not _is_not_found(e):
                raise
            raise _missing_action_error(run_name, action_name, e, source_running) from e
        source_task = action.pb2.task.task_template.id.name if action.pb2.HasField("task") else None
        if source_task != task_template.name:
            raise ValueError(
                f"Action {action_name!r} runs task {source_task!r}, not {task_template.name!r}. "
                f"Pass the task that action runs."
            )
        task_spec, bundle, _ = await self._build_task_spec_from_template(task_template)
        # The action's parent still serializes the rest of its TaskTemplate from its own copy of the
        # task, so a changed signature would not apply and would not match the code that runs.
        changes = _interface_changes(action.pb2.task.task_template.interface, task_spec.task_template.interface)
        if changes:
            raise ValueError(
                f"The local {task_template.name!r} changes the task's interface ({'; '.join(changes)}), which a "
                f"code update of action {action_name!r} cannot apply: only its code is replaced, and its "
                f"inputs, outputs and decorator settings stay as its parent defines them. Fork with the "
                f"whole run's code (no target_action) to change them."
            )
        if bundle is None or not bundle.tgz:
            raise ValueError(
                f"Action {action_name!r} needs a source code bundle to run the new code, and this fork built "
                f"none. Use a copy style that bundles the code."
            )
        return common_pb2.ActionCodeBundle(tgz=bundle.tgz, version=bundle.computed_version or "")

    async def _resolve_inputs(
        self,
        run_name: str,
        action_details: Any,
        interface: Any,
        inputs: Dict[str, Any],
        allow_missing_source_outputs: bool,
    ) -> tuple[Any, Any]:
        """The forked run's root inputs: the source run's, with any changed ones overlaid.

        Only the changed inputs are converted — the rest keep the source run's literals, so
        changing one input of a task that has five does not mean retyping the other four. A set
        of changes that covers the whole interface stands on its own, which keeps forking
        possible when the source inputs are gone from storage.
        """
        from flyte._internal.runtime.convert import convert_from_native_to_inputs, overlay_named_literals
        from flyte.models import NativeInterface
        from flyteidl2.task import common_pb2

        if not inputs:
            return await self._source_inputs(action_details, allow_missing_source_outputs)

        unknown = sorted(set(inputs) - set(interface.inputs))
        if unknown:
            known = ", ".join(interface.inputs) or "<none>"
            raise ValueError(f"Unknown input(s) {unknown} for the task being forked. Known inputs: {known}.")

        # Convert against an interface reduced to the changed inputs, so the unchanged ones are
        # not demanded as missing. Interface order is preserved for the resulting literals.
        changed = NativeInterface(
            inputs={k: v for k, v in interface.inputs.items() if k in inputs},
            outputs={},
            _remote_defaults=getattr(interface, "_remote_defaults", None),
        )
        # The same coercion as other actions' overrides: JSON forms (the CLI's a0 values) become
        # the input's Python type, and native values pass through.
        try:
            coerced = {k: await _coerce_json_value(changed.inputs[k][0], v) for k, v in inputs.items()}
        except (TypeError, ValueError) as e:
            raise ValueError(f"Invalid input for the root action: {e}") from e
        converted = await convert_from_native_to_inputs(changed, custom_context=self._custom_context, **coerced)
        if len(changed.inputs) == len(interface.inputs):
            # Every input is new: the source inputs are not needed, and not fetching them is the
            # escape hatch when they have been cleaned up.
            return converted.proto_inputs, None

        proto_inputs, offloaded = await self._source_inputs(action_details, allow_missing_source_outputs)
        if proto_inputs is None:
            # Only the source inputs' URI is in hand (allow_missing_source_outputs), so the ones
            # being kept cannot be read to merge into.
            import flyte.errors

            raise flyte.errors.RuntimeUserError(
                "SourceRunInputsUnavailableError",
                f"Source run {run_name}'s inputs could not be read, so the changed inputs "
                f"{sorted(inputs)} cannot be merged with the ones being kept. Pass every input "
                f"of the task being forked explicitly instead.",
            )

        # An input the source run never carried (added to the task since) still lands.
        merged = overlay_named_literals(proto_inputs.literals, converted.proto_inputs.literals)
        return common_pb2.Inputs(
            literals=merged, context=converted.proto_inputs.context or proto_inputs.context
        ), offloaded

    async def _source_inputs(self, action_details: Any, allow_missing_source_outputs: bool) -> tuple[Any, Any]:
        """The source run's root inputs, as `(proto_inputs, offloaded_input_data)`.

        GetActionData resolves a run's inputs *and* outputs together and 404s wholesale when
        either blob has been cleaned up, so forking an old run can fail on outputs it never
        needed. `allow_missing_source_outputs` opts into proceeding from the inputs URI instead
        — the same escape hatch rerun offers, which the local-code path would otherwise miss by
        not going through rerun at all.
        """
        import flyte.errors
        from connectrpc.code import Code
        from connectrpc.errors import ConnectError
        from flyte._initialize import get_client
        from flyte._run import _uri_inputs_hash
        from flyteidl2.common import run_pb2 as common_run_pb2
        from flyteidl2.task import common_pb2
        from flyteidl2.workflow import run_service_pb2

        try:
            literals = await action_details.input_literals()
        except ConnectError as e:
            if e.code != Code.NOT_FOUND:
                raise
            if not allow_missing_source_outputs:
                raise flyte.errors.RuntimeUserError(
                    "SourceRunDataUnavailableError",
                    f"Source run data for {action_details.pb2.id.name} is no longer in storage "
                    f"(deleted by retention/cleanup). Forking only needs its inputs, but whether "
                    f"those still exist cannot be verified from the client. If you know they are "
                    f"intact, retry with fork(..., allow_missing_source_outputs=True).",
                ) from e
            uris = await get_client().run_service.get_action_data_u_r_is(
                run_service_pb2.GetActionDataURIsRequest(action_id=action_details.pb2.id)
            )
            if not uris.inputs_uri:
                raise
            return None, common_run_pb2.OffloadedInputData(
                uri=uris.inputs_uri, inputs_hash=_uri_inputs_hash(uris.inputs_uri)
            )
        return common_pb2.Inputs(literals=[common_pb2.NamedLiteral(name=n, value=v) for n, v in literals.items()]), None


def _interface_changes(source: Any, local: Any) -> List[str]:
    """How a local task's TypedInterface differs from the source action's, by input and output."""
    from flyte.types._interface import describe_literal_type

    changes = []
    for side in ("inputs", "outputs"):
        old = {v.key: describe_literal_type(v.value.type) for v in getattr(source, side).variables}
        new = {v.key: describe_literal_type(v.value.type) for v in getattr(local, side).variables}
        changes += [f"{side[:-1]} {k!r} added" for k in new if k not in old]
        changes += [f"{side[:-1]} {k!r} removed" for k in old if k not in new]
        changes += [f"{side[:-1]} {k!r} retyped" for k in old if k in new and old[k] != new[k]]
    return changes


def with_forkcontext(mode: Any = None, **kwargs: Any) -> _ForkRunner:
    """Like `flyte.with_runcontext`, but the returned runner can also `fork(run_name, ...)`.

    **The keyword arguments are `flyte.with_runcontext`'s, one for one.** They are forwarded
    unchanged to the same underlying runner, so anything you can set on a run you can set on
    a fork — `name`, `project`, `domain`, `env_vars`, `labels`, `annotations`, `queue`,
    `service_account`, `interruptible`, `copy_style`, `raw_data_path`, `overwrite_cache`,
    `cache_lookup_scope`, `max_action_concurrency`, `notifications`, `custom_context`,
    `log_level`, `debug`, and the rest. `flyte.with_runcontext`
    is the authoritative reference for what each one does; this function deliberately does not
    restate or restrict the list, so options added to the SDK work here the day they land.

    They are taken as `**kwargs` rather than spelled out, which is what keeps the two in
    lockstep — at the cost of no signature help in an editor. `test_fork.py` asserts every
    `with_runcontext` parameter is still accepted here, so the claim above stays true.

    What to fork — the run name, substitute code, replay actions — belongs to `fork()`, not
    here, exactly as the run itself belongs to `run()` / `rerun()`.

    ```python
    run = with_forkcontext(
        name="fix-1",                     # any with_runcontext option
        env_vars={"LOG_LEVEL": "debug"},
        queue="gpu",
    ).fork("ul56wcvgqrb9vzhzz5l2", task_template=my_task)
    ```

    Args:
        mode: Run mode, as `flyte.with_runcontext`'s first argument. Forking is remote-only,
            so a non-remote mode is rejected by `fork()` at launch.
        kwargs: Any keyword argument `flyte.with_runcontext` accepts, forwarded unchanged.

    Returns:
        a runner that behaves like `with_runcontext`'s, plus `fork()`.
    """
    return _ForkRunner(force_mode=mode, **kwargs)


@syncify
async def fork(
    run_name: str,
    task_template: TaskTemplate | None = None,
    force_rerun_actions: Sequence[str] | None = None,
    allow_missing_source_outputs: bool = False,
    task_action_inputs: Mapping[str, Mapping[str, Any]] | None = None,
    target_action: str | None = None,
    *,
    abort_source: bool = UNSET,
    wait_for: Sequence[str] | None = UNSET,
    wait_timeout: timedelta | None = UNSET,
    **inputs: Any,
) -> Run:
    """Fork run *run_name*, replaying it with new code and/or inputs. Returns a `Run`.

    Its succeeded actions are reused; the ones whose code you edited re-execute, along with
    anything downstream of them. *run_name* may still be running: then the actions it is still
    running run again in the fork (see `fork_plan`). Pass keyword inputs to change the root action's parameters
    (`fork("r1", task_template=fixed, x=2)`); inputs left out keep the source run's values. Use
    `with_forkcontext(...)` to apply run-context overrides (name, env vars, ...).

    Args:
        run_name: Name of the run to fork.
        task_template: Substitute task to run instead of the source run's code.
        force_rerun_actions: Names of actions that must re-execute even though they succeeded
            in the source run. A listed parent re-enqueues its children — list them too to force
            the whole subtree. Unknown names are ignored.
        allow_missing_source_outputs: Proceed when the source run's outputs were cleaned up from
            storage, using its inputs URI directly.
        task_action_inputs: Input overrides for task actions of the source run, keyed by action
            name (`{"<action name>": {"<input>": <value>}}`); see `_ForkRunner.fork`.
        target_action: The task action to apply the code update (*task_template*) to; defaults to
            the root. See `_ForkRunner.fork`.
        abort_source: Abort the source run, if still running, once the fork is created.
        wait_for: Source actions to wait for (to succeed) before forking, so they are reused.
        wait_timeout: Give up waiting after this long (`ForkWaitTimeoutError`).
        inputs: Native keyword inputs to change the root action's parameters; omit an input to
            keep the source run's value.

    Returns:
        the new Run.
    """
    return await _ForkRunner().fork.aio(
        run_name,
        task_template,
        force_rerun_actions,
        allow_missing_source_outputs,
        task_action_inputs=task_action_inputs,
        target_action=target_action,
        abort_source=abort_source,
        wait_for=wait_for,
        wait_timeout=wait_timeout,
        **inputs,
    )


#: How many source actions `fork_plan` lists by default before it stops and marks the plan
#: `truncated`, so planning a large fan-out run stays a bounded number of calls.
PLAN_MAX_ACTIONS = 1000


@syncify
async def fork_plan(
    run_name: str,
    *,
    task_template: TaskTemplate | None = None,
    force_rerun_actions: Sequence[str] | None = None,
    task_action_inputs: Mapping[str, Mapping[str, Any]] | None = None,
    target_action: str | None = None,
    max_actions: int | None = PLAN_MAX_ACTIONS,
    **inputs: Any,
) -> ForkPlan:
    """Roughly what `fork(run_name, ...)` with these arguments would reuse, without forking.

    Built from the source run's action list as it stands now (`ForkPlan.as_of`); for a running
    source it is a snapshot, and actions still in flight may finish before the fork reaches them.
    Nothing is uploaded or submitted. Every argument after *run_name* is keyword-only and named as
    `fork`'s, so a plan's call reads like its fork's. *task_template* and *inputs* are accepted for
    that reason, but they do not change the buckets: which actions a code change or changed inputs
    re-run is decided as the fork runs. `reused` is therefore an upper bound — a code change,
    changed root inputs, or the outputs of overridden actions can make some of those re-run too.

    At most *max_actions* source actions are listed (None for all); past that the plan is
    `truncated`, and an override of an action beyond it is not checked.

    Raises:
        SourceActionNotStartedError: a *task_action_inputs* key (or *target_action*) that a running
            source has not reached yet.
        ValueError: such a key a finished source does not have.
    """
    del task_template, inputs  # see the docstring: they do not change the buckets
    return await _fork_plan(run_name, force_rerun_actions, task_action_inputs, target_action, max_actions=max_actions)


async def _fork_plan(
    run_name: str,
    force_rerun_actions: Sequence[str] | None = None,
    task_action_inputs: Mapping[str, Mapping[str, Any]] | None = None,
    target_action: str | None = None,
    strict: bool = True,
    max_actions: int | None = PLAN_MAX_ACTIONS,
) -> ForkPlan:
    """`fork_plan`, optionally (*strict*=False) tolerating overrides the source has not reached."""
    from flyte.remote import Action, Run

    source = await Run.get.aio(run_name)
    actions: List[Any] = []
    truncated = False
    async for action in Action.listall.aio(for_run_name=run_name):
        if max_actions is not None and len(actions) >= max_actions:
            truncated = True
            break
        actions.append(action)
    return _build_fork_plan(
        run_name,
        _phase_of(source),
        actions,
        force_rerun_actions=force_rerun_actions,
        task_action_inputs=task_action_inputs,
        target_action=target_action,
        # An override beyond the listed actions may well exist; the fork itself checks it.
        strict=strict and not truncated,
        truncated=truncated,
    )


def _phase_of(obj: Any) -> ActionPhase:
    phase = obj.phase
    return phase if isinstance(phase, ActionPhase) else ActionPhase(str(phase).lower())


def _build_fork_plan(
    run_name: str,
    source_phase: ActionPhase,
    actions: Sequence[Any],
    *,
    force_rerun_actions: Sequence[str] | None = None,
    task_action_inputs: Mapping[str, Mapping[str, Any]] | None = None,
    target_action: str | None = None,
    as_of: datetime | None = None,
    strict: bool = True,
    truncated: bool = False,
) -> ForkPlan:
    """Bucket the source run's *actions* (`flyte.remote.Action`s) into a `ForkPlan`.

    With *strict*, an override the source does not have raises, as the fork would. Without it the
    override is listed anyway, and its ancestors are unknown: the case of a fork that waits first,
    by which time the source may have reached it.
    """
    by_name = {a.name: a for a in actions}
    running = not source_phase.is_terminal

    override_inputs: Dict[str, List[str]] = {
        k: list(v) for k, v in (task_action_inputs or {}).items() if k != ROOT_ACTION
    }
    if target_action and target_action != ROOT_ACTION:
        override_inputs.setdefault(target_action, [])
    for name in override_inputs:
        if strict and name not in by_name:
            raise _missing_action_error(run_name, name, "no such action", running)
    overridden = list(override_inputs)

    def parent_of(name: str) -> str:
        action = by_name.get(name)
        return (action.parent_name or "") if action is not None else ""

    implied: Dict[str, None] = {}
    for name in overridden:
        for ancestor in _ancestor_chain(name, parent_of):
            if ancestor != ROOT_ACTION and ancestor not in override_inputs:
                implied.setdefault(ancestor, None)
    # Unknown names are ignored by the fork, so the plan leaves them out too.
    forced = [n for n in dict.fromkeys(force_rerun_actions or ()) if n in by_name and n != ROOT_ACTION]
    for name in forced:
        if name not in override_inputs:
            implied.setdefault(name, None)

    excluded = {ROOT_ACTION, *override_inputs, *implied}
    reused: List[PlannedAction] = []
    in_flight: List[PlannedAction] = []
    rerun: List[PlannedAction] = []
    for action in actions:
        if action.name in excluded:
            continue
        phase = _phase_of(action)
        planned = PlannedAction(
            name=action.name,
            task_name=action.task_name,
            phase=phase,
            started_at=_started_at(action),
        )
        if phase in REUSABLE_PHASES:
            reused.append(planned)
        elif phase.is_terminal:
            rerun.append(planned)
        else:
            in_flight.append(planned)

    return ForkPlan(
        source_run=run_name,
        source_phase=source_phase,
        as_of=as_of or datetime.now(timezone.utc),
        reused=reused,
        in_flight=in_flight,
        overridden=overridden,
        implied_reruns=list(implied),
        rerun=rerun,
        forced_reruns=[n for n in forced if n not in override_inputs],
        override_inputs=override_inputs,
        truncated=truncated,
    )


def _started_at(action: Any) -> Optional[datetime]:
    status = action.pb2.status
    if not status.HasField("start_time"):
        return None
    return status.start_time.ToDatetime().replace(tzinfo=timezone.utc)


async def _wait_for_source_actions(
    run_name: str,
    names: Sequence[str],
    timeout: timedelta | None,
    reporter: _ForkReporter,
) -> None:
    """Poll the source run until every action in *names* succeeded (or was recovered).

    Raises `ForkWaitFailedError` as soon as one ends any other way, `ForkWaitTimeoutError` when
    *timeout* elapses first, and `SourceActionNotStartedError` (or `ValueError` for a finished
    source) for a name the source does not have. A finished source has nothing left to wait for.
    """
    from connectrpc.code import Code
    from connectrpc.errors import ConnectError
    from flyte.remote import Action, Run

    source = await Run.get.aio(run_name)
    if _is_done(source):
        reporter.wait_skipped(run_name, _phase_of(source))
        return

    pending = list(dict.fromkeys(names))
    start = _monotonic()
    deadline = start + timeout.total_seconds() if timeout is not None else None
    for name in pending:
        reporter.waiting(run_name, name)
    while True:
        for name in list(pending):
            try:
                action = await Action.get.aio(run_name=run_name, name=name)
            except ConnectError as e:
                if e.code != Code.NOT_FOUND:
                    raise
                raise SourceActionNotStartedError(
                    f"Action {name!r} hasn't started in running run {run_name}, so it cannot be waited for. "
                    f"It may not exist yet, or not at all; wait for an action the source has reached.",
                    action=name,
                    run=run_name,
                ) from e
            phase = _phase_of(action)
            if phase in REUSABLE_PHASES:
                pending.remove(name)
                reporter.waited(run_name, name, phase, timedelta(seconds=_monotonic() - start))
            elif phase.is_terminal:
                raise ForkWaitFailedError(name, phase, run=run_name)
        if not pending:
            return
        now = _monotonic()
        if deadline is not None and now >= deadline:
            raise ForkWaitTimeoutError(pending, run=run_name, timeout=format_duration(timeout or timedelta()))
        interval = WAIT_POLL_INTERVAL if deadline is None else min(WAIT_POLL_INTERVAL, deadline - now)
        await _sleep(max(interval, 0))


async def _abort_source(run_name: str, new_run: str, reporter: _ForkReporter) -> None:
    """Abort the source run, unless it already finished."""
    from flyte.remote import Run

    source = await Run.get.aio(run_name)
    if _is_done(source):
        reporter.abort_skipped(run_name, _phase_of(source))
        return
    reason = _abort_reason(new_run)
    await source.abort.aio(reason=reason)
    reporter.aborted(run_name, reason)


def live_fork_disabled_message(error: BaseException) -> Optional[str]:
    """The server's message when it refused to fork a still-running source, else None.

    The run service answers FailedPrecondition "recovery source run ... has not finished" when the
    organization has not enabled forking running runs; the SDK re-raises it wrapped, so the cause
    chain is searched.
    """
    from connectrpc.code import Code
    from connectrpc.errors import ConnectError

    seen = set()
    e: Optional[BaseException] = error
    while e is not None and id(e) not in seen:
        seen.add(id(e))
        if isinstance(e, ConnectError) and e.code == Code.FAILED_PRECONDITION and "has not finished" in e.message:
            return e.message
        e = e.__cause__ or e.__context__
    text = str(error)
    if "recovery source run" in text and "has not finished" in text:
        return text
    return None


async def _resolve_action_overrides(
    run_name: str,
    task_action_inputs: Mapping[str, Mapping[str, Any]],
    source_running: bool = False,
    defer_unreached: bool = False,
) -> _ResolvedOverrides:
    """Validate overrides against the source run and convert their values to literals.

    Each key must be a task action of the source run, and every input it sets must be on that
    action's interface. When the source is still running, a key it has not reached yet raises
    `SourceActionNotStartedError` rather than the "does not exist" `ValueError`, or, with
    *defer_unreached*, is listed in `unreached` for the caller to resolve later.
    """
    import asyncio

    from flyte._internal.runtime.convert import convert_from_native_to_inputs
    from flyte.models import NativeInterface
    from flyte.remote._action import ActionDetails
    from flyte.types._interface import guess_interface
    from flyteidl2.task import common_pb2
    from flyteidl2.workflow import run_definition_pb2

    def get(name: str) -> Any:
        return ActionDetails.get.aio(run_name=run_name, name=name)

    # The overridden actions together, then their ancestors one level at a time.
    details: Dict[str, Any] = {}
    unreached: List[str] = []
    names = list(task_action_inputs)
    for name, action in zip(names, await asyncio.gather(*map(get, names), return_exceptions=True)):
        if isinstance(action, BaseException):
            if not _is_not_found(action):
                raise action
            if defer_unreached and source_running:
                unreached.append(name)
                continue
            raise _missing_action_error(run_name, name, action, source_running) from action
        details[name] = action
    names = [n for n in names if n not in unreached]
    level = {details[name].pb2.metadata.parent for name in names}
    while level := level - {"", ROOT_ACTION}:
        missing = sorted(level - set(details))
        details.update(zip(missing, await asyncio.gather(*map(get, missing))))
        level = {details[name].pb2.metadata.parent for name in level}

    resolved = _ResolvedOverrides(unreached=unreached)
    for name in names:
        values = task_action_inputs[name]
        action = details[name]
        meta = action.pb2.metadata
        if meta.action_type != run_definition_pb2.ACTION_TYPE_TASK or not action.pb2.HasField("task"):
            kind = run_definition_pb2.ActionType.Name(meta.action_type).removeprefix("ACTION_TYPE_").lower()
            raise ValueError(f"Action {name!r} is a {kind} action; only task actions accept input overrides.")

        interface = guess_interface(action.pb2.task.task_template.interface)
        unknown = sorted(set(values) - set(interface.inputs))
        if unknown:
            known = ", ".join(interface.inputs) or "<none>"
            raise ValueError(f"Action {name!r} has no input(s) {unknown}. Inputs: {known}.")

        resolved.ancestors[name] = _ancestor_chain(name, lambda n: details[n].pb2.metadata.parent)

        changed = NativeInterface(
            inputs={k: v for k, v in interface.inputs.items() if k in values},
            outputs={},
            _remote_defaults=getattr(interface, "_remote_defaults", None),
        )
        try:
            coerced = {k: await _coerce_json_value(changed.inputs[k][0], v) for k, v in values.items()}
            converted = await convert_from_native_to_inputs(changed, **coerced)
        except (TypeError, ValueError) as e:
            raise ValueError(f"Invalid input override for action {name!r}: {e}") from e
        resolved.inputs[name] = common_pb2.Inputs(literals=list(converted.proto_inputs.literals))

    resolved.warnings = _rename_warnings(resolved.ancestors)
    return resolved


def _rename_warnings(ancestors: Mapping[str, List[str]]) -> List[str]:
    """A warning per overridden action that is also an ancestor of another: overriding it may
    rename the descendant, whose override then does not apply."""
    warnings = []
    for name, chain in ancestors.items():
        for ancestor in chain:
            if ancestor in ancestors:
                warnings.append(
                    f"Overriding {ancestor!r} may rename its descendant {name!r}; the override for {name!r} "
                    f"may not apply."
                )
    return warnings


def _ancestor_chain(name: str, parent_of: Any) -> List[str]:
    """*name*'s ancestors, nearest first, up to and including the root.

    *parent_of* maps an action name to its parent's name (empty or None for the root).
    """
    chain: List[str] = []
    parent = parent_of(name)
    while parent:
        chain.append(parent)
        if parent == ROOT_ACTION:
            break
        parent = parent_of(parent)
    return chain


def _missing_action_error(run_name: str, name: str, cause: Any, source_running: bool) -> ValueError:
    """The error for an action the fork names that the source run does not have (yet)."""
    if source_running:
        return SourceActionNotStartedError(
            f"Action {name!r} hasn't started in running run {run_name}; only actions the source has reached "
            f"can be overridden.",
            action=name,
            run=run_name,
        )
    return ValueError(f"Action {name!r} does not exist in run {run_name!r}: {cause}")


def _is_not_found(error: BaseException) -> bool:
    """Whether a lookup failed because the action does not exist, rather than for any other reason."""
    from connectrpc.code import Code
    from connectrpc.errors import ConnectError

    return isinstance(error, ConnectError) and error.code == Code.NOT_FOUND


def _is_done(run: Any) -> bool:
    """Whether a remote Run / RunDetails has finished. Anything that cannot say counts as finished,
    the conservative answer: nothing is aborted or waited on because of it."""
    done = getattr(run, "done", None)
    if not callable(done):
        return True
    result = done()
    return result if isinstance(result, bool) else True


async def _coerce_json_value(python_type: Any, value: Any) -> Any:
    """Coerce a JSON-form value (the CLI's --task-action-inputs) to an input's Python type.

    The same coercion as `flyte run` JSON inputs (containers, dataclasses, models, and the scalars
    JSON cannot express), except that File and Dir values may also be local paths to upload (a
    Dir's must be flat and non-empty), and DataFrame values must be remote URIs. Native Python
    values (the `fork()` API) pass through unchanged.
    """
    from flyte.types._json_coercion import coerce_json_value

    return await coerce_json_value(value, python_type, string_blob_converter=_remote_blob)


def _remote_blob(value: str, python_type: Any) -> Any:
    """A File, Dir, or DataFrame from a JSON string: a remote URI it refers to as is, or, for a File
    or Dir, a local path it uploads.

    A local path becomes `File.from_local` / `Dir.from_local`, which defers the upload to literal
    conversion and then uploads through the data proxy of the project's data plane (a signed-URL
    `CreateUploadLocation`, as `flyte run` does), so the contents never pass through the control
    plane.
    """
    from pathlib import Path

    from flyte.io import DataFrame, Dir, File
    from flyte.storage import is_remote
    from flyte.types._json_coercion import unwrap_optional_type

    tp = unwrap_optional_type(python_type)
    tp = get_origin(tp) or tp
    for cls in (File, Dir, DataFrame):
        if not (isinstance(tp, type) and issubclass(tp, cls)):
            continue
        if is_remote(value):
            return cls.from_existing_remote(value)
        if cls is DataFrame:
            raise ValueError(f"{value!r} is not a remote URI; a DataFrame input takes the remote URI of its data.")
        path = Path(value.removeprefix("file://")).expanduser()
        if cls is File and path.is_file():
            return File.from_local_sync(str(path))
        if cls is Dir and path.is_dir():
            _check_uploadable_dir(path)
            return Dir.from_local_sync(str(path))
        kind = "file" if cls is File else "directory"
        raise ValueError(f"{value!r} is neither a remote URI nor a local {kind}.")
    return value


def _check_uploadable_dir(path: Any) -> None:
    """Reject a local directory the upload cannot carry as is.

    The upload names each object after its file name under one prefix, so nested files would
    collide and lose their paths, and an empty directory uploads nothing.
    """
    entries = list(path.iterdir())
    if not entries:
        raise ValueError(f"Local directory {str(path)!r} is empty; there is nothing to upload.")
    nested = sorted(p.name for p in entries if p.is_dir())
    if nested:
        raise ValueError(
            f"Local directory {str(path)!r} has subdirectories {nested}, which the upload would flatten. "
            f"Upload it yourself and pass its remote URI instead."
        )


async def _upload_overrides(
    inputs: Mapping[str, Any],
    code_bundles: Mapping[str, Any] | None = None,
    ancestor_actions: Sequence[str] = (),
) -> str:
    """Upload each action's override inputs, then the ActionOverridesData that references them
    by path, names any replacement code bundle and lists the ancestors to run without a cache key,
    and return the overrides file's remote URI. An action with no input to change (it only has new
    code) gets no inputs file.

    Every upload goes through the data proxy's signed URLs, straight to the data plane: only the
    overrides file's URI travels, in the root inputs' context.
    """
    import asyncio
    import tempfile
    from pathlib import Path

    from flyte.remote._data import upload_file
    from flyteidl2.task import common_pb2

    with tempfile.TemporaryDirectory() as d:

        async def upload(filename: str, message: Any) -> str:
            path = Path(d) / filename
            path.write_bytes(message.SerializeToString(deterministic=True))
            _, uri = await upload_file.aio(path)
            return uri

        names = [n for n, message in inputs.items() if message.literals]
        uris = await asyncio.gather(*(upload(f"inputs-{i}.pb", inputs[n]) for i, n in enumerate(names)))
        data = common_pb2.ActionOverridesData()
        for name, uri in zip(names, uris):
            data.input_uris[name] = uri
        for name, bundle in (code_bundles or {}).items():
            data.code_bundles[name].CopyFrom(bundle)
        data.ancestor_actions.extend(ancestor_actions)
        return await upload("action_overrides.pb", data)
