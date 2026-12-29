"""The verl trainer methods Probe wraps (RL plan §6.5, D33), one family per way verl holds a batch: the V1 trainer
(rows in the TransferQueue, `trainer.use_v1=True`, the default), the legacy `RayPPOTrainer` and the trainers built
on it (one-step-off), the fully async trainer (steps are weight versions) and its rollouter (validation only); plus
the V1 replay buffer's group evictions. Class-level wraps in the recording process only, installed when its session
starts, on the module classes and on the class Ray builds for an actor; each fails open. Line refs are
`verl-project/verl@b17218ba58a6`. Why: DESIGN.md."""

from __future__ import annotations

import asyncio
import functools
import inspect
import os
import sys
import threading
from collections import deque
from collections.abc import Callable, Iterable, Iterator
from typing import Any

from probe.generated.samples.samples import to_context_limit
from probe.sdk.catalog.environments import RunEnvironments, count_tasks
from probe.sdk.run.samples.rollout import make_decode

from .. import _rl_owner
from .readers import (
    PromptFacts,
    ValidationPass,
    build_validation_rows,
    fetch_transfer_queue_rows,
    read_dataproto_rows,
    read_dataset_names,
    read_final_sessions,
    read_generated,
    read_generated_rollouts,
    read_prompt_facts,
    read_row_keys,
    read_versions,
)
from .rows import CRITIC_WARMUP_DROP, RowMapper, Split, VerlRow, make_sample_key
from .training import has_entropy_rows, stamp_update_batch
from .training.driver import (
    Stamp,
    build_entropy_points,
    get_logged_place,
    get_reduction,
    read_entropy_rows,
    read_transfer_queue_entropy,
    stamp_transfer_queue_batch,
)
from .training.plan import FULLY_ASYNC_UNLOGGED
from .wrapping import GUARD, guard

#: Marks a verl method Probe already wrapped (installs are idempotent).
WRAPPED_MARK = "__probe_verl_wrapped__"
#: The dataset column that names a row's environment (its reward function's selector).
DATA_SOURCE_COLUMN = "data_source"
#: verl method -> the `TrainerWraps` method that wraps it.
WRAPPERS = {
    "_update_actor": "_wrap_update",
    "_update_critic": "_wrap_critic_update",
    "_compute_old_log_prob": "_wrap_old_log_prob",
    "_save_checkpoint": "_wrap_checkpoint",
    "_validate": "_wrap_validation",
    "_maybe_log_val_generations": "_wrap_validation_texts",
    "_val_metrics_update": "_wrap_validation_metrics",
    "_get_gen_batch": "_wrap_generation_batch",
    "_streaming_generation_main": "_wrap_generation",
}
#: What Ray puts in the class it builds for an actor (`ray/actor.py` `_modify_class`): the class it was made from.
RAY_ACTOR_CLASS_MARK = "__ray_actor_class__"
#: The rollouter's running count of stale-dropped groups, copied onto every fully async batch
#: (`fully_async_policy/detach_utils.py:111-113`, `fully_async_rollouter.py:1166-1186`).
STALE_COUNT_KEY = "fully_async/count/dropped_stale_samples"
#: The V1 replay buffer (`trainer/ppo/v1/replay_buffer.py:64`, `ReplayBufferAsync` at :514 inherits its eviction).
REPLAY_BUFFER_MODULE = "verl.trainer.ppo.v1.replay_buffer"
#: verl's SFT trainer saves through `CheckpointHandler.save_checkpoint(step)`, not a trainer's `_save_checkpoint`
#: (`trainer/sft_trainer.py:443`, `utils/checkpoint/checkpoint_handler.py:90`).
SFT_CHECKPOINT_MODULE = "verl.utils.checkpoint.checkpoint_handler"
#: Groups a training poll evicted (`_evict_terminal_groups`, :345-381) and the sync sampler's discarded surplus
#: (`sample`, :494-500), by verl's metric name under `training/`, as seal drop reasons (`DropReason`).
EVICTION_DROPS = {
    "filter_groups/evicted_samples": "zero_variance",  # DAPO: one metric value across the whole group (:261-315)
    "rollout_failure/evicted_samples": "error",  # a session failed and the group is refilled (:330-334)
    "off_policy/evicted_samples": "stale",  # past `max_off_policy_threshold` (async, :520-530)
}
SURPLUS_DROPS = {"filter_groups/discarded_surplus_samples": "oversampling"}
#: The prefix verl gives the training partition's metrics (`_metrics_prefix`, :238-239).
TRAIN_METRICS_PREFIX = "training/"


class TrainerFamily:
    """How the wraps read one family of verl trainers: its class, the methods it defines that are wrapped, how a
    training batch becomes rows and how it numbers steps. Default: verl's `global_steps` is the step being trained
    (it trains on the weights of the step before) and the step a validation pass or checkpoint belongs to."""

    module = ""
    class_name = ""
    methods: tuple[str, ...] = ()

    def get_class(self) -> type | None:
        """The family's class when its module is already imported (never imports verl)."""
        module = sys.modules.get(self.module)
        found = getattr(module, self.class_name, None) if module is not None else None
        found = getattr(found, RAY_ACTOR_CLASS_MARK, found)  # a `@ray.remote` class (`fully_async_trainer.py:53`)
        return found if isinstance(found, type) else None

    def is_base_of(self, cls: type) -> bool:
        """``cls`` is the family's class or built on it. By name too: a Ray actor's process unpickles its own copy
        of the class (`fully_async_trainer.py:53`), which is not the one its module holds."""
        own = self.get_class()
        return any(base is own or (base.__module__, base.__qualname__) == (self.module, self.class_name)
                   for base in cls.__mro__)

    def get_train_step(self, trainer: Any) -> int:
        return int(trainer.global_steps)

    def is_pushing_weights(self, trainer: Any) -> bool:
        return True

    def get_checkpoint_step(self, trainer: Any) -> int:
        return int(trainer.global_steps)

    def get_eval_step(self, trainer: Any, capture: ValidationCapture) -> int | None:
        return int(trainer.global_steps)

    def is_critic_warmup(self, trainer: Any) -> bool:
        """The actor is not updated this step: verl trains the critic alone while `trainer.critic_warmup >
        global_steps` (`ray_trainer.py:1684`, `v1/trainer_base.py:608`, `separation/ray_trainer.py:646`)."""
        warmup = getattr(getattr(trainer.config, "trainer", None), "critic_warmup", 0) or 0
        return int(warmup) > int(trainer.global_steps)

    def get_total_steps(self, trainer: Any) -> int | None:
        total = getattr(trainer, "total_training_steps", None)
        return total if isinstance(total, int) else None

    def get_data_epoch(self, trainer: Any, step: int | None = None) -> int | None:
        """The 0-based pass over the train data step ``step`` (default: the one training now) drew its batch in, which
        an eval on that step's weights carries too (episodes C1); None: this family cannot say."""
        return None

    def read_train_rows(self, trainer: Any, batch: Any) -> list[VerlRow]:
        raise NotImplementedError

    def get_stale_count(self, batch: Any) -> Any:
        return None

    def watch_validation(self, trainer: Any, capture: ValidationCapture) -> Callable[[], None]:
        """Start collecting what the validation pass's prompts were; returns what puts things back."""
        return lambda: None

    def begin_validation(self, trainer: Any) -> None:
        """A validation pass starts, before it looks for a session."""

    def end_validation(self, trainer: Any, status: str) -> None:
        """A validation pass ended (``status``: how), after it was recorded."""

    def end_generation(self, trainer: Any, status: str) -> None:
        """The trainer's generation loop ended (``status``: how)."""

    # -- per-sample training metrics (`training/`) ----------------------------------------------------------
    #: `actor/entropy` folds per old-log-prob pass, then over the log's passes (`build_entropy_points`).
    is_entropy_per_mini_step = False

    def stamp_actor(self, trainer: Any, batch: Any, step: int, keys: list[str]) -> Stamp | None:
        """Stamp the actor's training batch with the row ids and ``step``'s facts; None: this family sends none."""
        return None

    def stamp_critic(self, trainer: Any, batch: Any) -> Callable[[], None] | None:
        """Stamp the critic's training batch (D4); returns what takes it off, None: no critic rows."""
        return None

    def read_entropy(self, trainer: Any, batch: Any, kept: list[tuple[float, float]] | None) -> Any:
        """Each real row's (entropy sum, tokens) from the step's old-log-prob pass; ``kept``: what the
        `_compute_old_log_prob` wrap read off the pass's output."""
        return kept

    def get_unsupported(self, trainer: Any) -> dict[str, str]:
        """What this family adds to the training plan's unsupported keys."""
        return {}


class DataProtoFamily(TrainerFamily):
    """`RayPPOTrainer` (`trainer/ppo/ray_trainer.py:285`) and trainers built on it (`OneStepOffRayTrainer`): the
    whole batch is a `DataProto` in this process."""

    module = "verl.trainer.ppo.ray_trainer"
    class_name = "RayPPOTrainer"
    methods = ("_update_actor", "_update_critic", "_save_checkpoint", "_validate", "_maybe_log_val_generations",
               "_val_metrics_update", "_get_gen_batch", "_compute_old_log_prob")

    def read_train_rows(self, trainer: Any, batch: Any) -> list[VerlRow]:
        return read_dataproto_rows(batch)

    def get_data_epoch(self, trainer: Any, step: int | None = None) -> int | None:
        """`fit`'s `epoch` (a local, logged as `training/epoch`, `ray_trainer.py:1768`) by verl's own resume formula,
        `global_steps // len(train_dataloader)` over the steps done (`:1432`): step g (1-based) trains the g-th
        batch drawn. Step 0 (the eval before training) trained none: none. A step that may draw several batches
        (DAPO's `filter_groups`) has no such count: none."""
        filter_groups = getattr(getattr(getattr(trainer, "config", None), "algorithm", None), "filter_groups", None)
        if filter_groups is not None and getattr(filter_groups, "enable", False):
            return None
        try:
            size = len(trainer.train_dataloader)
        except Exception:  # noqa: BLE001 -- no dataloader length: no epoch
            return None
        step = self.get_train_step(trainer) if step is None else step
        return (step - 1) // size if isinstance(size, int) and size > 0 and step >= 1 else None

    def stamp_actor(self, trainer: Any, batch: Any, step: int, keys: list[str]) -> Stamp | None:
        clear = stamp_update_batch(trainer, batch, step, keys)  # the legacy path S0 proved (T3)
        return Stamp(clear, step) if clear is not None else None

    def stamp_critic(self, trainer: Any, batch: Any) -> Callable[[], None] | None:
        """The critic's batch stamped with the keys the actor's update records next (its `uid` column alone)."""
        step = self.get_train_step(trainer)
        return stamp_update_batch(trainer, batch, step, read_row_keys(batch, step), role="critic")

    def watch_validation(self, trainer: Any, capture: ValidationCapture) -> Callable[[], None]:
        """Keep each generated batch's rows from the rollout manager `_validate` calls (`ray_trainer.py:640`), on the
        instance for the pass only: their weight versions (`max_global_steps`, `agent_loop.py:1210-1223`), live keys
        and stop reasons (`live.stamp_output`; with colocated scoring the batch is the only place the key reaches).
        verl's `auto_await` (`utils/ray_utils.py:97-139`) reads its caller's frame to pick sync or async, so an async
        caller is handed a coroutine as before."""
        manager = getattr(trainer, "async_rollout_manager", None)
        if manager is None:
            return lambda: None
        original = manager.generate_sequences

        def keep(output: Any) -> Any:
            try:
                capture.keep_generated(output)
            except Exception:  # noqa: BLE001 -- fail open: no version (the rollouter's pass is not recorded), no links
                pass
            return output

        def generate_sequences(*args: Any, **kwargs: Any) -> Any:
            if sys._getframe(1).f_code.co_flags & inspect.CO_COROUTINE:
                async def generate_awaited() -> Any:
                    return keep(await original(*args, **kwargs))

                return generate_awaited()
            return keep(original(*args, **kwargs))

        return patch_for_pass(manager, "generate_sequences", generate_sequences)


class FullyAsyncFamily(DataProtoFamily):
    """`FullyAsyncTrainer` (`fully_async_policy/fully_async_trainer.py:53-54`, a Ray actor class: the module holds Ray's
    wrapper, the actor process an instance of a subclass of the class itself): `global_steps` counts mini-steps; the
    step is the weight version an update makes (`current_param_version` + 1, `:676-688`), which is also where its
    metrics and checkpoints go (`:783-786`, `:917-926`). Validation runs in the rollouter process: not recorded."""

    module = "verl.experimental.fully_async_policy.fully_async_trainer"
    class_name = "FullyAsyncTrainer"
    methods = ("_save_checkpoint",)

    def get_train_step(self, trainer: Any) -> int:
        return int(trainer.current_param_version) + 1

    def is_pushing_weights(self, trainer: Any) -> bool:
        """Weights are pushed once every `trigger_parameter_sync_step` updates (`:684-688`, `:700-701`)."""
        return int(trainer.local_trigger_step) >= int(trainer.trigger_parameter_sync_step)

    def get_checkpoint_step(self, trainer: Any) -> int:
        return int(trainer.current_param_version)

    def get_total_steps(self, trainer: Any) -> int | None:
        total = getattr(trainer, "total_train_steps", None)
        return total if isinstance(total, int) else None

    def get_data_epoch(self, trainer: Any, step: int | None = None) -> int | None:
        """Its samples were drawn by the rollouter, in another process and ahead of this step: none."""
        return None

    def get_stale_count(self, batch: Any) -> Any:
        return (getattr(batch, "meta_info", None) or {}).get(STALE_COUNT_KEY)

    is_entropy_per_mini_step = True

    def stamp_actor(self, trainer: Any, batch: Any, step: int, keys: list[str]) -> Stamp | None:
        """At the step verl LOGS the mini-step's metrics (`driver.get_logged_place`), which is one step past the one
        that consumed its samples for a cycle's last mini-step (T2c finding 3)."""
        place = get_logged_place(trainer)
        clear = stamp_update_batch(trainer, batch, place.step, keys, place=place)
        return Stamp(clear, place.step) if clear is not None else None

    def stamp_critic(self, trainer: Any, batch: Any) -> Callable[[], None] | None:
        """At the step verl logs the mini-step's `critic/*` metrics: the actor's place (`fit_step` trains the critic,
        then the actor, before either moves the counters; T11)."""
        place = get_logged_place(trainer)
        return stamp_update_batch(trainer, batch, place.step, read_row_keys(batch, self.get_train_step(trainer)),
                                  role="critic", place=place)  # fmt: skip

    def get_unsupported(self, trainer: Any) -> dict[str, str]:
        return dict(FULLY_ASYNC_UNLOGGED)


class RollouterFamily(DataProtoFamily):
    """`FullyAsyncRollouter` (`fully_async_policy/fully_async_rollouter.py:329-330`, a Ray actor built on
    `RayPPOTrainer`): it generates and validates in its own process (`do_validate`, :648-653). Its `global_steps`
    counts samples, so a validation pass is placed at the weight version its responses were generated with, the one
    the trainer logs the pass's metrics at (`update_weights(global_steps=current_param_version)` then
    `_fit_validate`, `fully_async_trainer.py:734-736, 812-830`). Of the wrapped methods it defines only its generation
    loop, whose end finishes its session once no validation pass runs (N1)."""

    module = "verl.experimental.fully_async_policy.fully_async_rollouter"
    class_name = "FullyAsyncRollouter"
    #: Its generation loop (:1017), awaited by its `fit` (:1076-1111): its end is the session's (`RollouterEnd`).
    methods = ("_streaming_generation_main",)

    def begin_validation(self, trainer: Any) -> None:
        from .verl import ROLLOUTER_END

        ROLLOUTER_END.begin_pass(trainer)

    def end_validation(self, trainer: Any, status: str) -> None:
        from .verl import ROLLOUTER_END

        ROLLOUTER_END.end_pass(status)

    def end_generation(self, trainer: Any, status: str) -> None:
        from .verl import ROLLOUTER_END

        ROLLOUTER_END.end_generation(status)

    def get_eval_step(self, trainer: Any, capture: ValidationCapture) -> int | None:
        return max(capture.versions) if capture.versions else None

    def get_total_steps(self, trainer: Any) -> int | None:
        return None

    def get_data_epoch(self, trainer: Any, step: int | None = None) -> int | None:
        return None



class TransferQueueFamily(TrainerFamily):
    """The V1 `PPOTrainer` (`trainer/ppo/v1/trainer_base.py:114`; `sync`, `colocate_async`, `separate_async`): a
    batch is keys and tags, its rows live in the TransferQueue until the step clears them (`:512`)."""

    module = "verl.trainer.ppo.v1.trainer_base"
    class_name = "PPOTrainer"
    methods = ("_update_actor", "_update_critic", "_save_checkpoint", "_validate", "_maybe_log_val_generations",
               "_val_metrics_update")

    def read_train_rows(self, trainer: Any, batch: Any) -> list[VerlRow]:
        import transfer_queue

        return fetch_transfer_queue_rows(batch, transfer_queue.kv_batch_get)

    def stamp_actor(self, trainer: Any, batch: Any, step: int, keys: list[str]) -> Stamp | None:
        import transfer_queue

        clear = stamp_transfer_queue_batch(trainer, batch, step, keys, transfer_queue.kv_batch_put)
        return Stamp(clear, step) if clear is not None else None

    def stamp_critic(self, trainer: Any, batch: Any) -> Callable[[], None] | None:
        """The critic trains on the step's `KVBatchMeta` before the actor's update records it (`trainer_base.py:1817`):
        its rows' keys as the recorder names them, the row ids in the TransferQueue (T11)."""
        import transfer_queue

        step = self.get_train_step(trainer)
        keys = [make_sample_key(Split.TRAIN, step, row) for row in self.read_train_rows(trainer, batch)]
        return stamp_transfer_queue_batch(trainer, batch, step, keys, transfer_queue.kv_batch_put, role="critic")

    def read_entropy(self, trainer: Any, batch: Any, kept: list[tuple[float, float]] | None) -> Any:
        """Read at the update from the TransferQueue, where the old-log-prob pass left `entropy` (T2c)."""
        import transfer_queue

        if not has_entropy_rows(trainer.config):
            return None
        return read_transfer_queue_entropy(batch, transfer_queue.kv_batch_get)


    def watch_validation(self, trainer: Any, capture: ValidationCapture) -> Callable[[], None]:
        """`_validate` gives each validation batch dict its uids in place (`:1048-1052`): a loader that remembers
        the dicts it hands out reads them afterwards."""
        buffer = trainer.replay_buffer
        sample = buffer.sample

        def call_sample(*args: Any, **kwargs: Any) -> Any:
            """The keys the pass sampled (`:1074-1076`): each final response's session, should its loop's carried key
            be gone (a colocated reward that replaced `reward_extra_info`)."""
            result = sample(*args, **kwargs)
            try:
                capture.keep_sampled(result[0].keys)
            except Exception:  # noqa: BLE001 -- fail open: no sessions, the carried keys alone link
                pass
            return result

        restore_sample = patch_for_pass(buffer, "sample", call_sample)
        try:
            restore_loader = patch_for_pass(trainer, "val_dataloader",
                                            RecordingLoader(trainer.val_dataloader, capture))
        except BaseException:
            restore_sample()
            raise

        def restore() -> None:
            try:
                restore_loader()
            finally:
                restore_sample()

        return restore


def patch_for_pass(owner: Any, name: str, replacement: Any) -> Callable[[], None]:
    """Set ``owner.<name>`` to ``replacement`` for one pass. The undo puts back what was there (or drops an instance
    attribute that only shadowed the class's), and only while the attribute is still ``replacement``, so it never
    undoes someone else's later patch."""
    had_own = name in getattr(owner, "__dict__", {})
    original = getattr(owner, name)
    setattr(owner, name, replacement)

    def restore() -> None:
        if getattr(owner, "__dict__", {}).get(name) is not replacement:
            return
        if had_own:
            setattr(owner, name, original)
        else:
            delattr(owner, name)

    return restore


#: Most specific first: a fully async trainer and its rollouter are also `RayPPOTrainer`s.
FAMILIES: tuple[TrainerFamily, ...] = (FullyAsyncFamily(), RollouterFamily(), DataProtoFamily(), TransferQueueFamily())


class ValidationCapture:
    """One `_validate()` call: what verl handed out, and the dataset facts of its prompts."""

    def __init__(self) -> None:
        self.validation = ValidationPass()
        self.prompts: dict[str, PromptFacts] = {}
        self.batch_dicts: list[Any] = []
        self.versions: list[int] = []
        self._rows: int | None = None

    def keep_texts(self, inputs: Any, outputs: Any, scores: Any) -> None:
        self.validation.inputs, self.validation.outputs, self.validation.scores = (
            list(inputs), list(outputs), list(scores))

    def keep_metrics_inputs(self, data_sources: Any, uids: Any, reward_extras: Any, turns: Any) -> None:
        validation = self.validation
        validation.data_sources, validation.uids, validation.turns = list(data_sources), list(uids), list(turns)
        validation.reward_extras = dict(reward_extras or {})

    def keep_prompts(self, batch: Any) -> None:
        """A `DataProto` validation batch's dataset facts by uid (`_get_gen_batch`, `ray_trainer.py:626`), and its
        size: the generated batch's rows past it are padding (`ray_trainer.py:638-640`)."""
        self.prompts.update(read_prompt_facts(batch.non_tensor_batch))
        self._rows = len(batch.non_tensor_batch["uid"])  # every row has one (`ray_trainer.py:608-611`)

    def keep_generated(self, batch: Any) -> None:
        """A generated `DataProto`'s weight versions (padding rows carry none), and its real rows' live keys and stop
        reasons, in the order `_validate` lists them."""
        self.versions += read_versions(batch)
        keys, reasons = read_generated(batch, self._rows)
        self.validation.live_keys += keys
        self.validation.stop_reasons += reasons
        self.validation.rollouts += read_generated_rollouts(batch, self._rows)
        self._rows = None

    def keep_sampled(self, keys: Any) -> None:
        """V1: the TransferQueue keys one validation batch sampled."""
        self.validation.sessions += read_final_sessions(list(keys))

    def get_prompts(self) -> dict[str, PromptFacts]:
        for batch in self.batch_dicts:
            self.prompts.update(read_prompt_facts(batch))
        return self.prompts


class RecordingLoader:
    """A validation dataloader that hands out the same batch dicts and remembers them."""

    def __init__(self, loader: Any, capture: ValidationCapture) -> None:
        self._loader = loader
        self._capture = capture

    def __iter__(self) -> Iterator[Any]:
        for batch in self._loader:
            if isinstance(batch, dict):
                self._capture.batch_dicts.append(batch)
            yield batch

    def __len__(self) -> int:
        return len(self._loader)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._loader, name)


def get_family(trainer: Any) -> TrainerFamily | None:
    for family in FAMILIES:
        if family.is_base_of(type(trainer)):
            return family
    return None


def find_actor_classes() -> list[type]:
    """The classes Ray built in this process for trainer actors (`ray/actor.py` `_modify_class`): each holds its own
    copy of every method (Ray's tracing wrap, `ray/util/tracing/tracing_helper.py` `_inject_tracing_into_class`),
    and those copies are what the actor runs, so a wrap on the module class never fires there."""
    found: list[type] = []
    seen: set[type] = set()
    todo = [cls for family in FAMILIES if (cls := family.get_class()) is not None]
    while todo:
        for sub in todo.pop().__subclasses__():
            if sub in seen:
                continue
            seen.add(sub)
            todo.append(sub)
            if RAY_ACTOR_CLASS_MARK in vars(sub):
                found.append(sub)
    return found


class TrainerWraps:
    """The wraps, bound to the session that records (``get_session`` returns it, or None to record nothing)."""

    def __init__(self, get_session: Callable[[], Any]) -> None:
        self._get_session = get_session
        self._local = threading.local()
        self._validations: dict[int, ValidationCapture] = {}
        #: By trainer: each row's (entropy sum, tokens) from its last old-log-prob pass, sent with the step's keys.
        self._entropy: dict[int, list[tuple[float, float]] | None] = {}
        #: The last train generation batches' `dataset_name` columns by uid (`read_dataset_names`).
        self._dataset_names: deque[dict[str, Any]] = deque(maxlen=16)

    def install(self) -> list[str]:
        """Wrap each imported family class's methods, each Ray actor class's copies of them, and the V1 replay
        buffer's evictions, once. Returns what was wrapped now."""
        wrapped = []
        for family in FAMILIES:
            cls = family.get_class()
            if cls is not None:
                wrapped += self._wrap_methods(cls, family.methods)
        for cls in find_actor_classes():
            names = [name for family in FAMILIES if family.is_base_of(cls) for name in family.methods]
            wrapped += self._wrap_methods(cls, dict.fromkeys(names))
        buffer = getattr(sys.modules.get(REPLAY_BUFFER_MODULE), "ReplayBuffer", None)
        if isinstance(buffer, type):
            wrapped += self._wrap_buffer(buffer, "_evict_terminal_groups", EVICTION_DROPS, lambda result: result[3])
            wrapped += self._wrap_buffer(buffer, "sample", SURPLUS_DROPS, lambda result: result[1])
        handler = getattr(sys.modules.get(SFT_CHECKPOINT_MODULE), "CheckpointHandler", None)
        if isinstance(handler, type):
            wrapped += self._wrap_sft_checkpoint(handler)
        return wrapped

    def _wrap_sft_checkpoint(self, cls: type) -> list[str]:
        """An SFT save stamps `global_step_{step}` with the run's attempt (`_rl_owner.stamp_checkpoint`), so a resume
        from it reopens that run, as a PPO save does. From the process with the session (SFT's logging rank, which
        under pipeline parallelism is not global rank 0), before the save into a folder that already exists (an
        older attempt's stamp must not outlive this save) and after it."""
        original = vars(cls).get("save_checkpoint")
        if not callable(original) or getattr(original, WRAPPED_MARK, False):
            return []

        @functools.wraps(original)
        def call_save(handler: Any, *args: Any, **kwargs: Any) -> Any:
            step = kwargs.get("step", args[0] if args else None)
            # Probe's work before and after verl's save, never around it (D32).
            session = guard(self._get_session)
            folder = os.path.join(str(getattr(handler, "default_local_dir", "")), f"global_step_{step}")
            if session is not None and step is not None and os.path.isdir(folder):
                _rl_owner.stamp_checkpoint(session.run, folder)  # never raises
            result = original(handler, *args, **kwargs)
            if session is not None and step is not None:
                _rl_owner.stamp_checkpoint(session.run, folder)
            return result

        setattr(call_save, WRAPPED_MARK, True)
        setattr(cls, "save_checkpoint", call_save)
        return [f"{cls.__name__}.save_checkpoint"]

    def _wrap_buffer(self, cls: type, name: str, reasons: dict[str, str],
                     get_metrics: Callable[[Any], Any]) -> list[str]:
        """A replay buffer method whose returned metrics count the training groups it threw away: each count, by
        reason, goes to the seal of the step it was sampling for (its `global_steps`)."""
        original = vars(cls).get(name)
        if not callable(original) or getattr(original, WRAPPED_MARK, False):
            return []

        @functools.wraps(original)
        def call_buffer(buffer: Any, global_steps: Any, partition_id: Any, *args: Any, **kwargs: Any) -> Any:
            result = original(buffer, global_steps, partition_id, *args, **kwargs)
            session = self._get_session()
            if session is not None and partition_id == "train":
                session.guard.call("a group drop", self._record_drops, session, global_steps, reasons,
                                   get_metrics, result)
            return result

        setattr(call_buffer, WRAPPED_MARK, True)
        setattr(cls, name, call_buffer)
        return [f"{cls.__name__}.{name}"]

    @staticmethod
    def _record_drops(session: Any, step: Any, reasons: dict[str, str], get_metrics: Callable[[Any], Any],
                      result: Any) -> None:
        metrics = get_metrics(result) or {}
        for name, reason in reasons.items():
            session.recorder.add_drops(int(step), reason, metrics.get(TRAIN_METRICS_PREFIX + name))

    def _wrap_methods(self, cls: type, names: Iterable[str]) -> list[str]:
        """Wrap each method where ``cls`` finds it, on ``cls``: its own, or the one it inherits."""
        wrapped = []
        for name in names:
            original = next((vars(base)[name] for base in cls.__mro__ if name in vars(base)), None)
            if not callable(original) or getattr(original, WRAPPED_MARK, False):
                continue
            wrapper = getattr(self, WRAPPERS[name])(original)
            setattr(wrapper, WRAPPED_MARK, True)
            setattr(cls, name, wrapper)
            wrapped.append(f"{cls.__name__}.{name}")
        return wrapped

    # -- training ----------------------------------------------------------------------------------------
    def _wrap_update(self, original: Callable) -> Callable:
        @functools.wraps(original)
        def call_update_actor(trainer: Any, batch: Any, *args: Any, **kwargs: Any) -> Any:
            session, family = self._get_recording(trainer, "_update_actor")
            if session is None:
                return original(trainer, batch, *args, **kwargs)
            recorded = session.guard.call("a training batch", self._record_batch, session, family, trainer, batch)
            step, keys = recorded if recorded is not None else (None, None)
            clear = None
            kept = self._entropy.pop(id(trainer), None)
            stamp = None
            if keys is not None:
                stamp = session.training_guard.call("per-sample training metrics", family.stamp_actor, trainer, batch,
                                                    step, keys)  # fmt: skip
            if stamp is not None:
                clear = stamp.clear
                session.training_guard.call("per-sample entropy", self._send_entropy, session, family, trainer, batch,
                                            stamp.step, keys, kept)  # fmt: skip
            try:
                with self._mark_inside("_update_actor"):
                    result = original(trainer, batch, *args, **kwargs)
            finally:
                if clear is not None:
                    session.training_guard.call("per-sample training metrics", clear)
            if isinstance(step, int):
                session.guard.call("a commit", self._commit, session, family, trainer, step)
            return result

        return call_update_actor

    def _wrap_critic_update(self, original: Callable) -> Callable:
        @functools.wraps(original)
        def call_update_critic(trainer: Any, batch: Any, *args: Any, **kwargs: Any) -> Any:
            session, family = self._get_recording(trainer, "_update_critic")
            if session is None:
                return original(trainer, batch, *args, **kwargs)
            clear = None
            is_warmup = session.guard.call("the critic warmup", family.is_critic_warmup, trainer)
            if not is_warmup:  # the critic's rows, beside the actor's (D4)
                clear = session.training_guard.call("per-sample training metrics", family.stamp_critic, trainer,
                                                    batch)  # fmt: skip
            try:
                with self._mark_inside("_update_critic"):
                    result = original(trainer, batch, *args, **kwargs)
            finally:
                if clear is not None:
                    session.training_guard.call("per-sample training metrics", clear)
            if is_warmup:
                session.guard.call("a critic warmup batch", self._record_warmup, session, family, trainer, batch)
            return result

        return call_update_critic

    def _wrap_old_log_prob(self, original: Callable) -> Callable:
        @functools.wraps(original)
        def call_compute_old_log_prob(trainer: Any, batch: Any, *args: Any, **kwargs: Any) -> Any:
            result = original(trainer, batch, *args, **kwargs)
            session, family = self._get_recording(trainer, "_compute_old_log_prob")
            if session is not None:  # a `DataProto` pass (legacy, fully async); V1's is read at the update
                rows = session.training_guard.call("per-sample entropy", self._read_entropy, trainer, batch, result)
                # Always replace: a warmup step leaves its rows unsent, and a failed read must never resend them
                # under the next step's keys.
                self._entropy[id(trainer)] = rows
            return result

        return call_compute_old_log_prob

    @staticmethod
    def _read_entropy(trainer: Any, batch: Any, result: Any) -> list[tuple[float, float]] | None:
        """Each row's entropy from the pass, when the run's `actor/entropy` folds as its rows rebuild it."""
        return read_entropy_rows(batch, result) if has_entropy_rows(trainer.config) else None

    @staticmethod
    def _send_entropy(session: Any, family: TrainerFamily, trainer: Any, batch: Any, step: int, keys: list[str],
                      kept: list[tuple[float, float]] | None) -> None:  # fmt: skip
        """`actor/entropy` rows at ``step`` (where the stamp put the step's rows) under the recorder's keys."""
        rows = family.read_entropy(trainer, batch, kept)
        if rows is None:
            return
        points = build_entropy_points(step, keys, rows, get_reduction(trainer.config), family.is_entropy_per_mini_step)
        if points:
            session.samples.log_metrics_many(points)

    def _wrap_checkpoint(self, original: Callable) -> Callable:
        @functools.wraps(original)
        def call_save_checkpoint(trainer: Any, *args: Any, **kwargs: Any) -> Any:
            session, family = self._get_recording(trainer, "_save_checkpoint")
            if session is None:
                return original(trainer, *args, **kwargs)
            with self._mark_inside("_save_checkpoint"):
                result = original(trainer, *args, **kwargs)
            session.guard.call("a checkpoint", self._record_checkpoint, session, family, trainer)
            return result

        return call_save_checkpoint

    # -- validation --------------------------------------------------------------------------------------
    def _wrap_validation(self, original: Callable) -> Callable:
        @functools.wraps(original)
        def call_validate(trainer: Any, *args: Any, **kwargs: Any) -> Any:
            family = get_family(trainer) if "_validate" not in self._get_inside() else None  # the outer call only
            if family is not None:
                guard(family.begin_validation, trainer)
            status = "failed"
            try:
                result = self._run_validation(original, trainer, *args, **kwargs)
                status = "completed"
                return result
            finally:
                if family is not None:
                    guard(family.end_validation, trainer, status)

        return call_validate

    def _run_validation(self, original: Callable, trainer: Any, *args: Any, **kwargs: Any) -> Any:
        """One validation pass, recorded when this call records (`_get_recording`)."""
        session, family = self._get_recording(trainer, "_validate")
        if session is None:
            return original(trainer, *args, **kwargs)
        capture = ValidationCapture()
        self._validations[id(trainer)] = capture
        restore = session.guard.call("a validation pass", family.watch_validation, trainer, capture)
        try:
            with self._mark_inside("_validate"):
                result = original(trainer, *args, **kwargs)
        finally:
            self._validations.pop(id(trainer), None)
            if callable(restore):  # its own label: the guard warns once per label
                session.guard.call("undoing a validation watch", restore)
        session.guard.call("a validation pass", self._record_validation, session, family, trainer, capture)
        return result

    def _wrap_generation(self, original: Callable) -> Callable:
        @functools.wraps(original)
        async def call_generation(trainer: Any, *args: Any, **kwargs: Any) -> Any:
            status = "failed"
            try:
                result = await original(trainer, *args, **kwargs)
                status = "completed"
                return result
            finally:
                family = get_family(trainer)
                if family is not None:  # off the event loop: a finish waits on the outbox
                    try:
                        await asyncio.to_thread(guard, family.end_generation, trainer, status)
                    except Exception as exc:  # noqa: BLE001 -- no thread to run it on (an executor shut down)
                        GUARD.record_failure("the rollouter's end", exc)

        return call_generation

    def _wrap_validation_texts(self, original: Callable) -> Callable:
        @functools.wraps(original)
        def call_log_generations(trainer: Any, inputs: Any, outputs: Any, scores: Any, *args: Any,
                                      **kwargs: Any) -> Any:
            capture = self._validations.get(id(trainer))
            if capture is not None:
                self._guard_capture(capture.keep_texts, inputs, outputs, scores)
            return original(trainer, inputs, outputs, scores, *args, **kwargs)

        return call_log_generations

    def _wrap_validation_metrics(self, original: Callable) -> Callable:
        @functools.wraps(original)
        def call_update_metrics(trainer: Any, data_sources: Any, sample_uids: Any, reward_extra_infos_dict: Any,
                               sample_turns: Any, *args: Any, **kwargs: Any) -> Any:
            capture = self._validations.get(id(trainer))
            if capture is not None:
                self._guard_capture(capture.keep_metrics_inputs, data_sources, sample_uids, reward_extra_infos_dict,
                                    sample_turns)
            return original(trainer, data_sources, sample_uids, reward_extra_infos_dict, sample_turns, *args, **kwargs)

        return call_update_metrics

    def _wrap_generation_batch(self, original: Callable) -> Callable:
        @functools.wraps(original)
        def call_get_generation_batch(trainer: Any, batch: Any, *args: Any, **kwargs: Any) -> Any:
            capture = self._validations.get(id(trainer))
            if capture is not None:
                self._guard_capture(capture.keep_prompts, batch)
            elif (session := self._get_session()) is not None:
                session.guard.call("the dataset's names", self._keep_dataset_names, batch)
            return original(trainer, batch, *args, **kwargs)

        return call_get_generation_batch

    # -- inside ------------------------------------------------------------------------------------------
    def _guard_capture(self, keep: Callable[..., None], *args: Any) -> None:
        """Keep what verl hands a validation method, failing open (counted on the session's guard)."""
        session = self._get_session()
        if session is not None:
            session.guard.call("a validation pass", keep, *args)

    def _keep_dataset_names(self, batch: Any) -> None:
        if names := read_dataset_names(batch):
            self._dataset_names.append(names)

    def _read_train_rows(self, family: TrainerFamily, trainer: Any, batch: Any) -> list[VerlRow]:
        """The batch's rows, each with the `dataset_name` it was generated under when verl dropped the column."""
        rows = family.read_train_rows(trainer, batch)
        for row in rows:
            if row.dataset_name is None:
                row.dataset_name = next((names[row.uid] for names in self._dataset_names if row.uid in names), None)
        return rows

    def _get_recording(self, trainer: Any, name: str) -> tuple[Any, TrainerFamily]:
        """The session and family when this call records: never for a nested call of the same method."""
        session = self._get_session()
        family = get_family(trainer) if session is not None else None
        if session is None or family is None or name in self._get_inside():
            return None, None  # type: ignore[return-value]
        session.guard.call("the trainer", session.setup_trainer, trainer, family)
        return session, family

    def _record_batch(self, session: Any, family: TrainerFamily, trainer: Any, batch: Any) -> tuple[int, list[str]]:
        """The batch's rows, consumed by its step, and each row's sample key in batch order; a step whose batch could
        not be read is never sealed."""
        step = family.get_train_step(trainer)
        try:
            session.recorder.add_stale_drops(step, family.get_stale_count(batch))
            rows = self._read_train_rows(family, trainer, batch)
        except Exception:
            session.recorder.mark_failed(step)
            raise
        epoch = session.guard.call("the epoch", family.get_data_epoch, trainer)
        return step, session.recorder.record_train(step, rows, data_epoch=epoch)

    def _record_warmup(self, session: Any, family: TrainerFamily, trainer: Any, batch: Any) -> None:
        """A critic-warmup step's rows (read after the critic update, before the step clears them): generated,
        dropped from the actor's training."""
        step = family.get_train_step(trainer)
        try:
            rows = self._read_train_rows(family, trainer, batch)
        except Exception:
            session.recorder.mark_failed(step)
            raise
        epoch = session.guard.call("the epoch", family.get_data_epoch, trainer)
        session.recorder.record_dropped(step, rows, CRITIC_WARMUP_DROP, data_epoch=epoch)

    @staticmethod
    def _commit(session: Any, family: TrainerFamily, trainer: Any, step: int) -> None:
        session.recorder.commit(step, is_pushing_weights=family.is_pushing_weights(trainer))

    @staticmethod
    def _record_checkpoint(session: Any, family: TrainerFamily, trainer: Any) -> None:
        session.record_checkpoint(trainer, family.get_checkpoint_step(trainer))

    def _record_validation(self, session: Any, family: TrainerFamily, trainer: Any,
                           capture: ValidationCapture) -> None:
        step = family.get_eval_step(trainer, capture)
        if step is None:
            raise ValueError("a validation pass with no weight version: its step is unknown")
        try:
            rows = build_validation_rows(capture.validation, capture.get_prompts())
        except Exception:
            session.recorder.mark_failed(step)
            raise
        if rows:
            epoch = session.guard.call("the epoch", self._get_eval_epoch, family, trainer, step)
            session.recorder.record_eval(step, rows, data_epoch=epoch)
            session.training_guard.call("per-sample eval metrics", session.eval_points.log, step, rows,
                               capture.validation.reward_extras)

    @staticmethod
    def _get_eval_epoch(family: TrainerFamily, trainer: Any, step: int) -> int | None:
        """The pass behind the weights an eval at ``step`` reads; none while the critic warms up alone (the actor has
        not been updated yet, so its weights come from no pass)."""
        epoch = family.get_data_epoch(trainer, step)
        if epoch is None:
            return None  # a family that cannot say reads no warmup either
        return None if family.is_critic_warmup(trainer) else epoch

    def _get_inside(self) -> set[str]:
        inside = getattr(self._local, "names", None)
        if inside is None:
            inside = self._local.names = set()
        return inside

    def _mark_inside(self, name: str) -> _Inside:
        return _Inside(self._get_inside(), name)


class _Inside:
    """Marks a wrapped method as running on this thread, so a subclass calling `super()` records once."""

    def __init__(self, names: set[str], name: str) -> None:
        self._names, self._name = names, name

    def __enter__(self) -> None:
        self._names.add(self._name)

    def __exit__(self, *exc: Any) -> None:
        self._names.discard(self._name)


def build_mapper(trainer: Any, *, environments: RunEnvironments | None = None) -> RowMapper:
    """The row mapper for this trainer: its tokenizer decodes the text (`skip_special_tokens=True`, as verl's own
    dump) and, special tokens kept, the decoded turns (their chat-template reader needs the role markers);
    `data.max_response_length` tells a cut-off response, `rollout.max_model_len` the context limit (null, verl's
    default, leaves it to the engine process: not known here, so none is sent); ``environments`` registers each
    `data_source` (D9)."""
    import socket

    tokenizer = getattr(trainer, "tokenizer", None)
    decode = None
    if tokenizer is not None:
        def decode(ids: list[int]) -> str:
            return tokenizer.decode(ids, skip_special_tokens=True)

    config = getattr(trainer, "config", None)
    data = getattr(config, "data", None)
    limit = getattr(data, "max_response_length", None) if data is not None else None
    rollout = getattr(getattr(config, "actor_rollout_ref", None), "rollout", None)
    return RowMapper(
        decode=decode,
        decode_turns=make_decode(tokenizer) if tokenizer is not None else None,
        tokens_to_text=getattr(tokenizer, "convert_ids_to_tokens", None),
        max_response_length=int(limit) if isinstance(limit, int) else None,
        max_context_tokens=to_context_limit(getattr(rollout, "max_model_len", None)),
        host=socket.gethostname(),
        worker=f"pid:{os.getpid()}",
        environments=environments,
    )


def count_environment_tasks(trainer: Any) -> dict[str, dict[str, int]]:
    """Each `data_source`'s task count in the trainer's train and validation datasets (verl's data format names
    one per row, `utils/dataset/rl_dataset.py`)."""
    datasets = {"train": getattr(trainer, "train_dataset", None), "eval": getattr(trainer, "val_dataset", None)}
    return count_tasks(datasets, DATA_SOURCE_COLUMN)
