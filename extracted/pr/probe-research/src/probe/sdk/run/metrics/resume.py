"""ResumeGuardMixin, Run's methods: after a reopen, drop writes at or below where the first execution
got to, key by key, and keep the resume event's counts."""

from __future__ import annotations

from ....foundation.safe_warn import safe_warn as _diagnostics
from ....generated.metric_vocabulary import is_hardware_kind
from ....generated.timeline_event_kinds import TimelineEventType
from ... import errors
from ..context import context as unit_context
from ..losses import LossKind


class ResumeGuardMixin:
    """Part of Run: its methods run with `self` the Run; compose() folds them into Run."""

    @property
    def _resume_drops(self) -> int:
        """Calls dropped below the resume point."""
        return self._resume_drop_mark.get()

    def arm_resume_guard(
        self, last_step: int, *, key_floors: dict[tuple[str, str], int] | None = None
    ) -> None:
        """Called on attach after a reopen: refuse explicit steps the first
        execution already wrote, and start auto-steps above them — a resumed
        process must continue the curve, never re-log it.

        ``key_floors`` (#364, D18): ``(kind, key) -> the last step the server
        holds for that key``. A key is refused only at or below its OWN floor,
        so an eval key that lagged training keeps its later steps; a key the
        first execution never logged has no floor. None (the catalog could not
        be read) keeps the one floor, ``last_step``, for every key."""
        self._resume_from_step = last_step
        self._resume_key_floors = key_floors
        self._auto_step_floor = last_step + 1

    def is_resumed_step(self, step: int | None) -> bool:
        """Whether a sample ``step`` is at or below the resume point: the first execution already sent its
        samples, so a relaunch from an older checkpoint must not send them (or seal the step) again (C-4)."""
        resume = self._resume_from_step
        return resume is not None and isinstance(step, int) and not isinstance(step, bool) and step <= resume

    def is_resumed_sample(self, sample, step: int | None) -> bool:
        """`is_resumed_step` for one sample part (its seal step: ``step``, else its consumed or scheduled step),
        and every later part of a sample this dropped (its end, its score). Each drop is counted on `losses`."""
        if self._resume_from_step is None:
            return False
        from ..samples.wire import get_default_seal_step, to_plain

        part = to_plain(sample) if not isinstance(sample, dict) else sample
        key = part.get("key")
        if step is None:  # as `PartPreparer` picks it
            step = part["seal_step"] if part.get("seal_step") is not None else get_default_seal_step(part)
        if not (key in self._resumed_sample_keys or self.is_resumed_step(step)):
            return False
        if key is not None:
            self._resumed_sample_keys.add(key)
        self.losses.add(LossKind.SAMPLES, detail=f"sent again at or below the resume point (step "
                        f"{self._resume_from_step}): the first execution already sent that step")
        return True

    def _keep_above_key_floors(
        self, kind: str, step: int, numeric: dict, other: dict, *, is_strict: bool | None
    ) -> tuple[dict, dict, bool]:
        """Per-key guard (#364): drop the keys the first execution already
        logged at ``step`` or later. Returns ``(numeric, other, dropped)``.

        Step attributes (``other``) form one step record the server replaces
        whole, so they keep the run's one floor: writing them would wipe the
        first execution's record at that step."""
        floors = self._resume_key_floors or {}
        stale = [
            key for key in numeric
            if (floor := floors.get((kind, key))) is not None and step <= floor
        ]
        record_stale = bool(other) and step <= (self._resume_from_step or 0)
        if not stale and not record_stale:
            return numeric, other, False
        names = stale + (sorted(other) if record_stale else [])
        floor = max([floors[(kind, key)] for key in stale] or [self._resume_from_step or 0])
        self._drop_below_resume(step, strict=is_strict, keys=names, floor=floor)
        kept = {key: value for key, value in numeric.items() if key not in stale}
        return kept, ({} if record_stale else other), True

    def _resume_exits(self, step: int) -> tuple[str, str, str]:
        """(overwrite, start over, keep both): what each intent does from HERE.

        A job that rejoined its run through ``PROBE_RUN_ID`` cannot use
        ``on_conflict`` (`probe.init()` joining a run takes none, and ignores
        ``"supersede"``), and `probe run start --rewind-to-step` is deprecated
        (#1551) and refuses a run with no external id. So its exits are the
        ones that work there (#2044 review)."""
        if not self._resume_via_attach:
            return (
                f"relaunch with on_conflict=probe.Rewind(step={step})",
                'on_conflict="supersede" (a fresh retry run)',
                "client.fork_run(...) from the checkpoint step",
            )
        ref = self._data.get("slug") or self.id
        # `probe exec` files a new run in the ACTIVE project unless told: the
        # retry belongs beside the run it retries (#2044 verify).
        project = f" --project id:{self.project_id}" if self.project_id else ""
        external = self._data.get("external_id")
        overwrite = (
            f"relaunch the job WITHOUT PROBE_RUN_ID, with probe.init(external_id={external!r}, "
            f"on_conflict=probe.Rewind(step={step}))"
            if external
            else "not possible for this run (it has no external id, and a rewind needs one)"
        )
        return (
            overwrite,
            f"a new run: `probe exec{project} --parent {ref} --relation retry --name \"<title>\" -- <command>`",
            f"`probe run fork {ref} --step {step} --name \"<title>\"` (or client.fork_run(...)), then run the job "
            "under the fork",
        )

    def _drop_below_resume(
        self, step, *, strict: bool | None, keys: list[str] | None = None, floor: int | None = None
    ) -> None:
        """A write at or below the resume point: dropped, with one warning (D6).
        ``keys`` names what the per-key guard dropped (``floor``: the highest
        of their last steps); None means the whole call.

        The first execution already wrote these steps. A relaunch that restarted
        from an OLDER checkpoint re-logs them, and appending would splice two
        executions into one curve; raising (what this did) killed the relaunch
        at its first step instead. W&B drops the call and warns once; so does
        this. Nothing is sent or queued. ``strict`` still raises: a caller who
        asked for loud failure gets it.

        Counted in a keyed `diagnostic` event (`resume_guard`), not in run
        metadata, which a PATCH replaces whole. The event is written on the 1st,
        10th, 100th... drop and when logging climbs past the resume point, so
        its counts stay current in O(log n) writes."""
        resume_point = self._resume_from_step if floor is None else floor
        overwrite, start_over, keep_both = self._resume_exits(step)
        named = f" for {', '.join(keys[:5])}{' …' if len(keys) > 5 else ''}" if keys else ""
        if strict or (strict is None and not self._client.fail_open):
            raise errors.ValidationError(
                f"step {step} <= resume point {resume_point}{named} on a "
                "resumed run — the first execution already wrote this step. "
                "Three exits, by intent: restarted from an EARLIER checkpoint "
                f"and want the old range overwritten -> {overwrite}; "
                f"repeating from scratch -> {start_over}; "
                f"keeping both curves -> {keep_both}."
            )
        # NOT counted on client.dropped_writes: that counts writes the OUTBOX
        # lost, and finish() reports any rise as data loss (#2014). A resume
        # drop is the design working; the run's own `_resume_drops` counts it.
        with self._resume_lock:
            drops = self._resume_drop_mark.take_next(lambda count: count + 1)
            if drops == 1:
                self._resume_first_dropped = step
                self._resume_first_drop_at = _now()
            self._resume_last_dropped = step
        if drops == 1 and keys:
            _diagnostics.warn(
                f"probe: step {step} is at or below this resumed run's resume point "
                f"({resume_point}){named}: the first execution already logged that "
                "there, so those values are DROPPED, not sent, and so is every later "
                "write of a key at or below the last step the first execution logged "
                "for it. Keys it had not reached (an eval that lagged training) are "
                f"kept. To overwrite that range instead: {overwrite}; to keep both "
                f"curves: {keep_both}."
            )
        elif drops == 1:
            _diagnostics.warn(
                f"probe: step {step} is at or below this resumed run's resume point "
                f"({resume_point}): the first execution already logged it, so this call "
                f"and every later one at or below step {resume_point} is DROPPED, not "
                f"sent. Logging continues above step {resume_point}. To overwrite that "
                f"range instead: {overwrite}; to keep both curves: {keep_both}."
            )
        if 10 ** (len(str(drops)) - 1) == drops:  # 1, 10, 100, ...
            self._write_resume_event()
        return None

    def _note_resumed(self, step: int) -> None:
        """The first write past the resume point after drops: one line, and the
        event's final counts."""
        with self._resume_lock:
            if self._resume_announced or step <= (self._resume_from_step or 0):
                return
            self._resume_announced = True
            self._resume_resumed_at = step
            drops = self._resume_drops
        _diagnostics.warn(
            f"probe: logging resumed at step {step} after dropping {drops} call(s) at "
            f"or below resume point {self._resume_from_step}."
        )
        self._write_resume_event()

    def _write_resume_event(self, *, closing: bool = False) -> None:
        """Upsert the keyed counter event. Never raises, never holds the close.

        One event per RANK (ranks resuming together would otherwise overwrite
        each other's counts), never under the caller's open event or unit: it
        belongs to the run, and the server sets an event's coordinate once."""
        rank = _global_rank()
        with self._resume_lock:
            # One consistent snapshot: log() on another thread may be adding a
            # drop while this writes (#2044 review).
            resumed = self._resume_resumed_at
            drops = self._resume_drops
            first_dropped = self._resume_first_dropped
            last_dropped = self._resume_last_dropped
            first_drop_at = self._resume_first_drop_at
        done = closing or resumed is not None
        try:
            with unit_context.detached():
                self.timeline_event(
                    TimelineEventType.DIAGNOSTIC,
                    external_key="resume_guard" if rank is None else f"resume_guard/rank-{rank}",
                    name="resume_guard",
                    parent_event_id=None,
                    status="completed" if done else "running",
                    started_at=first_drop_at,
                    ended_at=_now() if done else None,
                    attributes={
                        "resume_point": self._resume_from_step,
                        "dropped_calls": drops,
                        "first_dropped_step": first_dropped,
                        "last_dropped_step": last_dropped,
                        "resumed_at_step": resumed,
                        **({"rank": rank} if rank is not None else {}),
                    },
                    strict=False,
                    blocking=False,
                )
        except Exception:  # noqa: BLE001 -- a counter must never break a log() call
            pass

    def _close_resume_event(self) -> None:
        """At finish, whenever there were drops: the final counts and a closed
        status. The event is written only on the 1st, 10th, 100th... drop and
        on the resume, so a run that finishes inside its dropped range left it
        `running`, often with a stale count. Always written (one keyed,
        non-blocking upsert) rather than only when "something is missing": that
        bookkeeping raced with log() on other threads (#2044 review)."""
        with self._resume_lock:
            drops = self._resume_drops
        if drops:
            self._write_resume_event(closing=True)
def read_key_floors(client, run_id: str) -> dict[tuple[str, str], int] | None:
    """``(kind, key) -> last step`` from the run's series catalog (#364), the
    highest over a key's dimension variants. Hardware is left out: its steps
    are minutes since the epoch, and the guard never applies to it. None when
    the catalog cannot be read: the caller keeps one floor for every key."""
    try:
        rows = client.run_series(run_id)
    except Exception:  # noqa: BLE001 -- a resume must never fail on a read
        return None
    floors: dict[tuple[str, str], int] = {}
    for row in rows or []:
        kind, key, last = row.get("kind") or "model", row.get("key"), row.get("last_step_index")
        if is_hardware_kind(kind) or not isinstance(key, str) or not isinstance(last, int):
            continue
        floors[(kind, key)] = max(last, floors.get((kind, key), last))
    return floors


from probe.sdk.run.launch.host_claims import _global_rank  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.run.metrics.values import _now  # noqa: E402 -- pieces need each other; the front door loads this one first
