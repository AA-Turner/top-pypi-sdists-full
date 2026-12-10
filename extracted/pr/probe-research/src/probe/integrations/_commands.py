"""The integrations take a run's built-in commands for the script (agentic W&B C.1): HF Trainer and Lightning
register checkpoint, config, stop, pause and resume on rank 0's run (so its beat declares them), and at a step every
rank reaches hand rank 0's claimed commands to every rank (`RankChannel`), so a collective save or an LR change
happens on every rank at the same step, and a pause holds every rank there (D23). Rank 0 answers. A kind the script registered itself (`run.on(TrainerCommand.EVAL_NOW, fn)`)
runs on rank 0 at the same point. A config's learning rate is set through the integration's `LrSetter`, on every
rank or on none (`apply_config`). Why: sdk/run/commands/DESIGN.md "Every rank"."""

from __future__ import annotations

import math
import os
from collections.abc import Callable, Iterable
from typing import Any, Protocol

from probe.sdk.guard import Guard
from probe.sdk.run.commands.pause import do_commands, restart_progress, run_commands
from probe.sdk.run.commands.ranks import RankChannel, get_world

#: The run kinds an integration does itself.
BUILT_IN = ("checkpoint", "config", "stop", "pause", "resume")
#: The config keys an integration applies: the optimizer's learning rate (`learning_rate` is HF's name for it).
LR_KEYS = ("lr", "learning_rate")


#: Rank 0's own Probe calls between the ranks' meetings (take, answer, refuse, declare): a failure warns and is counted,
#: and rank 0 still meets the others at the next gather or hold. Never raised, PROBE_STRICT=1 too: a rank that raised
#: before a meeting would leave every other rank waiting in it, which no hook guard outside can undo.
RANK_ZERO_GUARD = Guard("commands", subject="Probe's run commands")
#: How many ranks a refusal names before it says "and N more".
_NAMED_RANKS = 4
#: How much of a rank's error a refusal carries.
_ERROR_CHARS = 300


def _refuse_outside_step_end(*_args: Any) -> None:
    raise RuntimeError("the integration takes this command at its step end, on every rank")


class LrSetter(Protocol):
    """How one rank's learning rate is read and set: the integration's optimizers and schedulers (`OptimizerLrSetter`),
    or Megatron's scheduler (`integrations/miles/training/learning_rate.py`)."""

    def get_rate(self) -> float | None:
        """The base rate this rank trains at now (the schedule's peak, not this step's value); None when unknown."""

    def check_rate(self, lr: float) -> str | None:
        """Why this rank cannot take ``lr``, or None. Changes nothing."""

    def set_rate(self, lr: float) -> None:
        """Make ``lr`` this rank's base rate, so the schedule goes on from it. Notes what it changes first."""

    def restore_rate(self) -> None:
        """Put back exactly what the last `set_rate` changed (each group's own rate); nothing when none ran."""

    def read_rate(self) -> float | None:
        """The base rate every part of this rank trains at now; None when its parts disagree."""


class OptimizerLrSetter:
    """Torch optimizers and LambdaLR-shaped schedulers (HF's, Lightning's usual): `set_learning_rate`."""

    def __init__(self, optimizers: Iterable[Any], schedulers: Iterable[Any]) -> None:
        self.optimizers, self.schedulers = list(optimizers), list(schedulers)
        self._saved: list[tuple[Any, str, Any]] | None = None

    def get_rate(self) -> float | None:
        rates = self._get_rates()
        return rates[0] if rates else None

    def check_rate(self, lr: float) -> str | None:
        return None if self._get_rates() else "this rank has no optimizer learning rate to set"

    def set_rate(self, lr: float) -> None:
        groups = [group for optimizer in self.optimizers for group in getattr(optimizer, "param_groups", [])]
        saved: list[tuple[Any, str, Any]] = [(group, key, group[key]) for group in groups
                                             for key in ("lr", "initial_lr") if key in group]  # fmt: skip
        saved += [(scheduler, "base_lrs", list(scheduler.base_lrs)) for scheduler in self.schedulers
                  if hasattr(scheduler, "base_lrs")]  # fmt: skip
        self._saved = saved
        set_learning_rate(lr, self.optimizers, self.schedulers)

    def restore_rate(self) -> None:
        for owner, key, value in self._saved or []:
            if isinstance(owner, dict):
                owner[key] = value
            else:
                setattr(owner, key, value)

    def read_rate(self) -> float | None:
        rates = set(self._get_rates())
        return rates.pop() if len(rates) == 1 else None

    def _get_rates(self) -> list[float]:
        """Each scheduler's bases when there is one (a group's `lr` is this step's value), else each group's `lr`."""
        bases = [float(lr) for scheduler in self.schedulers for lr in getattr(scheduler, "base_lrs", None) or []]
        if bases:
            return bases
        return [float(group["lr"]) for optimizer in self.optimizers for group in getattr(optimizer, "param_groups", [])
                if "lr" in group]  # fmt: skip


class TrainerCommands:
    """One integration's commands, on every rank. `run` is rank 0's handle (None elsewhere). ``channel`` sets how
    often the ranks meet (`RankChannel`: every 20 steps by default)."""

    def __init__(self, channel: RankChannel | None = None) -> None:
        self.channel = channel or RankChannel()
        #: Checkpoints asked for, answered once the framework saved (rank 0).
        self.pending_saves: list[dict] = []
        #: A pause was answered at a step end and holds at `hold`, once the step's metrics were sent.
        self.is_hold_due = False
        #: The run that pause was answered on (rank 0): the run reads paused until the job holds and resumes.
        self._paused_run_id: str | None = None

    def begin(self, run: Any, kinds: Iterable[str] | None = None) -> None:
        """At train begin, on every rank: say this rank takes commands; on rank 0, declare ``kinds`` (`register_kinds`)."""
        self.channel.announce()
        if self.is_hold_due:
            self.is_hold_due = self._should_keep_hold(run)
        self.register_kinds(run, kinds)

    def register_kinds(self, run: Any, kinds: Iterable[str] | None = None) -> None:
        """On rank 0: declare ``kinds`` (every built-in run kind when None), all on one beat (one at a time put a beat
        saying only `checkpoint` on the wire, and it could land last)."""
        if run is None or not hasattr(run, "_add_handlers"):
            return
        from probe.sdk.run.commands.commands import RUN_KINDS

        chosen = [kind.value for kind in RUN_KINDS] if kinds is None else list(kinds)
        RANK_ZERO_GUARD.call("the commands it takes", _send_kinds, run, chosen)

    def take(self, run: Any, step: int) -> list[dict]:
        """At a step every rank reaches: the commands to act on here (rank 0's, handed to every rank)."""
        if not self.channel.is_handoff(step):
            return []
        mine = RANK_ZERO_GUARD.call("the run's commands", run._take_due_commands) if self._is_claimer(run) else None
        return self._exchange(run, mine or [])

    def run(self, run: Any, step: int, apply: Callable[[dict], None]) -> None:
        """At a step every rank reaches: do and answer this step's commands with `apply` now (a pause reads paused at
        once); a pause among them holds every rank at `hold`, which the integration calls once the step's metrics
        are sent (D23)."""
        self.is_hold_due = do_commands(self.take(run, step), apply=apply, answer=self._make_answer(run),
                                       is_paused=self.is_hold_due)  # fmt: skip
        if self.is_hold_due and self._is_claimer(run):
            self._paused_run_id = str(run.id)

    def hold(self, run: Any, apply: Callable[[dict], None]) -> None:
        """Every rank, once the step's metrics were sent: a pause `run` answered holds here until a resume or a stop,
        the ranks meeting every `HOLD_POLL_SECONDS` to take what was asked since (a no-op without one)."""
        if self.is_hold_due:
            self._hold_now(run, [], apply, self._make_answer(run))

    def _hold_now(self, run: Any, commands: list[dict], apply: Callable[[dict], None], answer: Callable) -> None:
        is_paused, self.is_hold_due = self.is_hold_due, False
        if run_commands(commands, take=lambda timeout: self._take_held(run, timeout), apply=apply, answer=answer,
                        is_paused=is_paused):  # fmt: skip
            restart_progress(run)

    def _should_keep_hold(self, run: Any) -> bool:
        """At a train() after one that ended between a pause's answer and its hold (it raised): the run still reads
        paused, so this train() holds at its start when it writes that run; a new run drops it. Rank 0 knows which;
        every rank is told, so all hold or none."""
        is_same_run = self._is_claimer(run) and str(run.id) == self._paused_run_id
        kept, _reason = self.channel.exchange([{"kind": "pause"}] if is_same_run else [])
        return bool(kept)

    def _make_answer(self, run: Any) -> Callable[[dict, "str | None"], None]:
        return lambda command, reason: self.answer(run, command, reason=reason)

    def _take_held(self, run: Any, timeout: float) -> list[dict]:
        """While held: rank 0's asks once one arrives or `timeout` passed, handed to every rank."""
        mine = RANK_ZERO_GUARD.call("the run's commands", run._wait_for_due, timeout) if self._is_claimer(run) else None
        return self._exchange(run, mine or [])

    def _is_claimer(self, run: Any) -> bool:
        return run is not None and get_world()[0] == 0 and hasattr(run, "_commands")

    def _exchange(self, run: Any, mine: list[dict]) -> list[dict]:
        commands, refused = self.channel.exchange(mine)
        if refused and mine:
            RANK_ZERO_GUARD.call("a command's refusal", run._refuse_commands, mine, refused)
        return commands

    def answer(self, run: Any, command: dict, *, result: dict | None = None, reason: str | None = None) -> None:
        """Rank 0's answer: `done` with `result`, or `refused` with `reason`."""
        if run is not None:
            RANK_ZERO_GUARD.call("a command's answer", run._send_answer, command, "refused" if reason else "done",
                                 reason, result or {})

    def run_declared(self, run: Any, command: dict) -> None:
        """A kind the script registered itself: its handler, on rank 0."""
        if run is not None:
            RANK_ZERO_GUARD.call("a command the script declared", run._answer_command, command)

    def apply_config(self, run: Any, command: dict, setter: LrSetter) -> float | None:
        """Every rank, with the same command: set the asked learning rate through ``setter``, on every rank or on none
        (Codex O1). Every rank checks it first; after setting, every rank's rate is read back, and when one differs
        every rank puts its old rate back. Rank 0 answers (`previous` is its old rate) and records the rate on
        `run.config`. The rate applied, or None. Every local step is guarded, so every rank reaches each gather."""
        values = dict((command.get("args") or {}).get("values") or {})
        lr_key = next((key for key in LR_KEYS if key in values), None)
        if lr_key is None:
            self.answer(run, command, reason=f"this integration applies {' or '.join(LR_KEYS)}; register "
                                             "run.on(CommandKind.CONFIG, ...) for the others")  # fmt: skip
            return None
        lr = _to_rate(values[lr_key])
        if lr is None:
            self.answer(run, command, reason=f"{lr_key} must be a number 0 or above, not {values[lr_key]!r}")
            return None
        refusals = self.channel.gather(_call(lambda: setter.check_rate(lr)))
        if any(refusals):
            self.answer(run, command, reason=_describe_refusals(refusals))
            return None
        previous = _call(setter.get_rate, should_return_error=False)
        failed = _call(lambda: setter.set_rate(lr))
        try:
            rates = self.channel.gather(None if failed else _call(setter.read_rate, should_return_error=False))
        except BaseException:
            _call(lambda: setter.restore_rate())  # the ranks cannot agree any more: this one at least trains as before
            raise
        off = [rank for rank, rate in enumerate(rates) if rate != lr]
        if off:
            _call(lambda: setter.restore_rate())
            self.answer(run, command, reason=f"{_list_ranks(off)} did not take {lr_key} {lr!r} (read back "
                                             f"{[rates[rank] for rank in off[:_NAMED_RANKS]]}), so every rank went "
                                             "back to its old rate")  # fmt: skip
            return None
        if run is not None:
            # Asked for by a person: a change, never a surprise to warn about. The rate as applied, not as typed.
            _call(lambda: run.update_config({lr_key: lr}, allow_val_change=True))
        result: dict[str, Any] = {"applied": [lr_key], "not_applied": sorted(set(values) - {lr_key})}
        if previous is not None:
            result["previous"] = {lr_key: previous}
        self.answer(run, command, result=result)
        return lr

    @property
    def save_command_id(self) -> str | None:
        """The checkpoint command the next save answers (the first, when two were asked at one step): its artifact
        carries it as `meta.command_id`."""
        return str(self.pending_saves[0]["id"]) if self.pending_saves else None

    def answer_saves(self, run: Any, path: str | None, step: int, artifact_id: str | None = None) -> None:
        """Rank 0, once the framework saved and the save was recorded: answer the checkpoints asked for with the
        checkpoint's artifact id (none when it was not recorded, or its row is still queued), its step and path."""
        for command in self.pending_saves:
            self.answer(run, command, result=get_save_result(step, path, artifact_id))
        self.pending_saves.clear()


def get_save_result(step: int, path: str | None, artifact_id: str | None) -> dict[str, Any]:
    """A commanded checkpoint's answer: its artifact id (agentic W&B C.1), and the step and path it was saved at."""
    result: dict[str, Any] = {"step": step}
    if path:
        result["path"] = os.path.abspath(path)
    if artifact_id:
        result["artifact_id"] = artifact_id
    return result


def apply_resume_overrides(run: Any, optimizers: Iterable[Any], schedulers: Iterable[Any]) -> dict[str, Any]:
    """After the framework loaded the checkpoint (its optimizer state brings the old learning rate back): set the
    learning rate `probe run resume --config` asked for on this rank's optimizers and schedulers; rank 0 records it
    as applied (`confirm_resume_overrides`). Other keys stay asked for the script to apply. What was applied."""
    from probe.sdk.run.resume.resume import read_resume_env

    _checkpoint, overrides = read_resume_env()
    lr_key = next((key for key in LR_KEYS if key in overrides), None)
    if lr_key is None:
        return {}
    set_learning_rate(float(overrides[lr_key]), optimizers, schedulers)
    applied = {lr_key: overrides[lr_key]}
    if run is not None and hasattr(run, "confirm_resume_overrides"):
        RANK_ZERO_GUARD.call("the resume's learning rate", run.confirm_resume_overrides, applied)
    return applied


def _send_kinds(run: Any, kinds: list[str]) -> None:
    run._add_handlers(dict.fromkeys(kinds, _refuse_outside_step_end), should_replace=False)
    run._commands.is_shared = True


def _to_rate(value: Any) -> float | None:
    """A config value as a learning rate: a finite number 0 or above (a bool is not one), else None."""
    if isinstance(value, bool):
        return None
    try:
        rate = float(value)
    except (TypeError, ValueError, OverflowError):  # OverflowError: a JSON integer past a float's range
        return None
    return rate if math.isfinite(rate) and rate >= 0 else None


def _call(function: Callable[[], Any], *, should_return_error: bool = True) -> Any:
    """``function()``; an error comes back as its text (cut to `_ERROR_CHARS`, it goes into a refusal) or None, never
    raised: a rank that raised before a gather would leave every other rank waiting in it."""
    try:
        return function()
    except Exception as exc:  # noqa: BLE001 -- see the docstring
        return f"{type(exc).__name__}: {exc}"[:_ERROR_CHARS] if should_return_error else None


def _list_ranks(ranks: list[int]) -> str:
    named = ", ".join(str(rank) for rank in ranks[:_NAMED_RANKS])
    more = f" and {len(ranks) - _NAMED_RANKS} more" if len(ranks) > _NAMED_RANKS else ""
    return f"rank{'s' if len(ranks) > 1 else ''} {named}{more}"


def _describe_refusals(refusals: list[str | None]) -> str:
    """Why some ranks cannot take a rate, each reason once with the ranks that gave it."""
    by_reason: dict[str, list[int]] = {}
    for rank, reason in enumerate(refusals):
        if reason:
            by_reason.setdefault(str(reason), []).append(rank)
    if len(refusals) == 1:
        return next(iter(by_reason))
    return "; ".join(f"{_list_ranks(ranks)}: {reason}" for reason, ranks in by_reason.items())


def set_learning_rate(lr: float, optimizers: Iterable[Any], schedulers: Iterable[Any]) -> None:
    """Every param group's `lr` (and `initial_lr`), and each scheduler's `base_lrs`: a LambdaLR-shaped schedule
    (HF's, Lightning's usual) then multiplies the new base."""
    for optimizer in optimizers:
        for group in getattr(optimizer, "param_groups", []):
            group["lr"] = lr
            if "initial_lr" in group:
                group["initial_lr"] = lr
    for scheduler in schedulers:
        if hasattr(scheduler, "base_lrs"):
            scheduler.base_lrs = [lr for _ in scheduler.base_lrs]


__all__ = ["BUILT_IN", "LR_KEYS", "LrSetter", "OptimizerLrSetter", "TrainerCommands", "apply_resume_overrides",
           "get_save_result", "set_learning_rate"]
