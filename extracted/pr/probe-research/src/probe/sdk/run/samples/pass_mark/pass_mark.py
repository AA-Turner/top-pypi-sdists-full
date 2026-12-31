"""PassMarkMixin, RunSamples' part: the reward a rollout passes at (code's or `PROBE_PASS_MARK`), sent once a run, and
each part's own `passed` check."""

from __future__ import annotations

from .....foundation.safe_warn import safe_warn as _diagnostics
from .....generated.samples.result import to_verdict
from ..wire import PASS_MARK_ENV, read_env_pass_mark, to_wire_plan


class PassMarkMixin:
    """Part of RunSamples: its methods run with `self` the RunSamples, whose `__init__` holds the marks' state."""

    def get_code_pass_mark(self) -> float | None:
        """The pass mark this process's code sent (`plan(reward_max=)`, any producer of the run), else None."""
        return self._root._code_mark

    def _add_pass_mark(self, plan: dict) -> None:
        """Until a mark went out, a plan with no code `reward_max` carries `PROBE_PASS_MARK` as `default_reward_max`,
        which only fills a run with no mark (D22): a worker's env never replaces a code mark. Latched by the caller."""
        root = self._root
        if plan.get("reward_max") is not None:
            return
        if root._is_code_mark_due:
            plan["reward_max"] = root._code_mark  # a code mark whose write was lost goes again, never the env's
        elif (not root._has_pass_mark and plan.get("default_reward_max") is None
              and (mark := self._read_pass_mark()) is not None):
            plan["default_reward_max"] = mark

    def _send_pass_mark(self, is_unjudged: bool) -> None:
        """A lost code mark goes again (after any write); unjudged rewards (``is_unjudged``) get the env's mark when
        no plan carried one, else one warning per run (D17) unless a task carries its own mark. Never guessed."""
        root = self._root
        if not root._is_code_mark_due and (root._has_pass_mark or not is_unjudged):
            return
        with root._mark_lock:
            self._send_owed_mark(is_unjudged)

    def _send_owed_mark(self, is_unjudged: bool) -> None:
        """`_send_pass_mark` under the mark lock, which a newer `plan()` mark waits on."""
        root = self._root
        if root._is_code_mark_due:
            if self._write_op({}, plan=to_wire_plan({"reward_max": root._code_mark})):
                root._is_code_mark_due, root._has_pass_mark = False, True
            return
        if root._has_pass_mark or not is_unjudged:
            return
        mark = self._read_pass_mark()
        if mark is not None:
            if self._write_op({}, plan=to_wire_plan({"default_reward_max": mark})):
                root._has_pass_mark = True
            return
        if root._has_task_mark:
            return
        self._warn_pass_mark(
            f"probe: rewards went out with no pass mark and no `passed` check, so these rollouts read 'No pass/fail'. "
            f"Set {PASS_MARK_ENV}=<mark> (the reward a rollout passes at) in the job's environment, or send each "
            f"rollout's own check as `passed`. Training continues."
        )

    def _read_pass_mark(self) -> float | None:
        """`PROBE_PASS_MARK`; a value that is not a finite number is left out with the one warning (never echoed)."""
        mark, is_bad = read_env_pass_mark()
        if is_bad:
            self._warn_pass_mark(f"probe: {PASS_MARK_ENV} is set but is not a finite number, so it was left out and "
                                 f"rollouts with no `passed` check read 'No pass/fail'. Training continues.")
        return mark

    def _check_verdict(self, part: dict) -> None:
        """A part's `passed` is the grader's own check only as a real bool (a numpy bool too, made a bool): anything
        else is left out, never coerced (`1.0` is a score, not a check), with one warning per process."""
        if part.get("passed") is None:  # no check (a mapper's None too): nothing to say
            part.pop("passed", None)
            return
        verdict = to_verdict(part["passed"])
        if verdict is not None:
            part["passed"] = verdict
            return
        del part["passed"]
        root = self._root
        with root._lock:
            if "passed not bool" in root._warned:
                return
            root._warned.add("passed not bool")
        _diagnostics.warn("probe: a sample's `passed` was not a bool, so it was left out (only True or False is a "
                          "check; a number is a score). Later ones are not shown. Training continues.")

    def _warn_pass_mark(self, message: str) -> None:
        """The run's one pass-mark warning; never under a view's `_lock` (`log()` holds it while samples `plan()`)."""
        root = self._root
        with root._warn_lock:
            if "pass mark" in root._warned:
                return
            root._warned.add("pass mark")
        _diagnostics.warn(message)
