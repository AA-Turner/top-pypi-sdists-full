"""The rollout process's sample hooks (RL plan §6.1 W15): train, eval and dropped samples as generator
parts of producer `rollout`, one seal per step. Each hook returns False (Miles still logs its own metrics)
and never raises. Hook signatures: upstream `ray/rollout/metrics.py:27-31,80-84`, `rollout/sglang_rollout.py:578`."""

from __future__ import annotations

import argparse
import functools
import json
import logging
import re
import threading
from collections.abc import Callable, Iterable, Mapping
from typing import Any

from probe.generated.samples import TokenCount
from probe.integrations._live import to_pass_mark
from probe.integrations._rl_owner import HookGuard
from probe.integrations.miles.samples.data_epoch import read_current_epoch, read_data_epoch
from probe.integrations.miles.samples.events import get_event_recorder
from probe.integrations.miles.samples.harbor_keys import HARBOR_KEYS
from probe.integrations.miles.samples.mapping import (
    MappingConfig,
    build_generator_part,
    build_group_key,
    build_train_key,
    get_harbor_key,
    get_status,
    get_unsupported,
    is_engine_external,
    read_reward,
    read_scheduled_step,
)
from probe.integrations.miles.samples.messages import MESSAGES
from probe.integrations.miles.samples.producers import PROCESS, ROLLOUT

logger = logging.getLogger(__name__)

#: Miles' count-only drops, by metric (`filter_hub/base_types.py:61-65`, `fully_async_data_buffer.py:331-336`).
DYNAMIC_FILTER_PREFIX = "rollout/dynamic_filter/drop_"
FULLY_ASYNC_DROPS = {
    "rollout/fully_async/stale_groups_filtered": "stale",
    "rollout/fully_async/aborted_groups_filtered": "aborted",
}
#: The stock dynamic filter's reasons (`filter_hub/common_filters.py:86,92,108`) as drop reasons.
_FILTER_REASONS = {"group_has_aborted": "aborted", "group_has_missing_reward": "invalid_reward"}
_FILTER_NAME = re.compile(r"[^A-Za-z0-9_.\-]+")
#: A sample Probe could not map, as its step's seal counts it: a named filter's reason, which every server takes.
UNMAPPED = "filter:probe_unmapped"
#: The sample hooks' guard: a sample it cannot map warns once and is counted on `run.losses`.
GUARD = HookGuard("Miles")


def make_quiet_type(parse: Callable[[str], Any], expected: str) -> Callable[[str], Any]:
    """An argparse `type` whose refusal never prints the value, as argparse's own would (a wrapper may forward a
    mis-expanded secret): it names the flag and what it ``expected``."""

    def read(text: str) -> Any:
        try:
            return parse(text)
        except ValueError:
            raise argparse.ArgumentTypeError(f"expected {expected} (the value is not shown)") from None

    return read


#: Built once: Miles lets the eval hook share the train hook's flags only when each `type` is the same object
#: (`utils/args/custom_function.py:71-118`), so a per-call closure would refuse a run wiring both hooks.
_READ_JSON_FLAG = make_quiet_type(json.loads, "JSON")
_READ_NUMBER_FLAG = make_quiet_type(float, "a number")


def add_hook_arguments(parser: argparse.ArgumentParser) -> None:
    """The hooks' own Miles flags: upstream turns them into the hook's `config_class` and hands the
    values back on frozen `fn_args` (`utils/args/custom_function.py:263-297`); the fork reads `args`."""
    parser.add_argument("--probe-sample-metrics", type=_READ_JSON_FLAG, default=None,
                        help='Extra per-sample metrics as JSON: {"metric name": "dotted Sample path"}.')
    parser.add_argument("--probe-reward-max", type=_READ_NUMBER_FLAG, default=None,
                        help="The full reward a sample passes at.")


class RolloutCapture:
    """One rollout process's step state: the dropped groups waiting for their step, the eval passes met
    per step, and the plan fields sent once."""

    def __init__(self) -> None:
        self._dropped: list[list] | None = None
        self._eval_calls: dict[int, int] = {}
        self._has_planned = False
        self._lock = threading.Lock()

    def log_train(self, rollout_id: int, args: Any, samples: list, extra_metrics: Mapping | None,
                  metric_paths: Mapping[str, str] | None = None) -> None:
        writer = PROCESS.get_samples(ROLLOUT, args)
        if writer is None:
            return
        self._plan_once(writer, args)
        HARBOR_KEYS.save(rollout_id, {sample.index: key for sample in samples  # before the step trains (W15)
                                      if getattr(sample, "index", None) is not None and (key := get_harbor_key(sample))})
        config = MappingConfig.from_args(args, metric_paths=metric_paths, run_id=_get_run_id(args))
        is_async = bool(getattr(args, "fully_async", False))
        with self._lock:
            dropped, self._dropped = self._dropped, None
        kept = {_get_identity(sample) for sample in samples}
        gpu = _make_gpu_binding(args)
        GUARD.bind(writer)
        parts, groups = _build_parts(samples, rollout_id, config, is_async=is_async, gpu=gpu)
        given = len(samples)
        drop_groups = [g for g in dropped or () if not any(_get_identity(s) in kept for s in _iter_samples(g))]
        for group in drop_groups:
            members = list(_iter_samples(group))
            reason = derive_drop_reason(members, args)
            more_parts, more_groups = _build_parts(members, rollout_id, config,
                                                   is_async=is_async, drop_reason=reason, gpu=gpu)
            parts += more_parts
            given += len(members)
            groups.update(more_groups)
        writer.log(parts, step=rollout_id)
        gpu.send(writer)
        writer.log_groups(_to_group_items(groups, args))
        drops = read_drop_counts(extra_metrics, has_stored_drops=dropped is not None)
        writer.seal(rollout_id, dropped=add_unmapped(drops, given - len(parts)))
        _end_live_tries(samples, args)

    def log_eval(self, rollout_id: int, args: Any, data: Mapping) -> None:
        writer = PROCESS.get_samples(ROLLOUT, args)
        if writer is None:
            return
        self._plan_once(writer, args)
        with self._lock:
            call = self._eval_calls.get(rollout_id, 0)
            self._eval_calls[rollout_id] = call + 1
        config = MappingConfig.from_args(args, run_id=_get_run_id(args))
        gpu = _make_gpu_binding(args)
        parts = []
        epoch = read_current_epoch()  # the pass training is in at this checkpoint (plan C1)
        for dataset, entry in (data or {}).items():
            samples = list(_iter_samples(entry.get("samples") or [])) if isinstance(entry, Mapping) else []
            name = _FILTER_NAME.sub("_", str(dataset))[:64]
            for position, sample in enumerate(samples):
                key = get_harbor_key(sample) or f"eval:{rollout_id}:{call}:{name}:{position}"
                group = f"eval:{rollout_id}:{call}:{name}:{getattr(sample, 'group_index', position)}"
                part = _build_one(sample, key, "eval", rollout_id, config, scheduled=rollout_id, group=group, gpu=gpu,
                                  eval_name=str(dataset))  # whole, as the person typed it: the key's is cut
                if part is not None and epoch is not None:
                    part["data_epoch"] = epoch
                parts.append(part)
        GUARD.bind(writer)
        writer.log([part for part in parts if part is not None], step=rollout_id)
        gpu.send(writer)
        writer.seal(rollout_id, dropped=add_unmapped({}, parts.count(None)))
        _end_live_tries([sample for entry in (data or {}).values() if isinstance(entry, Mapping)
                         for sample in _iter_samples(entry.get("samples") or [])], args)  # fmt: skip

    def stash_dropped(self, all_samples: Iterable) -> None:
        """Every group the rollout made, kept ones included (`sglang_rollout.py:562-580`); the step's
        `log_train` stores those it did not keep. Sync mode only (`arguments.py:155`)."""
        with self._lock:
            self._dropped = [group if isinstance(group, list) else [group] for group in all_samples]

    def _plan_once(self, writer: Any, args: Any) -> None:
        if self._has_planned:
            return
        self._has_planned = True
        fields = {"token_count": TokenCount.GENERATED}
        flag = getattr(args, "probe_reward_max", None)
        reward_max = to_pass_mark(flag)  # a NaN one would cost the whole plan
        if reward_max is not None:
            fields["reward_max"] = reward_max
        elif flag is not None:
            shown = repr(flag) if isinstance(flag, float) else f"a {type(flag).__name__}"  # text is never echoed
            logger.warning("Probe: --probe-reward-max is %s, not a finite number; no pass mark from it", shown)
        staleness = getattr(args, "max_weight_staleness", None)
        if getattr(args, "fully_async", False) and isinstance(staleness, int) and staleness >= 0:
            fields["max_staleness"] = staleness
        from probe.integrations.miles.live import LIVE

        fields["unsupported"] = get_unsupported(args, LIVE.get_generate_kinds())
        writer.plan(**fields)


def read_drop_counts(metrics: Mapping | None, *, has_stored_drops: bool) -> dict[str, int]:
    """Drops Miles only counted, in groups. A step whose dropped groups were stored as samples (the
    all-samples hook ran) leaves its dynamic-filter counts out: never both stored and counted."""
    counts: dict[str, int] = {}
    for name, value in (metrics or {}).items():
        if not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0:
            continue
        if name in FULLY_ASYNC_DROPS:
            reason = FULLY_ASYNC_DROPS[name]
        elif name.startswith(DYNAMIC_FILTER_PREFIX) and not has_stored_drops:
            reason = to_drop_reason(name[len(DYNAMIC_FILTER_PREFIX):])
        else:
            continue
        counts[reason] = counts.get(reason, 0) + int(value)
    return counts


def add_unmapped(drops: dict[str, int], count: int) -> dict[str, int]:
    """``drops`` plus the samples Probe could not map (`UNMAPPED`): capture then names them, never reads complete."""
    if count > 0:
        drops[UNMAPPED] = drops.get(UNMAPPED, 0) + count
    return drops


def to_drop_reason(filter_reason: str) -> str:
    """`zero_std_<reward>` is no variance; the stock filter's other reasons map one to one; a custom
    filter's reason is `filter:<reason>`."""
    if filter_reason.startswith("zero_std"):
        return "zero_variance"
    if filter_reason in _FILTER_REASONS:
        return _FILTER_REASONS[filter_reason]
    return "filter:" + (_FILTER_NAME.sub("_", filter_reason)[:64] or "dynamic")


def derive_drop_reason(group: list, args: Any) -> str:
    """Why a stored group was not kept. Miles records no reason on the group, so the stock filter's
    rules are read again (`common_filters.py:80-110`): an aborted member, a missing reward, one reward
    for all; a group with none of those was over the batch (`sglang_rollout.py:543-546`)."""
    if any(get_status(sample) == "aborted" for sample in group):
        return "aborted"
    key = getattr(args, "reward_key", None)
    rewards = [read_reward(sample, key)[0] for sample in group]
    if any(reward is None for reward in rewards):
        return "invalid_reward"
    if len(group) > 1 and len(set(rewards)) == 1:
        return "zero_variance"
    return "oversampling"


def _build_parts(samples: list, rollout_id: int, config: MappingConfig, *, is_async: bool, gpu: Any,
                 drop_reason: str | None = None) -> tuple[list[dict], dict[str, dict]]:
    """Sync: each sample is scheduled at ``rollout_id``. Fully async: at the step its group's first try began under
    (its live try's stamp), else none; its group key names that step too, as its live tries did."""
    parts, groups = [], {}
    for position, sample in enumerate(samples):
        index = getattr(sample, "index", None)
        if get_harbor_key(sample):
            key = get_harbor_key(sample)
        elif index is not None:
            key = build_train_key(rollout_id, index, getattr(sample, "tokens", None) or [])
        else:
            key = f"train:{rollout_id}:p{position}:{drop_reason or 'kept'}"
        scheduled = read_scheduled_step(sample) if is_async else rollout_id
        group = build_group_key(rollout_id if scheduled is None else scheduled, getattr(sample, "group_index", None))
        part = _build_one(sample, key, "train", rollout_id, config, scheduled=scheduled, group=group,
                          drop_reason=drop_reason, gpu=gpu)
        if part is not None and (epoch := _read_data_epoch(sample)) is not None:
            part["data_epoch"] = epoch  # the pass its prompt was drawn in (an eval's: `log_eval`)
        if part is not None:
            parts.append(part)
            groups.setdefault(group, {"task_key": part.get("task_key"), "scenario": part.get("scenario"),
                                      "drop_reason": drop_reason, "scheduled_step": scheduled})
    return parts, groups


def _build_one(sample: Any, key: str, split: str, step: int, config: MappingConfig, *, scheduled: int | None,
               group: str, gpu: Any, drop_reason: str | None = None, eval_name: str | None = None) -> dict | None:
    recorder = get_event_recorder()
    events = recorder.take_events(getattr(sample, "index", None)) if recorder is not None else None
    try:
        part = build_generator_part(sample, key=key, split=split, step=step, config=config,
                                    scheduled_step=scheduled, group_key=group, drop_reason=drop_reason,
                                    events=events, eval_name=eval_name)
    except Exception as exc:  # noqa: BLE001 -- one odd sample never costs the rest: warned once, counted (D-11)
        GUARD.record_failure("a rollout sample (left out, counted in its step's seal)", exc)
        return None
    try:
        gpu.bind(part, sample)
    except Exception as exc:  # noqa: BLE001 -- GPU readings never cost a sample
        logger.debug("Probe could not bind a Miles sample's GPU readings: %s", exc)
    return part


def _read_data_epoch(sample: Any) -> int | None:
    metadata = getattr(sample, "metadata", None)
    return read_data_epoch(metadata) if isinstance(metadata, Mapping) else None


def _make_gpu_binding(args: Any) -> Any:
    """This log call's GPU binding (`../live/gpu.py`): each part's try readings under its final key."""
    from probe.integrations.miles.live import LIVE, GpuBinding

    return GpuBinding(LIVE.gpu, is_engine_unsupported=is_engine_external(args))


def _to_group_items(groups: Mapping[str, dict], args: Any) -> list[dict]:
    size = getattr(args, "n_samples_per_prompt", None)
    items = []
    for key, facts in groups.items():
        item: dict[str, Any] = {"group_key": key}
        if isinstance(size, int) and size >= 1:
            item["size"] = size
        if facts.get("scheduled_step") is not None:
            item["scheduled_step"] = facts["scheduled_step"]
        for name in ("task_key", "scenario", "drop_reason"):
            if facts.get(name):
                item[name] = facts[name]
        items.append(item)
    return items


def _get_identity(sample: Any) -> Any:
    """`Sample.index` (unique per run, `dashboard/store.py:181`); the object itself when it has none."""
    index = getattr(sample, "index", None)
    return ("index", index) if isinstance(index, int) else ("object", id(sample))


def _iter_samples(items: Iterable) -> Iterable:
    for item in items or ():
        if isinstance(item, list):
            yield from _iter_samples(item)
        else:
            yield item


def _end_live_tries(samples: Iterable, args: Any) -> None:
    """The last chance for a live try still waiting on its grade (`--group-rm`, a wrap that came too late): its
    samples are logged, so it ends now (`../live/`)."""
    from probe.integrations.miles.live import LIVE

    LIVE.end_named(samples, args, is_last_chance=True)


def _get_run_id(args: Any) -> str | None:
    """The run this process writes into (a Harbor trial's event id is derived from it)."""
    return str(getattr(PROCESS.get_handle(args), "id", "") or "") or None


CAPTURE = RolloutCapture()


def _fail_open(hook: Callable[..., None]) -> Callable[..., bool]:
    """A Miles hook: False always (Miles' own logging runs), never a raise, one warning."""
    warned = []

    @functools.wraps(hook)
    def call(*args: Any, **kwargs: Any) -> bool:
        try:
            hook(*args, **kwargs)
        except Exception:  # noqa: BLE001 -- fail open: the rollout loop never sees a Probe error
            if not warned:
                warned.append(True)
                logger.warning("Probe's Miles %s hook failed; Miles continues", hook.__name__, exc_info=True)
        return False

    call.add_arguments = add_hook_arguments
    return call


def make_log_samples(metric_paths: Mapping[str, str] | None = None) -> Callable[..., bool]:
    """`--custom-rollout-log-function-path`: `(rollout_id, fn_args, samples, extra_metrics, rollout_time)`.
    ``metric_paths`` adds per-sample metrics (`{"agent/turns": "metadata.agent_metrics.turns"}`)."""
    configured = dict(metric_paths or {})
    for name, path in configured.items():
        if not isinstance(name, str) or not name or not isinstance(path, str) or not path:
            raise ValueError(f"sample metric {name!r}: names and paths are non-empty strings")

    @_fail_open
    def log_samples(rollout_id: int, args: Any, samples: list, rollout_extra_metrics: Mapping | None = None,
                    rollout_time: float | None = None) -> bool:
        """Kept training samples, as `rollout` generator parts sealed at ``rollout_id``."""
        try:
            CAPTURE.log_train(rollout_id, args, list(samples or []), rollout_extra_metrics, configured)
        finally:
            MESSAGES.clear()  # the dump's stash served this call (D2)

    return log_samples


log_samples = make_log_samples()


@_fail_open
def log_eval_samples(rollout_id: int, args: Any, data: Mapping, extra_metrics: Mapping | None = None) -> bool:
    """`--custom-eval-rollout-log-function-path`: an eval pass's samples, per dataset."""
    try:
        CAPTURE.log_eval(rollout_id, args, data)
    finally:
        MESSAGES.clear()


@_fail_open
def log_dropped_samples(args: Any, all_samples: list, data_source: Any = None) -> bool:
    """`--rollout-all-samples-process-path`: every group, dropped ones included (sync mode only)."""
    CAPTURE.stash_dropped(all_samples)
