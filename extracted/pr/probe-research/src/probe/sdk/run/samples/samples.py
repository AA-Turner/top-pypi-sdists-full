"""`run.samples`: one producer's RL samples on a run (log, score, seal, commit, plan, weights, in-flight attempts, compute
phases), journaled to the outbox and sent as `/samples/batch`; per-sample metrics as `/samples/points`. Never raises."""

from __future__ import annotations

import os
import threading
from functools import partial
from collections.abc import Callable, Iterable, Mapping
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any

from ....foundation.safe_warn import safe_warn as _diagnostics
from ...delivery.sender import track_call_writes
from ...keep_secrets import make_text_scrub
from ...routes import WriteOp, path_for
from ..losses import LossKind
from .attempts import AttemptBeats
from .barrier import wait_for_last_seals
from .bundles import Bundles, SealedBundle
from .file_uploads import FileUploads
from .phases import Phase, send_phase_spans
from .points import PointWriter
from .prepare import PartPreparer, PendingBlob, PreparedPart
from ....generated.samples import AttemptKind, AttemptOutcome, AttemptProgress, PartRole
from ....generated.samples.capture import MAX_REFUSAL_CHARS, CaptureField
from ....generated.samples.result import to_verdict
from .wire import (  # PASS_MARK_ENV, read_env_pass_mark: `samples.read_env_pass_mark` stays importable
    ITEM_MAX_BYTES,
    MAX_LOG_TAIL_BYTES,
    PASS_MARK_ENV,
    PLAN_CAPTURE_FIELD,
    PLAN_FIELD,
    PLAN_FIELDS,
    BatchList,
    ItemTooLarge,
    cut_activity,
    cut_tail,
    find_final_seal,
    fit_part,
    fit_seal,
    get_known_turn_capture,
    is_judged_by_mark,
    measure_bytes,
    read_env_pass_mark,
    split_unsupported,
    to_storable_text,
    to_wire_item,
    to_wire_plan,
    warn_turn_capture,
)

if TYPE_CHECKING:
    from ....generated.records import CommandKind
    from ..run import Run
    from .live import CommandHandler, LiveSamples
    from .live.proxy import RolloutProxy

#: Items and bytes per journaled op; the drain merges ops up to the same caps (`coalesce.py`).
OP_MAX_ITEMS = 1_000
OP_MAX_BYTES = 4 * 1024 * 1024
#: Parts held for one step's bundles before the step's bundles close early (memory bound).
WAITING_MAX = 5_000
#: Seconds a part may wait on its step's bundles before they close early (S1): a kill loses at most this much.
HOLD_MAX_SECONDS = 30.0
#: A start's own facts (`AttemptStart`); the rest of a start's fields ride the part (host, engine, sandbox_id, ...).
START_FIELDS = ("started_at", "group_key", "scheduled_step", "weight_version", "try_number", "retry_of", "command_id")
#: How a canceled attempt's framework may say it ended; the claimed cancel makes each of these `canceled`.
_CANCEL_ENDINGS = frozenset({AttemptOutcome.ERROR, AttemptOutcome.ABORTED, AttemptOutcome.DROPPED,
                             AttemptOutcome.CANCELED})
#: `PROBE_LIVE_PROXY` values that turn the rollout proxy off: `live_url` then hands out the upstream URL.
_PROXY_OFF = frozenset({"0", "false", "off", "no"})


def _get_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class RunSamples:
    """One producer's view of a run's samples. Every method fails open: a Probe error warns once
    per method, is counted on ``failures``, and never reaches the trainer."""

    def __init__(self, run: Run, producer: str, *, root: RunSamples | None = None) -> None:
        self._run = run
        self.producer = producer
        self.failures = 0
        self._warned: set[str] = set()
        self._lock = threading.RLock()
        self._files = FileUploads(run, producer, self._record_failure)
        self._bundles = Bundles(self._files.folder, upload=self._files.upload_bundle)
        self._scrub = make_text_scrub(run.id, "a sample's text")
        self._preparer = PartPreparer(self._bundles, scrub=self._scrub, upload_text=self._files.upload_text,
                                      losses=run.losses, spill_folder=self._files.folder,
                                      is_turn_capture_supported=self._is_turn_capture_supported,
                                      warn_stripped=self._warn_turn_capture)  # fmt: skip
        self._beats = AttemptBeats(send_held=self._send_held_beat)
        #: The view whose live side (held samples, handlers, the command listener) this one shares.
        self._root = root or self
        self._live: LiveSamples | None = None
        #: The rollout proxy this view's run shares (`live_url`), made on first use; broken: it could not start.
        self._proxy: RolloutProxy | None = None
        self._is_proxy_broken = False
        self._final_keys: dict[int, set[str]] = {}
        self._waiting: dict[int | None, list[dict]] = {}
        #: One timer per step with parts waiting: it closes the step's bundles once the first has waited too long.
        self._hold_timers: dict[int | None, threading.Timer] = {}
        #: Bundles a step closed before its seal (too many parts held): the seal declares them too.
        self._early_bundles: dict[int | None, list[SealedBundle]] = {}
        #: What each step's seals declared so far: a re-seal repeats it plus what came since.
        self._sealed: dict[int, dict[str, Any]] = {}
        self._views: dict[str, RunSamples] = {}
        #: Why this producer refuses each kind it cannot do (`refuse`), sent whole each time (`PlanIn.refusals`).
        self._refusals: dict[str, str] = {}
        self._points: PointWriter | None = None
        #: A pass mark went out from this process (code's or the env's) and its write was taken; read on the root,
        #: so once per run. A write that was lost leaves it unset, so the mark goes again with the next rewards.
        self._has_pass_mark = False
        #: The pass mark code sent (`plan(reward_max=)`), on the root: a live end judges by it (`_live.get_outcome`).
        self._code_mark: float | None = None
        #: Its latest write was lost (or raised), on the root: it goes again with the next plan, write or close.
        self._is_code_mark_due = False
        #: Rewards with no check went out, on the root: a mark still owed then goes again at close.
        self._has_unjudged = False
        #: One mark write at a time, on the root: a resend of an older mark never lands after a newer one.
        self._mark_lock = threading.RLock()
        self._warn_lock = threading.RLock()  # the pass-mark warning's leaf lock; re-entrant, as the view lock was
        #: A part's task carried its own mark (`reward_max`), on the root: no "no pass mark" warning then.
        self._has_task_mark = False

    def as_producer(self, producer: str) -> RunSamples:
        """The same run's samples written as another producer (a trainer beside a rollout)."""
        if producer == self.producer:
            return self
        with self._lock:
            view = self._views.get(producer)
            if view is None:
                view = self._views[producer] = RunSamples(self._run, producer, root=self._root)
            return view

    # -- samples ---------------------------------------------------------------------------------
    def log(self, samples: Iterable[Any], *, role: str = PartRole.GENERATOR, step: int | None = None) -> int:
        """Journal parts (dicts or `SamplePartIn`-shaped models), ``role`` unless a part names its own. ``step``: the
        step they count toward in its seal (default: each part's consumed, else scheduled step). Returns how many were
        taken; never raises. A graded part may carry `passed` (the grader's check, deciding pass/fail over the reward)
        and `failure_reason` (a short category: its first line, ≤200 chars), a generator part `sampling` (engine params
        or a `SamplingSettings`), a dict part `files` (``{"audio": probe.Audio(...)}``) and `content`, what the model
        read and what it made (``{"inputs": [{"kind": "file", "role": "audio"}], "outputs": [{"kind": "text", "text":
        ...}]}``, and `references`; without it a file shows as an output). `name` titles the row, beside a `label` or
        `prompt`. An eval row (``split="eval"``) with `metrics`, `files` or `extras` is finished as sent."""
        return self._guard("log", self._log_parts, samples, role, step) or 0

    def log_acknowledged(self, samples: Iterable[Any], *, role: str, step: int | None = None) -> bool:
        """`log`, sent now: True only on the server's answer for every part (one not sent now is journaled)."""
        parts, acks, failures = list(samples), [], self.failures
        taken = self._guard("log_acknowledged", self._log_parts, parts, role, step, acks)
        return taken == len(parts) and all(acks) and self.failures == failures

    def release_held(self, step: int | None) -> None:
        """Journal now ``step``'s held parts, closing its bundles early (a Harbor trial ends long before its step)."""
        self._guard("release_held", self._release_waiting, step)

    def log_hardware(self, sample_key: str, readings) -> None:
        """GPU observations for exactly this sample key and write epoch, through the durable hardware rail."""
        from .hardware import SampleHardwareWriter

        self._guard("log_hardware", SampleHardwareWriter(self._run).log_readings, sample_key, readings)

    def score(
        self,
        key: str,
        *,
        scorer: Mapping[str, Any],
        reward: float | None = None,
        reward_parts: Mapping[str, float] | None = None,
        failure_reason: str | None = None,
        passed: bool | None = None,
    ) -> None:
        """Append a grade to an attempt (a regrade, a judge): one `scorer` part. ``failure_reason``: why this grade
        failed, a short category; a regrade without one shows none (the reason belongs to its grade). ``passed``: the
        grader's own check, which decides pass/fail whatever the reward (D1); only a real bool, anything else is left
        out with one warning."""
        part = {"key": key, "role": PartRole.SCORER, "scored_by": [dict(scorer)]}
        if reward is not None:
            part["reward"] = reward
        if passed is not None:
            part["passed"] = passed  # checked with every part's (`_check_verdict`)
        if reward_parts:
            part["reward_parts"] = dict(reward_parts)
        if failure_reason is not None:
            part["failure_reason"] = failure_reason
        self._guard("score", self._log_parts, [part], PartRole.SCORER, None)

    def attempt_start(self, key: str, *, task_key: str, step: int | None = None, **fields: Any) -> None:
        """A sample began: its `start` part, sent at once. ``fields``: its start facts (`started_at`, `group_key`,
        `scheduled_step`, `weight_version`, `try_number`, `retry_of`, `command_id`) and the part's own (`host`,
        `worker`, `engine`, `sandbox_id`, `scenario`, `split`: an eval try reads eval while it runs). A retry names
        `retry_of`; its try and the retry command are filled in. Its row reads running until its end."""
        self._guard("attempt_start", lambda: self._log_parts([self._make_start(key, task_key, step, fields)],
                                                             PartRole.ATTEMPT, None))

    def attempt_start_many(self, starts: Iterable[Mapping[str, Any]], *, step: int | None = None) -> int:
        """Several samples began at once (a generation batch): each mapping holds `key`, `task_key` and that sample's
        `attempt_start` fields; their `start` parts go in one write. Returns how many went. Never raises."""

        def send() -> int:
            parts = []
            for start in starts:
                fields = dict(start)
                try:
                    parts.append(self._make_start(str(fields.pop("key")), fields.pop("task_key"), step, fields))
                except Exception as exc:  # noqa: BLE001 -- one bad start never costs the rest
                    self._record_failure("attempt_start", exc)
            return self._log_parts(parts, PartRole.ATTEMPT, None)

        return self._guard("attempt_start", send) or 0

    def attempt_progress(
        self,
        key: str,
        *,
        phase: str | None = None,
        turns: int | None = None,
        tokens: int | None = None,
        activity: str | None = None,
        last_progress_at: datetime | str | None = None,
        phase_limit_s: float | None = None,
        is_output_visible: bool | None = None,
        **fields: Any,
    ) -> None:
        """How the sample is going: its whole snapshot (`phase`, `turns`, `tokens`, `activity`, a line like
        `tool bash: pytest -x`) as a `progress` part. Its first progress and each new phase go at once; the rest at
        most one per sample per 30 s. A changed value is progress and moves `last_progress_at`; the same values
        again only say it is alive. ``last_progress_at`` says progress happened then though no value changed (an
        agent's output grew). ``phase_limit_s`` (the producer's own limit on this phase, seconds) and
        ``is_output_visible`` ride every later beat; a new phase without a limit drops the old one."""

        def send() -> None:
            changes = {"phase": phase, "turns": turns, "tokens": tokens, "activity": cut_activity(activity, self._scrub),
                       "last_progress_at": last_progress_at, "phase_limit_s": phase_limit_s,
                       "is_output_visible": is_output_visible}
            # Checked before the snapshot takes it: a bad value kept there would fail every later beat.
            checked = AttemptProgress.model_validate({name: value for name, value in changes.items() if value is not None})
            is_news = self._beats.update_progress(key, checked.model_dump(mode="json", exclude_none=True), _get_now())
            self._send_beat(key, fields, is_news=is_news)

        self._guard("attempt_progress", send)

    def heartbeat(self, key: str, **fields: Any) -> None:
        """The sample is still running (last command, last error): a `progress` part with its whole snapshot, at
        most one per sample per 30 s; a held beat goes when the window opens. A new `last_command_at` is
        progress."""

        def send() -> None:
            if fields.get("last_command_at"):
                checked = AttemptProgress(last_progress_at=fields["last_command_at"])
                self._beats.update_progress(key, checked.model_dump(mode="json", exclude_none=True), _get_now())
            self._send_beat(key, fields)

        self._guard("heartbeat", send)

    def attempt_end(
        self,
        key: str,
        outcome: str,
        *,
        error_reason: str | None = None,
        error_message: str | None = None,
        log_text: str | None = None,
        ended_at: datetime | str | None = None,
        **fields: Any,
    ) -> None:
        """The sample ended (`passed`, `failed`, `error`, `dropped`, `aborted`, `canceled`): its `end` part, sent
        at once and never held for the step's bundles, so it stops reading running now. ``log_text`` rides as its
        last 4 KiB; the full log goes with the finished sample. After a claimed cancel, an error, abort or drop
        reads `canceled`."""
        ending = {"error_reason": error_reason, "error_message": error_message, "log_text": log_text,
                  "ended_at": ended_at, **fields}
        self._guard("attempt_end", lambda: self._send_ends([(key, outcome, ending)]))

    def attempt_end_many(self, ends: Iterable[Mapping[str, Any]]) -> int:
        """Several samples ended at once: each mapping holds `key`, `outcome` and that sample's `attempt_end` fields;
        their `end` parts go in one write. Returns how many went. Never raises."""

        def send() -> int:
            items = []
            for end in ends:
                fields = dict(end)
                items.append((str(fields.pop("key")), fields.pop("outcome"), fields))
            return self._send_ends(items)

        return self._guard("attempt_end", send) or 0

    # -- commands and watched turns (rl-next W34) -------------------------------------------------
    def on_cancel(self, handler: CommandHandler) -> None:
        """This producer can stop a running sample: ``handler(attempt_key, command)`` does it by the framework's
        safe path, on Probe's command thread. Return to answer `done`; raise `CommandRefused("why")` (or anything)
        to refuse. Its end then reads `canceled` (`attempt_end`)."""
        self._register("on_cancel", "cancel", handler)

    def on_retry(self, handler: CommandHandler) -> None:
        """This producer can run a sample again in its slot: ``handler(attempt_key, command)`` starts the new
        attempt (`attempt_start(new_key, retry_of=attempt_key, ...)`) and returns its key."""
        self._register("on_retry", "retry", handler)

    def on_watch(self, handler: CommandHandler | None = None) -> None:
        """This producer sends a watched sample's turns (`log_turns`). ``handler(attempt_key, command)``, if given,
        runs when a watch starts: send the conversation so far there."""
        self._register("on_watch", "watch", handler)

    def refuse(self, kind: str, why: str) -> None:
        """This producer cannot do ``kind`` (`cancel`, `retry`, `watch`): an ask for it is refused at once with
        ``why``, the framework's own words (rl-next W36: Harbor's "no safe way to stop one trial ..."), instead of
        the generic "not supported". A kind the producer registers (`on_cancel`, ...) still goes to it."""

        def send() -> None:
            from ....generated.records import CommandKind

            with self._lock:
                self._refusals[CommandKind(kind).value] = " ".join(str(why).split())[:MAX_REFUSAL_CHARS]
                refusals = dict(self._refusals)
            self._write_op({}, plan=to_wire_plan({"refusals": refusals}))

        self._guard("refuse", send)

    def is_watched(self, key: str) -> bool:
        """Does someone watch this sample now? Its turns are sent only then. Never raises."""
        live = self._root._live
        return bool(live is not None and self._guard("is_watched", live.turns.is_watched, key))

    def log_turns(self, key: str, turns: Iterable[Mapping[str, Any]]) -> int:
        """A watched sample's turns as they happen (each `role`, `content`, and `tool_name`, `tokens`, `at`,
        `weight_version` when known), scrubbed, cut to 64 KiB each and 1 MiB a call (oldest first). Nothing is
        sent while nobody watches it. Returns how many were taken."""

        def send() -> int:
            live = self._root._live
            items = live.turns.make_items(key, list(turns)) if live is not None else []
            self._send({BatchList.LIVE_TURNS: items})
            return len(items)

        return self._guard("log_turns", send) or 0

    def live_url(self, key: str, *, upstream: str, can_cancel: bool = False) -> str:
        """The model URL to give one sample's agent (rl-next W35): Probe's local rollout proxy forwards its calls to
        ``upstream`` (the API root it would call, `http://router:30000/v1`) byte for byte and records the sample's
        progress and, while watched, its turns. ``can_cancel``: `probe episodes cancel` may stop it (its calls then
        answer `403 probe_canceled`); off by default. Call after `attempt_start`. Returns ``upstream`` itself when
        the proxy is off (`PROBE_LIVE_PROXY=0`), cannot start, or fails its health check. Never raises."""

        def open_route() -> str:
            if not str(upstream).startswith(("http://", "https://")):
                raise ValueError(f"upstream must be an http(s) URL, not {upstream!r}")
            proxy = self._get_proxy()
            if proxy is None:
                return upstream
            proxy.register_handlers(self, can_cancel=can_cancel)
            return proxy.open_route(self, key, upstream)

        return self._guard("live_url", open_route) or upstream

    # -- step control ----------------------------------------------------------------------------
    # -- per-sample metrics (points/) ------------------------------------------------------------
    def log_metrics(
        self,
        sample_key: str,
        metrics: Mapping[str, Any],
        *,
        step: int,
        update: int | None = None,
        split: str | None = None,
        weights: float | Mapping[str, float] | None = None,
        agg: str | Mapping[str, str] | None = None,
        **bookkeeping: Any,
    ) -> None:
        """Any metrics of one sample at ``step``, like `run.log` (nested dicts flatten to `/` keys, `agg` keeps its
        first declaration per run and key), with a weight per value (one for all, or by key; default 1): what the
        value averages over, usually the sample's trained tokens, so step and run totals are exact. Inside an
        optimizer update pass ``update`` (train), in an eval pass ``split="eval"`` and `eval_pass`; either may carry
        the loss bookkeeping (`token_count`, `mask_sha256`, `loss_sum`, `normalizer`, `scale`, `contribution`,
        `contribution_source`, `weights_version`, `optimizer_step`) and the row's place (`rank`, `micro_batch`, the
        call ordinal every process shares, `occurrence`, `fragment`, `fragments_expected`: an additive value is
        each fragment's own, a non-additive one fragment 0's only), and `role="critic"` for a critic's value loss (its
        own keys; default the actor). Sent to its own route. Never raises."""
        self._guard("log_metrics", lambda: self._get_points().log_metrics(
            sample_key, metrics, step=step, update=update, split=split, weights=weights, agg=agg,
            fields=bookkeeping))  # fmt: skip

    def log_metrics_many(self, rows: Iterable[Mapping[str, Any]]) -> int:
        """Several `log_metrics` rows at once (a hook's whole micro-batch, `RowSummary.to_row`): each a mapping of
        `sample_key`, `metrics`, `step` and that call's other arguments. Returns how many went. Never raises."""
        return self._guard("log_metrics_many", lambda: self._get_points().log_metrics_many(rows)) or 0

    def log_update(self, step: int, update: int | None = None, *, level: str = "update", **fields: Any) -> None:
        """One optimizer update's own record (`UpdateIn`), or an eval pass's (no ``update``; `split="eval"`,
        `eval_pass`): the whole pass (``level="update"``, rank 0: `ranks_expected`, `updates_in_step`, `reduction`,
        `reported_loss`, `batch_terms`, `applied` from the framework's own skip flag, `skipped_reason`, `normalizer`
        and `scale` for rows that sent only `loss_sum`, `denominators` by key, `metrics` such as lr and gradient
        norm), a rank (`micro_batches_expected`, `rows_expected`) or a micro-batch (`micro_batch`, `reported_loss`,
        `batch_terms`, `scale`, `normalizer`, `rows`); `role="critic"` for a critic's pass (default the actor). Never
        raises."""
        self._guard("log_update", lambda: self._get_points().log_update(step, update, level=level, fields=fields))

    def log_update_rows(self, step: int, update: int | None, rows: Iterable[Mapping[str, Any]],
                        records: Iterable[Mapping[str, Any]]) -> int:  # fmt: skip
        """One optimizer update's rows (`log_metrics_many`'s) and its records (`log_update`'s keyword arguments,
        `level` among them) in one write: what a training hook's sender sends per update. Returns how many rows went.
        Never raises."""
        return self._guard("log_update_rows", lambda: self._get_points().log_update_rows(step, update, rows,
                                                                                        records)) or 0  # fmt: skip

    def _get_points(self) -> PointWriter:
        with self._lock:
            if self._points is None:
                self._points = PointWriter(self)
            return self._points

    def seal(self, step: int, *, sent: int | None = None, dropped: Mapping[str, int] | None = None) -> None:
        """This producer is done with ``step``: the final samples it sent (counted here unless
        given), drops it only counted (by reason), and the step's bundles, closed and uploaded. Never at or below a resume point (C-4)."""
        self._run.is_resumed_step(step) or self._guard("seal", self._send_seal, step, sent, dropped)

    def commit(self, step: int, *, consumed_at: datetime | str | None = None) -> None:
        """The optimizer step ``step`` succeeded: its consumed samples read `trained`."""
        at = consumed_at.isoformat() if isinstance(consumed_at, datetime) else (consumed_at or _get_now())
        self._guard("commit", self._send, {BatchList.COMMITS: [{"step": step, "consumed_at": at}]})

    def plan(self, **fields: Any) -> None:
        """A change to what the run expects (`PlanIn`): `expected_steps`, `producers`, `reward_max`,
        `max_staleness`, and the owner's terminal manifest `final_step` + `is_closed` (`closed`
        works too). `unsupported={field: why}` declares the capture fields (`CaptureField`) this producer's framework
        cannot give a sample, replacing its earlier map. Only the fields given change. With no `reward_max`, the run's
        first plan write carries `PROBE_PASS_MARK` as `default_reward_max`, which never replaces a mark (D22)."""
        if "closed" in fields:
            fields.setdefault("is_closed", fields.pop("closed"))
        unknown = sorted(set(fields) - set(PLAN_FIELDS))
        plan = {name: value for name, value in fields.items() if value is not None and name in PLAN_FIELDS}
        if "producers" in plan:
            plan["producers"] = list(plan["producers"])

        def send() -> None:
            if unknown:
                raise ValueError(f"plan() takes {', '.join(PLAN_FIELDS)}; not {', '.join(unknown)}")
            if "unsupported" in plan:
                given = dict(plan["unsupported"])
                plan["unsupported"] = self._take_unsupported(given)
                if given and not plan["unsupported"]:
                    del plan["unsupported"]  # every entry invalid: never sent as {}, which would clear the map
                elif not self._is_turn_capture_supported():
                    self._warn_turn_capture([PLAN_CAPTURE_FIELD])
            root = self._root
            with root._mark_lock:
                self._add_pass_mark(plan)
                if not plan:
                    return
                wire = to_wire_plan(plan)
                code_mark = wire.get("reward_max")
                if code_mark is not None:  # owed before the write: one that raises still goes again
                    root._code_mark, root._is_code_mark_due = code_mark, True
                is_taken = self._write_op({}, plan=wire)
                if code_mark is not None:
                    root._is_code_mark_due = not is_taken
                if is_taken and (code_mark is not None or wire.get("default_reward_max") is not None):
                    root._has_pass_mark = True

        self._guard("plan", send)

    def log_groups(self, groups: Iterable[Mapping[str, Any]]) -> None:
        """Group facts (`GroupIn`): a group's expected size, its steps, and a whole-group drop
        (`drop_reason`, DAPO). Reward mean and variance are read from the members."""
        self._guard("log_groups", self._send, {BatchList.GROUPS: [dict(group) for group in groups]})

    def weights(
        self,
        version: int,
        *,
        after_step: int,
        checkpoint: str | Mapping[str, Any] | None = None,
        policy_id: str | None = None,
        pushed_at: datetime | str | None = None,
    ) -> None:
        """A weight version went live after ``after_step``; ``checkpoint`` is its saved artifact id,
        or `{uri, sha256}`, when one was saved."""
        row: dict[str, Any] = {"version": version, "after_step": after_step}
        if policy_id is not None:
            row["policy_id"] = policy_id
        if isinstance(checkpoint, str):
            row["checkpoint"] = {"kind": "checkpoint", "artifact_id": checkpoint}
        elif checkpoint is not None:
            row["checkpoint"] = {"kind": "checkpoint", **dict(checkpoint)}
        at = pushed_at.isoformat() if isinstance(pushed_at, datetime) else pushed_at
        row["pushed_at"] = at or _get_now()
        self._guard("weights", self._send, {BatchList.WEIGHTS: [row]})

    def record_phases(self, step: int, phases: Iterable[Phase | Mapping[str, Any]]) -> None:
        """What each rank did during ``step`` (rollout, train, weight sync, eval), as `phase` spans
        in ONE spans POST."""
        self._guard("record_phases", send_phase_spans, self._run, step, list(phases))

    def wait_for_producers(self, *, timeout: float | None = None) -> bool:
        """The owner's close barrier: wait (default `PROBE_SAMPLES_CLOSE_WAIT`, 120 s) until capture
        shows every declared producer's last seal received. True when it did."""
        result = self._guard("wait_for_producers", partial(wait_for_last_seals, timeout=timeout),
                             lambda: self._run._client.get_sample_capture(self._run.id))
        return bool(result)

    def close(self) -> None:
        """Journal what this process still holds: parts waiting on bundles, and the bundles
        themselves; stop the command listener. `Run.finish` calls it before its drain."""
        self._guard("close", self._close_all)

    def _check_commands_seq(self, seq: Any) -> None:
        """The writer beat's command counter, for the listener's backstop. Never raises."""
        live = self._root._live
        if live is not None:
            self._guard("commands", live.check_commands_seq, seq)

    # -- inside ----------------------------------------------------------------------------------
    def _is_turn_capture_supported(self) -> bool:
        """What this process already knows of the server's `samples_turn_capture`; unknown is "yes". Never asks: the
        send-time gate decides (`wire.gate_turn_capture`, D7), so `log()` does no network I/O."""
        return get_known_turn_capture(self._run._client) is not False

    def _warn_turn_capture(self, names: list[str]) -> None:
        """Once per field and process: a server known not to store them; the send takes them off (D7)."""
        warn_turn_capture(names, was_sent=False)

    def _take_unsupported(self, given: Any) -> dict[str, str]:
        """`plan(unsupported=)`'s valid entries (`split_unsupported`); the rest left out with one warning, never the
        whole plan."""
        kept, left_out = split_unsupported(given)
        if left_out and "plan unsupported" not in self._warned:
            self._warned.add("plan unsupported")
            _diagnostics.warn(
                f"probe: run.samples.plan(unsupported=) left out {', '.join(left_out)}: each entry is a capture field "
                f"({', '.join(field.value for field in CaptureField)}) with a reason. The other entries were sent."
            )
        return kept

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

    def _guard(self, what: str, call, *args):
        try:
            return call(*args)
        except Exception as exc:  # noqa: BLE001 -- fail open: a Probe error never stops training
            self._record_failure(what, exc)
            return None

    def _get_live(self) -> LiveSamples:
        """The live side this view shares with its run's other producers, made on first use."""
        root = self._root
        with root._lock:
            if root._live is None:
                from .live import LiveSamples

                root._live = LiveSamples(self._run, self._scrub)
            return root._live

    def _register(self, what: str, kind: str, handler: CommandHandler | None) -> None:
        """A handler for ``kind``; the producer's plan row then says what it can be asked."""
        from ....generated.records import CommandKind

        def register() -> None:
            kinds = self._get_live().register(self.producer, CommandKind(kind), handler)
            self._write_op({}, plan=to_wire_plan({"capabilities": [str(known) for known in kinds]}))

        self._guard(what, register)

    def _wrap_handler(self, kind: CommandKind, make: Callable[[CommandHandler | None], CommandHandler]) -> None:
        """Register ``make(previous)``: a handler wrapping the one this producer registered before (the proxy's).
        A handle with no writer lease declares nothing, quietly: no command could reach it."""
        if getattr(self._run, "_lease", None) is None:
            return
        previous = self._get_live().get_handler(self.producer, kind)
        self._register(f"on_{kind.value}", kind.value, make(previous))

    def _get_proxy(self) -> RolloutProxy | None:
        """The run's rollout proxy, started on first use; None when it is off or could not start."""
        if os.environ.get("PROBE_LIVE_PROXY", "").strip().lower() in _PROXY_OFF:
            return None
        root = self._root
        with root._lock:
            if root._proxy is None and not root._is_proxy_broken:
                from .live.proxy import LOCALHOST, RolloutProxy

                proxy = RolloutProxy(host=os.environ.get("PROBE_LIVE_PROXY_HOST") or LOCALHOST)
                root._is_proxy_broken = True  # until it listens: a start that raises is not tried again
                proxy.start()
                root._proxy, root._is_proxy_broken = proxy, False
            return root._proxy

    def _make_start(self, key: str, task_key: str, step: int | None, fields: dict) -> dict:
        """One `start` part; the attempt is held from here (its commands, its beats' task)."""
        start = {name: fields.pop(name) for name in START_FIELDS if fields.get(name) is not None}
        start.setdefault("started_at", _get_now())
        start = self._get_live().record_start(key, self.producer, start)
        part = {"key": key, "role": PartRole.ATTEMPT, "attempt_kind": AttemptKind.START, "task_key": task_key,
                "heartbeat_at": _get_now(), "start": start, **fields}
        if step is not None:
            part["seal_step"] = step
        self._beats.record_start(key, {name: part[name] for name in ("task_key", "scenario")
                                       if part.get(name) is not None})
        return part

    def _send_ends(self, items: list[tuple[str, str, dict]]) -> int:
        """`end` parts in one write: each (key, outcome, its `attempt_end` fields). One bad end never costs the rest."""
        parts = []
        for key, outcome, fields in items:
            try:
                parts.append(self._make_end(key, outcome, dict(fields)))
            except Exception as exc:  # noqa: BLE001 -- one bad end never costs the rest
                self._record_failure("attempt_end", exc)
        taken = self._log_parts(parts, PartRole.ATTEMPT, None)
        if self._root._proxy is not None:
            for part in parts:
                self._root._proxy.end_route(part["key"])
        return taken

    def _make_end(self, key: str, outcome: str, fields: dict) -> dict:
        """One `end` part: a claimed cancel turns an error, abort or drop into `canceled`."""
        error_reason, error_message = fields.pop("error_reason", None), fields.pop("error_message", None)
        log_text, ended_at = fields.pop("log_text", None), fields.pop("ended_at", None)
        end: dict[str, Any] = {"outcome": AttemptOutcome(outcome), "ended_at": _to_iso(ended_at) or _get_now()}
        canceled_by = self._get_live().record_end(key)
        part: dict[str, Any] = {"key": key, "role": PartRole.ATTEMPT, "attempt_kind": AttemptKind.END,
                                "heartbeat_at": _get_now(), **fields}
        reason = error_reason
        if canceled_by is not None and end["outcome"] in _CANCEL_ENDINGS:
            end.update(outcome=AttemptOutcome.CANCELED, command_id=canceled_by)
            reason = "canceled"
        if reason is not None:
            part["error_reason"] = reason
        if error_message is not None:
            part["error_message"] = error_message
        if log_text:
            part.setdefault("log_tail", cut_tail(to_storable_text(log_text), MAX_LOG_TAIL_BYTES)[0])
        part["end"] = end
        part = self._beats.fill_task(part, PartRole.ATTEMPT)
        self._beats.forget(key)
        return part

    def _send_beat(self, key: str, fields: dict, *, is_news: bool = False) -> None:
        beat = self._beats.take_beat(key, dict(fields), is_news=is_news)
        if beat is not None:
            self._send_held_beat(key, beat)

    def _send_held_beat(self, key: str, fields: dict) -> None:
        """A `progress` part: the attempt's whole snapshot, and the part fields given since the last one."""
        part = {**fields, "key": key, "role": PartRole.ATTEMPT, "attempt_kind": AttemptKind.PROGRESS,
                "heartbeat_at": _get_now()}
        snapshot = self._beats.get_snapshot(key)
        if snapshot:
            part["progress"] = snapshot
        self._log_parts([part], PartRole.ATTEMPT, None)

    def _record_failure(self, what: str, exc: Exception) -> None:
        """Count one failure; warn on the first of each call."""
        self.failures += 1
        if what not in self._warned:
            self._warned.add(what)
            effect = ("its samples cannot be asked to do it" if what.startswith("on_")
                      else "an ask it cannot do is refused with the generic reason" if what == "refuse"
                      else "its samples call the model server directly" if what == "live_url"
                      else "`probe episodes live` misses those samples" if what.startswith("attempt_")
                      else "that sample was sent without its files" if what == "log files"
                      else "that item was left out (a final sample still counts in its step's seal)")
            _diagnostics.warn(
                f"probe: run.samples.{what} could not record ({type(exc).__name__}: {exc}); "
                f"training continues, and {effect}. Later failures of this call are counted, not shown."
            )

    def _log_parts(self, samples: Iterable[Any], role: str, step: int | None, acks: list | None = None) -> int:
        tasks: list[PreparedPart] = []
        ready: list[dict] = []
        blobs: list[PendingBlob] = []
        taken, samples = 0, self._files.attach_files(samples, step, role)  # `files=`, outside the lock (C9)
        with self._lock:
            for sample in samples:  # C-4: a relaunch's re-sent step is dropped (counted) before it is prepared
                if self._run.is_resumed_sample(sample, step) or (prepared := self._prepare_one(sample, role, step)) is None:
                    continue
                taken += 1
                blobs.extend(prepared.blobs)
                if prepared.task is not None:
                    tasks.append(prepared)
                if prepared.is_waiting_for_bundles:
                    self._hold_part(prepared.part)
                else:
                    ready.append(prepared.part)
            crowded = [step for step, parts in self._waiting.items() if len(parts) >= WAITING_MAX]
        # Outside the lock (C9: a slow upload holds no producer or Harbor hook); a failed text leaves its row bare.
        for exc in self._preparer.store_blobs(blobs):
            self._record_failure("log", exc)
        is_sent = self._send_parts(tasks, ready, should_ack=acks is not None)
        if acks is not None:  # sent now and answered; a held part reads False
            acks.append(is_sent and len(ready) == taken)
        for crowded_step in crowded:
            self._release_waiting(crowded_step)
        return taken

    def _send_parts(self, tasks: list[PreparedPart], ready: list[dict], *, should_ack: bool = False) -> bool:
        """Journal the new tasks, then the parts. A task reads sent only once its item passed and its op was taken
        (C-6); else the next part of that task carries it again. One its check refused is never tried again."""
        checked, passed, refused, is_taken = [], [], [], False
        try:
            for prepared in tasks:
                items = self._check_items({BatchList.TASKS: [prepared.task]})
                (passed if items else refused).append(prepared.task_identity)
                checked += items
            is_taken = self._write_items(checked + self._check_items({BatchList.SAMPLES: ready}),
                                         should_ack=should_ack)
            if not is_taken and ready and not should_ack:  # acked: False is journaled for later, not lost
                self._record_failure("log", RuntimeError("the outbox could not take the write"))
        finally:
            self._preparer.settle_tasks([task.task_identity for task in tasks], refused + (passed if is_taken else []))
        return is_taken

    def _prepare_one(self, sample: Any, role: str, step: int | None) -> PreparedPart | None:
        try:
            prepared = self._preparer.prepare(self._beats.fill_task(sample, role), role=role, seal_step=step)
        except Exception as exc:  # noqa: BLE001 -- one bad sample never costs the rest
            self._record_failure("log", exc)
            self._count_part_dropped(sample, role, step, "the part could not be prepared")
            return None
        self._check_verdict(prepared.part)
        return prepared

    def _send_seal(self, step: int, sent: int | None, dropped: Mapping[str, int] | None) -> None:
        """One seal per (step, producer) on the server: sealing a step again (an eval pass at a
        train step) declares the totals so far, never only what came since."""
        with self._lock:
            self._stop_hold_timer(step)
            sealed = self._early_bundles.pop(step, []) + self._bundles.close_step(step)
            parts = self._drop_unsealed_refs(self._waiting.pop(step, []))
        checked = self._check_items({BatchList.SAMPLES: parts})
        with self._lock:
            totals = self._sealed.setdefault(step, {"sent": 0, "dropped": {}, "bundles": []})
            totals["sent"] += len(self._final_keys.pop(step, ()))
            if sent is not None:
                totals["sent"] = int(sent)
            for reason, count in (dropped or {}).items():
                if count:
                    totals["dropped"][str(reason)] = totals["dropped"].get(str(reason), 0) + int(count)
            totals["bundles"].extend(bundle.to_wire() for bundle in sealed)
            seal, left_off = fit_seal({"step": step, "sent": totals["sent"], "dropped": dict(totals["dropped"]),
                                       "bundles": list(totals["bundles"])})  # fmt: skip
            self._run.losses.add(LossKind.SAMPLE_FILES, left_off - totals.get("left_off", 0),
                                 "left off their step's seal (over the 900 KiB item cap): capture does not check them")
            totals["left_off"] = left_off  # bundles only grow: count each left off once
        self._write_items(checked + self._check_items({BatchList.SEALS: [seal]}))

    def _hold_part(self, part: dict) -> None:
        """Hold a part until its step's bundles close; the step's first held part starts the hold timer. Under
        `self._lock`."""
        step = part.get("seal_step")
        self._waiting.setdefault(step, []).append(part)
        held = self._hold_timers.get(step)
        if held is None or not held.is_alive():  # not alive: a forked child inherits the timer, never its thread
            timer = threading.Timer(HOLD_MAX_SECONDS, self._guard, ("log", self._release_waiting, step))
            timer.daemon = True
            timer.name = "probe-samples-hold"
            self._hold_timers[step] = timer
            timer.start()

    def _stop_hold_timer(self, step: int | None) -> None:
        """Under `self._lock`. A timer already firing finds the step released and journals nothing."""
        timer = self._hold_timers.pop(step, None)
        if timer is not None:
            timer.cancel()

    def _release_waiting(self, step: int | None) -> None:
        """Close a step's bundles early (too many parts held, held too long, or the run closing) and journal the
        parts that waited on them; the step's seal later declares what is still open then."""
        with self._lock:
            self._stop_hold_timer(step)
            closed = self._bundles.close_step(step)
            self._early_bundles.setdefault(step, []).extend(closed)
            parts = self._drop_unsealed_refs(self._waiting.pop(step, []))
        self._send({BatchList.SAMPLES: parts})

    def _close_all(self) -> None:
        try:
            if self._root is self and self._proxy is not None:
                self._proxy.stop(should_fail_live=False)  # first: what it saw last is journaled below
            for view in list(self._views.values()):
                view.close()
            self._beats.stop()
            if self._root is self and self._live is not None:
                self._live.close()
            steps = set(self._waiting) | set(self._bundles.get_open_steps())
            for step in sorted(steps, key=lambda value: (value is None, value or 0)):
                self._release_waiting(step)
        finally:  # the run's, once every view journaled (or a flush raised): a mark lost after the last rewards goes
            if self._root is self:
                self._guard("plan", self._send_pass_mark, self._has_unjudged)

    def _drop_unsealed_refs(self, parts: list[dict]) -> list[dict]:
        """A bundle that could not be read back has no sha256: its refs are dropped, not sent, and counted (C-10)."""
        for part in parts:
            for name in ("log", "tokens", "trainer_tokens"):
                ref = part.get(name)
                if isinstance(ref, dict) and not ref.get("sha256"):
                    part.pop(name)
                    self._run.losses.add(LossKind.SAMPLE_FIELDS, detail=f"{name} left out: its bundle was unreadable")
        return parts

    def _send(self, lists: Mapping[str, list], *, should_ack: bool = False) -> bool:
        return self._write_items(self._check_items(lists), should_ack=should_ack)

    def _check_items(self, lists: Mapping[str, list]) -> list[tuple[str, dict, int]]:
        """Each item checked against its contract model, in order, with its size; one that fails is dropped alone and
        counted (a final part in its seal too, C-2). A final part is counted toward its seal here, when it is sent."""
        checked: list[tuple[str, dict, int]] = []
        for name, values in lists.items():
            for item in values or ():
                try:
                    wire, model = self._to_wire_item(BatchList(name), item)
                    size = measure_bytes(wire)
                    if size > ITEM_MAX_BYTES:  # a part was fitted in `_to_wire_item`: never 413 the whole op
                        raise ItemTooLarge(f"a {name} item over {ITEM_MAX_BYTES:,} bytes")
                except Exception as exc:  # noqa: BLE001 -- one bad item never costs the rest
                    self._record_failure(f"log {name}" if name != BatchList.SAMPLES else "log", exc)
                    why = "was over the 900 KiB item cap" if isinstance(exc, ItemTooLarge) else "did not fit the contract"
                    if name == BatchList.SAMPLES:
                        self._count_part_dropped(item, None, None, f"the part {why}")
                    else:
                        self._run.losses.add(LossKind.WRITES, detail=f"a {name} item {why}")
                    continue
                if name == BatchList.SAMPLES:
                    self._count_part_sent(model)
                elif name == BatchList.TASKS and getattr(model, "reward_max", None) is not None:
                    self._root._has_task_mark = True
                checked.append((str(name), wire, size))
        return checked

    def _to_wire_item(self, name: BatchList, item: dict) -> tuple[dict, Any]:
        """`to_wire_item`; a part goes without what fails or is too big (`fit_part`, D20), counted, warned once."""
        if name != BatchList.SAMPLES:
            return to_wire_item(name, item)
        wire, model, stripped, left_out = fit_part(item)
        for field, why in left_out.items():
            self._run.losses.add(LossKind.SAMPLE_FIELDS, detail=f"{field.split('.')[0]} left out: {why}")
        names = [*stripped, *left_out]
        if names and "fields left out" not in self._warned:
            self._warned.add("fields left out")
            _diagnostics.warn(f"probe: a sample's {', '.join(names)} did not fit the sample contract or its size cap, "
                              "so the sample was sent without them (its reward and the rest kept). Later ones are not "
                              "shown.")  # fmt: skip
        return wire, model

    def _count_part_dropped(self, part: Any, role: str | None, step: int | None, why: str) -> None:
        """A part left out before its write, counted; a final one in its seal's `sent` too: capture reads it (C-2)."""
        self._run.losses.add(LossKind.SAMPLES, detail=why)
        found = find_final_seal(part, role, step)
        if found is not None:
            with self._lock:
                self._final_keys.setdefault(found[0], set()).add(found[1])

    def _count_part_sent(self, part) -> None:
        """A final part counts toward its seal step; a finished attempt's held beat is dropped."""
        if not part.is_final:
            return
        with self._lock:
            if part.seal_step is not None:
                self._final_keys.setdefault(part.seal_step, set()).add(part.key)
        if part.role is PartRole.GENERATOR:
            self._beats.forget(part.key)

    def _write_items(self, items: list[tuple[str, dict, int]], *, should_ack: bool = False) -> bool:
        """Journal ``items`` (each with its size) as ops of at most `OP_MAX_ITEMS` items and `OP_MAX_BYTES`, then send
        a mark still owed (or warn there is none): after them, so a full outbox loses the mark (sent again later), never
        the rollouts. True when every op was taken (H6; ``should_ack``: sent now and answered)."""
        if not items:
            return True
        is_unjudged = any(name == BatchList.SAMPLES and is_judged_by_mark(item) for name, item, _size in items)
        body: dict[str, list] = {}
        is_owed, is_taken, count, size = False, True, 0, 0  # owed: an op delivered unjudged rewards, should one raise
        try:
            for name, item, weight in items:
                if count and (count + 1 > OP_MAX_ITEMS or size + weight > OP_MAX_BYTES):
                    is_op_taken = self._write_op(body, should_ack=should_ack)
                    is_taken &= is_op_taken
                    is_owed |= is_op_taken and any(map(is_judged_by_mark, body.get(BatchList.SAMPLES, ())))
                    body, count, size = {}, 0, 0
                body.setdefault(name, []).append(item)
                count += 1
                size += weight
            is_taken &= self._write_op(body, should_ack=should_ack)
            is_owed = is_unjudged  # as main once the batch returned: every reward in it
        finally:  # at the batch's end, never mid-batch: a close never sends ahead of the batch's later ops
            if is_owed:
                self._root._has_unjudged = True  # only ever set to True: a concurrent batch never writes a stale False
        if is_unjudged or self._root._is_code_mark_due:  # this batch's own: a judged batch never sends the env's mark
            self._guard("plan", self._send_pass_mark, is_unjudged)
        return is_taken

    def _write_op(self, lists: dict[str, list], *, plan: dict | None = None, should_ack: bool = False) -> bool:
        """Journal (or send) one op; False when this op was lost (dropped, or refused before queueing): read off this
        call's own writes, so a dead letter a delivery poll finds meanwhile or another thread's drop is not this op's
        (review of #7035). A later 4xx dead letter reads as taken."""
        run = self._run
        body = run._stamp_writer({"producer": self.producer, **lists})
        # Required by the batch, and never a fence there: an epoch this handle does not know is 1.
        body["write_epoch"] = run.write_epoch or 1
        if plan is not None:
            body[PLAN_FIELD] = plan
        run._progress.bump()
        if should_ack:  # sent now: True only on the server's answer (a failed send is journaled, a 4xx raises)
            return run._client.write("POST", path_for(WriteOp.SAMPLES, run.id), body, strict=False, sync=True,
                                     raise_permanent=True) is not None
        with track_call_writes() as call:
            run._client.write("POST", path_for(WriteOp.SAMPLES, run.id), body, strict=False)
        is_taken = not call.is_lost
        parts = 0 if is_taken else len(lists.get(BatchList.SAMPLES) or ())
        run.losses.add(LossKind.SAMPLES, parts, "the outbox could not take their write")  # as parts, never a write too
        run.losses.mark_drops_counted(min(1, call.n_dropped) if parts else 0)  # this op
        return is_taken


def _to_iso(value: datetime | str | None) -> str | None:
    return value.isoformat() if isinstance(value, datetime) else value
