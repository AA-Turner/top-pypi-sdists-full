"""Global turn/segment batching with bounded RPC and environment concurrency."""

from __future__ import annotations

import asyncio
import copy
import hashlib
import heapq
import inspect
import logging
import math
import time
import uuid
import warnings
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field, replace
from functools import partial

import numpy as np

from river_client.client import (
    _IMAGE_PAD_TOKEN_CANDIDATES,
    _image_placeholder_token_id,
    _model_features,
    _model_input_lists,
    _sampling_transport,
    _submit_sampling_batch_async,
)
from river_client._subscription import default_shards
from river_client.images import ImageHandle
from river_client.renderers import Renderer
from river_client.sampling import (
    MAX_SAMPLING_BATCH,
    SamplingResultCollector,
    result_transport,
)
from river_client.types import (
    _ROUTING_CHUNKS_FEATURE,
    RiverError,
    _RoutingChunksUnsupported,
)

from .checkpoint import _capturing_group
from .config import (
    Budget,
    GroupCompletion,
    KVCache,
    Schedule,
    _budget_state,
    _integer,
)
from .env import (
    Env,
    ErrorAction,
    ErrorContext,
    ErrorOperation,
    InfrastructureError,
    Recover,
    TurnResult,
    _HandledToolError,
    _ToolErrorScope,
    _drop_trajectory,
    _tool_error_scope,
    elide_middle,
)
from .progress import Activities
from .requirements import _validate_top_logprobs
from .rendering import continuation_chunks, prompt_chunks, sample_stop, sampler_stops
from .trajectory import (
    _FrozenDict,
    Span,
    Trajectory,
    decode_state,
    encode_state,
    ensure_loaded,
    load_spans,
    has_generated,
    recover_routing_from_load,
    unloaded,
)
from . import _rust
from .blobs import UnloadedMessage, readable_messages, release_written


async def call(function, *args, **kwargs):
    """Adapt today's blocking primitives without one thread per trajectory."""
    if inspect.iscoroutinefunction(function):
        return await function(*args, **kwargs)
    return await asyncio.to_thread(function, *args, **kwargs)


class _RolloutStopped(Exception):
    pass


def _image_placeholder(tokenizer):
    """Return a multimodal tokenizer's image placeholder as ``(id, text)``.

    Returns ``(None, None)`` for a text-only tokenizer, in which the client
    resolver finds no placeholder.
    """
    convert = getattr(tokenizer, "convert_tokens_to_ids", None)
    if not callable(convert):
        return None, None
    try:
        token_id = _image_placeholder_token_id(tokenizer)
    except ValueError:
        return None, None
    for text in _IMAGE_PAD_TOKEN_CANDIDATES:  # the candidate the resolver matched
        try:
            if convert(text) == token_id:
                return token_id, text
        except (KeyError, ValueError):
            continue
    return token_id, None


def _message_texts(messages):
    """Yield the free text of chat messages that renderers render.

    String content, text parts, thinking parts and ``reasoning_content``:
    DeepSeek V4.1's renderer refuses the image placeholder in any of them,
    including the reasoning of past assistant turns.
    """
    for message in messages:
        reasoning = message.get("reasoning_content")
        if isinstance(reasoning, str):
            yield reasoning
        content = message.get("content")
        if isinstance(content, str):
            yield content
        elif isinstance(content, list):
            for part in content:
                if not isinstance(part, dict):
                    continue
                for key in ("text", "thinking"):
                    if isinstance(part.get(key), str):
                        yield part[key]


class _PrioritySlots:
    """Bound whole trajectories without making older reservations wait behind newer ones."""

    def __init__(self, capacity):
        self.available = capacity
        self.waiters = []
        self.counter = 0

    def _wake(self):
        while self.available and self.waiters:
            future = heapq.heappop(self.waiters)[2]
            if not future.done():
                self.available -= 1
                future.set_result(None)

    @asynccontextmanager
    async def hold(self, priority):
        future = asyncio.get_running_loop().create_future()
        heapq.heappush(self.waiters, (priority, self.counter, future))
        self.counter += 1
        self._wake()
        try:
            await future
        except BaseException:
            # Cancellation after a grant must return its reserved permit too.
            if not future.cancelled():
                self.available += 1
            self._wake()
            raise
        try:
            yield
        finally:
            self.available += 1
            self._wake()


@dataclass
class CompletedGroup:
    """Rollout trajectories collected for one dataset row.

    Attributes:
        id: Group identifier.
        row: Source dataset row.
        trajectories: Completed or truncated member trajectories.
        final: Whether this group has no further members to emit.
        closed_by_deadline: Whether the group's token deadline ended collection.
        wait_seconds: Time spent waiting for the group to complete.
    """

    id: str
    row: object
    trajectories: list[Trajectory]
    final: bool = True
    closed_by_deadline: bool = False
    wait_seconds: float = 0.0


@dataclass
class _Member:
    seed: int
    traj: Trajectory | None = None
    env: Env | None = None
    stop: asyncio.Event = field(default_factory=asyncio.Event)
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    cause: str | None = None
    recovery_state: object = None
    # Loaded from a checkpoint but not yet restored into a live environment.
    restore_pending: bool = False
    started: float | None = None
    # Per-turn state of a live rollout, dropped when its run of turns ends.
    prompt: _Prompt | None = None
    history: _History | None = None
    budget: Budget | None = None
    # Persist ``budget`` in checkpoints whenever Env overrides ``budget_for``
    # (even if the resolved cap equals engine.budget) or when restored with one.
    save_budget: bool = False


@dataclass
class _Prompt:
    """The current run's model input, kept between a rollout's turns.

    A turn adds a span or two to a context that is tens of thousands of tokens
    long, so the chunks already read from the trajectory are reused and only
    the new spans are read. Text chunks hold the spans' own read-only int32
    arrays, not lists: a Python int list costs eight times their bytes for
    every live rollout. The spans covered are remembered by identity: a run
    change or replaced spans start over.
    """

    run: int
    spans: list[Span] = field(default_factory=list)
    chunks: list[dict] = field(default_factory=list)

    def current(self, traj):
        spans = [s for s in traj.spans if s.run == traj.run]
        if (
            self.run != traj.run
            or len(spans) < len(self.spans)
            or any(a is not b for a, b in zip(self.spans, spans))
        ):
            self.run, self.spans, self.chunks = traj.run, [], []
        for span in spans[len(self.spans) :]:
            self.chunks.extend(span._chunk_arrays())
            self.spans.append(span)
        return list(self.chunks)


@dataclass
class _History:
    """Deep copies of a rollout's messages, kept between its turns.

    ``Env.on_turn`` must leave the history it is given alone, however deeply
    it reaches; the engine compares the messages after the call with these
    copies. Only messages appended since the last turn are copied, so a turn
    costs its new messages rather than the whole conversation, and the
    comparison runs in C, meeting the same string objects on both sides. The
    messages copied are remembered by identity: a run change or a replaced
    message starts over. A written message is immutable (``WrittenMessage``),
    so it is kept as it is, not copied: a rollout's history is held once.
    """

    run: int
    sources: list = field(default_factory=list)
    copies: list = field(default_factory=list)

    def current(self, traj):
        messages = traj.messages
        if (
            self.run != traj.run
            or len(messages) < len(self.sources)
            or any(a is not b for a, b in zip(self.sources, messages))
        ):
            self.run, self.sources, self.copies = traj.run, [], []
        added = messages[len(self.sources) :]
        self.sources.extend(added)
        self.copies.extend(
            message
            if isinstance(message, (_FrozenDict, UnloadedMessage))
            else copy.deepcopy(message)
            for message in added
        )
        return self.copies


@dataclass
class _Group:
    id: str
    row: object
    members: list[_Member]
    completion: GroupCompletion
    priority: int = 0
    admission_order: int = 0
    changed: asyncio.Event = field(default_factory=asyncio.Event)
    elapsed: float = 0.0
    quorum_elapsed: float | None = None
    quorum_tokens: list[int] = field(default_factory=list)
    emitted: set[int] = field(default_factory=set)
    closed: bool = False
    finished: bool = False
    task: asyncio.Task | None = None
    started: float | None = None


@dataclass
class _Request:
    member: _Member
    cap: int
    future: asyncio.Future
    prompt: list[dict]
    seed: int
    expected_length: int
    images: bool
    priority: float
    queued_at: float = field(default_factory=time.monotonic)
    # Sample this request with exactly this policy, in any sampling policy:
    # a request that must match an earlier span's weights (an extra sample
    # for a datum already sampled), not a turn.
    pin: str | None = None
    # ``routing_start`` of the request when the engine stores routing in
    # chunks (``Trajectory.routing_start``); None captures the whole sequence.
    routing_start: int | str | None = None

    @property
    def pinned_policy_id(self):
        for span in self.member.traj.spans:
            if span.kind == "generated":
                return None if span.policy_version is None else span.policy_version.id
        return None

    @property
    def previous_policy_id(self):
        for span in reversed(
            self.member.traj.spans[self.member.traj._kv_cache_start :]
        ):
            if span.kind == "generated":
                policy = (
                    span.policy_spans[-1].policy_version
                    if span.policy_spans
                    else span.policy_version
                )
                return None if policy is None else policy.id
        return None

    @property
    def kv_anchor_id(self):
        for span in reversed(
            self.member.traj.spans[self.member.traj._kv_cache_start :]
        ):
            if span.kind == "generated":
                return (
                    None
                    if span.kv_cache_policy_version is None
                    else span.kv_cache_policy_version.id
                )
        return None

    @property
    def estimated_bytes(self):
        # Include bytes materialized at ingress, even for compact wire handles.
        # Token ids use a conservative eight-byte estimate plus prompt overhead.
        return 256 + sum(
            8 * len(chunk["tokens"])
            if chunk["type"] == "text"
            else chunk["data"].byte_count
            if isinstance(chunk["data"], ImageHandle)
            else len(chunk["data"])
            for chunk in self.prompt
        )


# Frozen configuration values are safe to share as defaults.
_DEFAULT_BUDGET = Budget()
_DEFAULT_SCHEDULE = Schedule()
_DEFAULT_KV_CACHE = KVCache()


def _group_seed(seed, index):
    """Base sampling seed of the group submitted ``index``-th."""
    return (seed + index * 1000003) % (2**31)


def _submission_id(engine, group_size, completion, id):
    """Validate a group submission and return its id."""
    _integer(group_size, "group_size", 1)
    if completion.min_members > group_size:
        raise ValueError("group_size must be positive and at least min_members")
    if completion.on_stragglers == "discard" and completion.mode == "deadline":
        warnings.warn(
            "discarding deadline stragglers biases training toward faster trajectories",
            stacklevel=3,
        )
    group_id = id or f"{engine._counter}:{uuid.uuid4().hex}"
    if group_id in engine._groups:
        raise ValueError("duplicate rollout group id")
    return group_id


def _engine(engine):
    if not isinstance(engine, RolloutEngine):
        raise TypeError("the engine factory must return a RolloutEngine")
    return engine


def _token_list(tokens):
    return tokens.tolist() if isinstance(tokens, np.ndarray) else list(tokens)


def _accepts(function, keyword):
    """Whether ``function`` takes ``keyword`` as a keyword argument."""
    try:
        parameters = inspect.signature(function).parameters.values()
    except (TypeError, ValueError):
        return False
    return any(
        p.kind is p.VAR_KEYWORD
        or (p.name == keyword and p.kind in (p.KEYWORD_ONLY, p.POSITIONAL_OR_KEYWORD))
        for p in parameters
    )


def _is_concatenation(ids, chunks):
    """Whether ``ids`` equals the chunks' tokens joined, compared slice by slice."""
    offset = 0
    for chunk in chunks:
        tokens = chunk["tokens"]
        end = offset + len(tokens)
        if _token_list(ids[offset:end]) != _token_list(tokens):
            return False
        offset = end
    return len(ids) == offset


def _stamp(sample, offset):
    """The policy step a trainer stamps on ``sample``'s span: the step of
    the policy that produced it plus the trainer's model-minus-policy step
    offset (``AsyncTrainer._apply_policy_provenance``); None, for the
    sampler's model step, without a policy version or an offset."""
    version = sample.policy_version
    if version is None or offset is None:
        return None
    return version.step + offset


def _env_overrides_budget_for(env_spec) -> bool:
    """Statically detect an ``Env`` (instance, class, partial, or annotated factory) overriding ``budget_for``."""
    target = env_spec.func if isinstance(env_spec, partial) else env_spec
    if isinstance(target, Env):
        return type(target).budget_for is not Env.budget_for
    if isinstance(target, type) and issubclass(target, Env):
        return target.budget_for is not Env.budget_for
    env_cls = getattr(target, "env_cls", None)
    if isinstance(env_cls, type) and issubclass(env_cls, Env):
        return env_cls.budget_for is not Env.budget_for
    return False


def _recovery_barrier_seconds(state) -> float:
    """Return the recovery barrier wait (seconds) required by ``state``, or 0."""
    if state.get("clean_shutdown", False):
        return 0.0
    raw = state.get("recovery_barrier_seconds")
    if raw is None:
        return 0.0
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise ValueError("recovery_barrier_seconds must be a finite number")
    seconds = float(raw)
    if not math.isfinite(seconds) or seconds < 0:
        raise ValueError("recovery_barrier_seconds must be non-negative and finite")
    return seconds


def _state_uses_per_row_budget(state) -> bool:
    """Whether a saved engine state uses per-row ``Env.budget_for`` overrides."""
    if state.get("per_row_budget"):
        return True
    if any(
        "budget" in member
        for group in state.get("groups", ())
        for member in group.get("members", ())
    ):
        return True
    return state.get("version", 1) >= 2 and "recovery_barrier_seconds" not in state


class RolloutEngine:
    """Generate multi-turn trajectories from an environment and sampling model.

    Coordinates rollout groups, sampling concurrency, and policy/KV-cache
    continuity. Use it directly for custom algorithms or pass it to
    ``AsyncTrainer`` for managed training.
    """

    # Set by a trainer that keeps span arrays on disk: writes each sampled
    # span's arrays as it arrives (checkpoint._Arrivals).
    _arrivals = None
    # In a rollout worker, the last messages of a running rollout kept in
    # memory; older written ones are held as references and read when used
    # (each read is a synchronous read of the worker's own file, so an env
    # that reads long histories pays per turn for them).
    messages_kept = 2

    def __init__(
        self,
        model,
        *,
        env,
        renderer,
        budget: Budget = _DEFAULT_BUDGET,
        schedule: Schedule = _DEFAULT_SCHEDULE,
        sampling_policy: str | None = None,
        kv_cache: KVCache | None = None,
        temperature: float = 1.0,
        top_p: float = 1.0,
        top_k: int = -1,
        seed: int = 0,
        sample_timeout: float = 1800.0,
        environment_timeout: float | None = None,
        return_expert_routing: bool = False,
        top_logprobs: int | None = None,
        core: str = "python",
        routing_chunks: bool | None = None,
        per_row_budget: bool | None = None,
    ):
        """Configure rollout generation.

        Args:
            model: Training model or checkpoint-pinned sampler.
            env: ``Env`` instance for stateless tasks, or a factory that makes
                one instance per trajectory for stateful tasks. A shared
                instance must manage its own state by trajectory id.
            renderer: Model-specific chat renderer that supports continuation.
            budget: Per-trajectory token, turn, and image limits.
            schedule: Client-side admission and sampling submission limits.
            sampling_policy: ``"trajectory"`` pins one policy for every turn;
                ``"segment"`` allows a newer policy between turns.
                Defaults to ``"segment"`` for live full-weight runs, which
                cannot pin a trajectory and allow publications during a request;
                otherwise defaults to ``"trajectory"``.
            kv_cache: Maximum retained KV age and behavior at that limit. Defaults
                to zero staleness with refill allowed for live full-weight runs;
                otherwise defaults to ``KVCache()``.
            temperature: Sampling temperature; training requires a positive value.
            top_p: Nucleus sampling threshold.
            top_k: Top-k sampling limit; -1 or 0 disables it.
            seed: Base sampling seed.
            sample_timeout: Timeout for one sampling request in seconds.
            environment_timeout: Optional timeout for an environment call in seconds.
            return_expert_routing: Request expert routing for supported models.
            top_logprobs: Number of top-K alternatives per sampled token. Configured
                losses request this automatically when needed.
            core: ``"python"`` (the default) or ``"rust"``, which runs sampling
                admission, batching, submission and result delivery in
                river-client's native extension. Rollouts, samples and checkpoints are
                the same with either. ``"rust"`` does not support image
                prompts, ``Session(before_poll=...)`` or gRPC compression yet,
                and raises when it meets them.
            routing_chunks: How ``return_expert_routing`` stores routing.
                In chunks, each request stores only the rows of positions no
                earlier request of its trajectory stored, and a training
                datum replays the routing that sampled each token. ``None``
                (the default) uses chunks when the model lists the
                ``routing_chunks_v1`` feature and whole-sequence captures
                otherwise. ``False`` always captures the whole sequence.
                ``True`` requires the feature and raises without it.
            per_row_budget: Whether environments override ``Env.budget_for``.
                ``None`` (the default) detects overrides statically for ``Env``
                instances, ``Env`` subclasses, ``functools.partial`` wrappers,
                and callables with an ``env_cls`` attribute. Pass ``True`` when
                wrapping an overriding ``Env`` in an opaque callable factory
                (such as a ``lambda``) so startup checkpoints and trainer
                fingerprints record the compatibility gate before rollouts begin.
        """
        if core not in ("python", "rust"):
            raise ValueError('core must be "python" or "rust"')
        # Imported now, so a missing or mismatched extension fails here.
        self._core_module = _rust.load_core() if core == "rust" else None
        self.core = core
        if not inspect.iscoroutinefunction(getattr(model, "sample", None)) and not any(
            callable(getattr(model, name, None))
            for name in ("submit_sample", "submit_sampling_batch")
        ):
            raise TypeError(
                "sampler must provide submit_sampling_batch(), submit_sample() or an async sample()"
            )
        self._live_full_weight = (
            getattr(model, "full_weight", False) is True
            and getattr(model, "checkpoint", None) is None
        )
        if sampling_policy is None:
            sampling_policy = "segment" if self._live_full_weight else "trajectory"
        if sampling_policy not in {"trajectory", "segment"}:
            raise ValueError("sampling_policy must be trajectory or segment")
        if self._live_full_weight and sampling_policy == "trajectory":
            raise ValueError(
                "live full-weight sampling cannot pin a trajectory; use sampling_policy='segment' "
                "or a CheckpointSampler for immutable checkpoint sampling"
            )
        if kv_cache is None:
            kv_cache = (
                KVCache(on_limit="refill", allow_reprefill=True)
                if self._live_full_weight
                else _DEFAULT_KV_CACHE
            )
        if not isinstance(kv_cache, KVCache):
            raise TypeError(
                "kv_cache must be rl.KVCache(max_staleness=..., on_limit=...)"
            )
        kv_cache.validate_sampling_policy(sampling_policy)
        self._retained_kv = sampling_policy == "segment" and kv_cache.max_staleness > 0
        self.kv_cache = kv_cache
        if (
            self._live_full_weight
            and self._retained_kv
            and kv_cache.on_limit != "refill"
        ):
            raise ValueError(
                "full-weight retained KV requires on_limit='refill' with allow_reprefill=True; "
                "live publication cannot hold an old sampling policy"
            )
        self.sampling_policy = sampling_policy
        # The trainer's model step minus its committed policy's step (set by
        # AsyncTrainer); None stamps a sample with the sampler's model step.
        self.policy_step_offset = None
        self._latest_snapshot_sampling = (
            sampling_policy == "segment"
            and getattr(model, "checkpoint", None) is None
            and callable(getattr(model, "submit_sampling_batch", None))
        )
        stops = renderer.get_stop_strings()
        if not stops or any(not stop for stop in stops):
            raise ValueError("RL requires nonempty renderer stop strings")
        continuation = getattr(renderer, "build_continuation_prompt", None)
        if (
            continuation is None
            or getattr(continuation, "__func__", None)
            is Renderer.build_continuation_prompt
        ):
            raise ValueError(
                "renderer must implement build_continuation_prompt for token-exact RL"
            )
        if environment_timeout is not None and (
            not math.isfinite(environment_timeout) or environment_timeout <= 0
        ):
            raise ValueError("environment_timeout must be finite and positive, or None")
        if temperature < 0 or not math.isfinite(temperature):
            raise ValueError("sampling requires a finite nonnegative temperature")
        _integer(top_k, "top_k", -1)
        _integer(seed, "seed", None)
        if (
            not 0 < top_p <= 1
            or not math.isfinite(sample_timeout)
            or sample_timeout <= 0
        ):
            raise ValueError("invalid sampling configuration")
        if type(return_expert_routing) is not bool:
            raise TypeError("return_expert_routing must be a boolean")
        self.return_expert_routing = return_expert_routing
        if routing_chunks is not None and type(routing_chunks) is not bool:
            raise TypeError("routing_chunks must be a boolean or None")
        if routing_chunks and not return_expert_routing:
            raise ValueError("routing_chunks=True requires return_expert_routing=True")
        self.routing_chunks = routing_chunks
        # Whether requests store routing in chunks; decided with the server
        # when the engine starts (``_negotiate``).
        self._chunked_routing = False
        if top_logprobs is not None:
            _validate_top_logprobs(top_logprobs)
        self.top_logprobs = top_logprobs
        self.model, self.env, self.renderer = model, env, renderer
        # Only image chunks may carry the image placeholder. The API rejects a
        # whole sampling batch over one stray placeholder, and training must not
        # see one in text, so a sampled placeholder id, or unescaped environment
        # text that carries the placeholder, ends only its own rollout. Text-only
        # tokenizers resolve to None, which disables the checks.
        self._image_placeholder_id, self._image_placeholder_text = _image_placeholder(
            getattr(renderer, "tokenizer", None)
        )
        self.budget, self.schedule = budget, schedule
        self.temperature, self.top_p, self.top_k = temperature, top_p, top_k
        self.seed, self.sample_timeout = seed, sample_timeout
        self.environment_timeout = environment_timeout
        self.length_history: dict[str, float] = {}
        self._groups: dict[str, _Group] = {}
        self._ready = None
        self._completed = None
        self._dispatcher = None
        self.server_capabilities = None
        self._batches: set[asyncio.Task] = set()
        self._counter = 0
        self._outbox: list[CompletedGroup] = []
        self._started_at = 0.0
        self._stopped_at = None
        self._activities = Activities()
        self.recovery_metrics = {
            "trajectories_recovered": 0,
            "kv_generations_restarted": 0,
            "trajectories_dropped_on_resume": 0,
        }
        if per_row_budget is not None and type(per_row_budget) is not bool:
            raise TypeError("per_row_budget must be a boolean or None")
        detected_row_budget = _env_overrides_budget_for(env)
        if per_row_budget is False and detected_row_budget:
            raise ValueError(
                "per_row_budget=False conflicts with an Env overriding budget_for()"
            )
        self.per_row_budget = per_row_budget
        self._seen_per_row_budget = (
            per_row_budget if per_row_budget is not None else detected_row_budget
        )
        # Monotonic deadline until which all rollout admissions wait when
        # resuming a checkpoint that recorded an active recovery barrier.
        self._recovery_barrier_until = 0.0

    def _policy_step(self, sample):
        return _stamp(sample, self.policy_step_offset)

    async def __aenter__(self):
        if self._dispatcher is not None:
            raise RuntimeError("engine is already running")
        await self._negotiate()
        self._ready, self._completed = asyncio.PriorityQueue(), asyncio.Queue()
        self._ready_counter = 0
        self._slots = _PrioritySlots(self.schedule.concurrency)
        self._operation_slots = asyncio.Semaphore(self.schedule.sample_request_limit)
        self._pool = ThreadPoolExecutor(
            max_workers=self.schedule.max_rpc_workers,
            thread_name_prefix="river-rl-sample",
        )
        self._independent_samples = callable(
            getattr(self.model, "submit_sampling_batch", None)
        )
        _sample_method = getattr(self.model, "submit_sampling_batch", None)
        if not callable(_sample_method):
            _sample_method = getattr(self.model, "sample", None)
            if not inspect.iscoroutinefunction(_sample_method):
                _sample_method = getattr(self.model, "submit_sample", None)
        self._accepts_routing_key = callable(_sample_method) and _accepts(
            _sample_method, "routing_key"
        )
        self._sampling = {
            "requests": 0,
            "prompts": 0,
            "submitted_requests": 0,
            "submit_seconds": 0.0,
            "generated_tokens": 0,
            "prompt_tokens": 0,
            "cached_prompt_tokens": 0,
            "kv_refreshes": 0,
            "queue_seconds": 0.0,
            "request_seconds": 0.0,
            "inflight_requests": 0,
            "inflight_prompts": 0,
            "peak_inflight_prompts": 0,
            "peak_batch_bytes_estimate": 0,
        }
        self._collector = None
        if self._core_module is not None:
            try:
                self._ready = _rust.RustSampling(self, self._core_module)
            except BaseException:
                self._pool.shutdown(wait=False)
                raise
            if self._ready.native:
                self._start_dispatch()
                return self
        # The sampler's client sets the transport; deprecated Schedule fields
        # still override it. Unset, stream count follows outstanding prompts.
        transport = replace(
            _sampling_transport(getattr(self.model, "submit_sampling_batch", None)),
            **self.schedule._transport_overrides,
        )
        mode = result_transport()
        streams = default_shards(self.schedule.sample_request_limit)
        self._collector = SamplingResultCollector(
            executor=self._pool,
            options=replace(
                transport,
                max_poll_rpcs=transport.poll_rpc_limit(
                    self.schedule.sample_request_limit
                ),
                result_credit_bytes=self._result_credit_bytes(
                    transport.result_credit_bytes, mode, streams
                ),
            ),
            transport=mode,
            subscription_streams=streams,
        )
        self._start_dispatch()
        return self

    def _start_dispatch(self):
        self._activities = Activities()
        self._stopped_at = None
        self._started_at = time.monotonic()
        self._dispatcher = asyncio.create_task(
            self._dispatch() if self._core_module is None else self._ready.run()
        )

    async def _negotiate(self):
        """Read the sampler's server capabilities and require what sampling uses."""
        read = getattr(self.model, "get_server_capabilities", None)
        self.server_capabilities = await call(read) if read is not None else None
        if self.server_capabilities is not None:
            self.server_capabilities.require("sampling_batch_v1")
            if self.sampling_policy == "trajectory":
                self.server_capabilities.require(
                    "policy_versions_v1", "sampling_policy_pinning_v1"
                )
            if self._latest_snapshot_sampling:
                self.server_capabilities.require("sampling_latest_snapshot_v1")
            if self._retained_kv:
                self.server_capabilities.require("policy_versions_v1")
                self.server_capabilities.require_model(
                    self.model.base_model, "retained_kv_v1", "bounded_kv_v1"
                )
        self._chunked_routing = self._negotiate_routing_chunks()

    def _negotiate_routing_chunks(self):
        """Whether this run stores routing in chunks (``routing_chunks``)."""
        if not self.return_expert_routing or self.routing_chunks is False:
            return False
        listed = self.server_capabilities is not None and (
            _ROUTING_CHUNKS_FEATURE
            in _model_features(self.server_capabilities, self.model.base_model)
        )
        # A sampler that wraps River's own must pass the argument through.
        method = getattr(self.model, "submit_sampling_batch", None)
        if not callable(method):
            method = getattr(self.model, "sample", None)
            if not inspect.iscoroutinefunction(method):
                method = self.model.submit_sample
        accepted = _accepts(method, "routing_start")
        if self.routing_chunks and not listed:
            raise RiverError(
                f"routing_chunks=True, but model {self.model.base_model!r} does "
                f"not list the {_ROUTING_CHUNKS_FEATURE} feature on this "
                "endpoint. Use routing_chunks=None to capture whole sequences "
                "there, or an endpoint that stores routing chunks."
            )
        if self.routing_chunks and not accepted:
            raise TypeError(
                "routing_chunks=True, but the sampler's sampling methods do "
                "not accept routing_start"
            )
        return listed and accepted

    async def __aexit__(self, exc_type, exc, tb):
        tasks = [g.task for g in self._groups.values() if g.task is not None]
        tasks += list(self._batches) + [self._dispatcher]
        for task in tasks:
            task.cancel()
        try:
            await asyncio.gather(*tasks, return_exceptions=True)
            if self._core_module is not None:
                await self._ready.aclose()
            if self._collector is not None:
                await self._collector.aclose()
        finally:
            self._pool.shutdown(wait=False, cancel_futures=True)
            self._dispatcher = None
            self._groups.clear()
            self._recovery_barrier_until = 0.0
            self._stopped_at = time.monotonic()

    @property
    def filtered_sampling(self) -> bool:
        """Whether stochastic sampling applies a top-k or top-p filter.

        Greedy decoding (temperature 0 or top_k 1, as River's sampler
        defines it) draws one token with certainty, so no filter correction
        applies; evaluation engines decode that way.
        """
        if self.temperature <= 0 or self.top_k == 1:
            return False
        return self.top_p < 1.0 or self.top_k > 0

    def submit(
        self,
        row,
        *,
        group_size: int,
        completion: GroupCompletion,
        id: str | None = None,
        priority: int = 0,
    ):
        """Start a rollout group for one dataset row and return its group id.

        Call inside ``async with engine``. Each member gets an independent
        sampling seed. Lower priorities start first at both trajectory admission
        and sampling; ties at admission follow the original group submission order.
        Running trajectories are never preempted.
        """
        if self._dispatcher is None:
            raise RuntimeError("use 'async with engine' before submit")
        group_id = _submission_id(self, group_size, completion, id)
        index = self._counter
        self._counter += 1
        self._start_group(
            copy.deepcopy(row),
            group_size=group_size,
            completion=completion,
            id=group_id,
            priority=priority,
            index=index,
            admission_order=index,
        )
        return group_id

    def _start_group(
        self, row, *, group_size, completion, id, priority, index, admission_order
    ):
        """Run a group whose seeds derive from its submission ``index``."""
        # No shared seed within a group; segment seeds also advance on resume.
        base = _group_seed(self.seed, index)
        group = _Group(
            id,
            row,
            [_Member((base + i) % (2**31)) for i in range(group_size)],
            completion,
            priority=priority,
            admission_order=admission_order,
        )
        self._groups[id] = group
        group.task = asyncio.create_task(self._run_group(group))

    @classmethod
    def spawn(
        cls,
        factory,
        *,
        model,
        args=(),
        workers: int = 1,
        sampler=None,
        max_worker_restarts: int = 3,
        restart_window: float = 1800.0,
    ):
        """Build a rollout engine, optionally run by several worker processes.

        ``factory(sampler, *args, worker=...)`` returns a ``RolloutEngine``.
        With ``workers=1`` it is called once, in this process, with ``model``
        and ``worker=WorkerInfo(0, 1)``, and its engine is returned unchanged.

        With more workers, each worker process calls it with its own sampler
        and ``WorkerInfo(index, count)`` and runs whole rollout groups: sampling,
        tokenization, environment calls and grading. This process keeps
        admission, training and checkpoints; ``AsyncTrainer`` uses the
        returned engine as it uses a ``RolloutEngine``. The factory must be
        importable and ``args`` picklable. It is also called once here with
        ``worker=None`` to describe the engine, so building one must not start
        environments or other work. ``concurrency`` and the sampling request
        limit are divided among the workers.

        Args:
            factory: Importable callable returning the engine.
            model: Training model or sampler. A River ``Model`` reaches each
                worker as a sampling-only handle on the same session; another
                sampler needs ``sampler``.
            args: Extra picklable positional arguments for ``factory``.
            workers: Rollout processes.
            sampler: Picklable callable returning each worker's sampler, for
                samplers other than a River ``Model``.
            max_worker_restarts: Worker crashes tolerated within
                ``restart_window`` seconds; the next one fails the run. A
                crashed worker's groups resume from the latest checkpoint
                snapshot, or rerun from reset.
            restart_window: Seconds over which crashes are counted.
        """
        _integer(workers, "workers", 1)
        if workers == 1:
            from .workers import WorkerInfo

            return _engine(factory(model, *args, worker=WorkerInfo(0, 1)))
        from .workers import ProcessRolloutEngine

        return ProcessRolloutEngine(
            factory,
            model=model,
            args=args,
            workers=workers,
            sampler=sampler,
            max_worker_restarts=max_worker_restarts,
            restart_window=restart_window,
        )

    def resubmit(self, group_id, row):
        """Start a fresh stage of a consumed, complete group in its original queue position.

        Membership size, completion policy, id and priority are retained; sampling
        seeds are fresh. The caller must first accept all results from this group.
        Replacement is synchronous so checkpoints cannot capture a missing group.
        """
        previous = self._groups[group_id]
        if any(result.id == group_id for result in self._outbox):
            raise RuntimeError("cannot resubmit a group with unconsumed results")
        self.acknowledge(group_id)
        self.submit(
            row,
            group_size=len(previous.members),
            completion=previous.completion,
            id=group_id,
            priority=previous.priority,
        )
        self._groups[group_id].admission_order = previous.admission_order
        return group_id

    async def next_group(self) -> CompletedGroup:
        """Wait for the next completed group or deadline partial result."""
        result = await self._completed.get()
        if isinstance(result, BaseException):
            raise result
        return result

    def prepare_delivery(self, group: CompletedGroup) -> None:
        """Called in a rollout worker just before ``group`` is delivered to
        the trainer, synchronously: what it changes in the group's
        trajectories (a replaced span, a field) is written with them, and the
        trainer receives them as references without reading them. Nothing
        by default."""

    def accept(self, result):
        """Mark a delivered result as consumed by the caller."""
        self._outbox.remove(result)

    def _emit(self, result):
        self._outbox.append(result)
        self._completed.put_nowait(result)

    def acknowledge(self, group_id):
        """Release a group only after all of its emitted portions are consumed."""
        group = self._groups.get(group_id)
        if group is None:
            return
        if not group.finished and not all(
            m.traj is not None and m.traj.done for m in group.members
        ):
            raise RuntimeError("cannot acknowledge an unfinished group")
        del self._groups[group_id]
        if self._arrivals is not None:
            self._arrivals.close_key(group_id)

    async def rollout(self, rows, *, group_size: int, completion: GroupCompletion):
        """Yield completed trajectory groups; custom algorithms can own updates."""
        async with self:
            iterator, exhausted, active = iter(rows), False, set()
            capacity = max(1, self.schedule.concurrency // group_size)
            while active or not exhausted:
                while not exhausted and len(active) < capacity:
                    try:
                        row = next(iterator)
                    except StopIteration:
                        exhausted = True
                        break
                    active.add(
                        self.submit(row, group_size=group_size, completion=completion)
                    )
                if not active:
                    break
                result = await self.next_group()
                self.accept(result)
                if result.trajectories:
                    yield result.trajectories
                if result.final:
                    active.remove(result.id)
                    self.acknowledge(result.id)

    def _env_instance(self):
        env = self.env if isinstance(self.env, Env) else self.env()
        if not isinstance(env, Env) or env.recovery not in {
            "drop",
            "stateless",
            "snapshot",
        }:
            raise TypeError(
                "env must be an Env instance or factory with a valid recovery contract"
            )
        names = [t.spec["name"] for t in env.tools]
        if len(names) != len(set(names)):
            raise ValueError("environment tool names must be unique")
        if type(env).budget_for is not Env.budget_for and not self._uses_per_row_budget:
            raise ValueError(
                "callable env factory returned an Env overriding budget_for(); "
                "pass per_row_budget=True to RolloutEngine or attach .env_cls on "
                "the factory so startup checkpoints enforce compatibility"
            )
        return env

    def progress(self):
        """Return current rollout and environment activity counters.

        Operation seconds include in-flight work and sum across concurrent
        calls. They must not be added together as elapsed wall-clock time.
        """
        return {
            "running": self._dispatcher is not None,
            "groups": len(self._groups),
            "finished_groups": len({g.id for g in self._outbox if g.final}),
            "sampling": self.sampling_metrics() if self._started_at else {},
            "environment": self._activities.snapshot(),
        }

    def progress_details(self):
        """What this engine adds to a process worker's periodic progress
        report, read in the trainer's process through
        ``ProcessRolloutEngine.worker_progress_details``; None reports
        nothing. A subclass may return any picklable value, such as per-group
        state for a run dashboard."""
        return None

    def _max_result_bytes(self) -> int:
        """An upper bound on one sampling result's size for this run.

        A call generates at most ``segment_tokens`` (``max_turn_tokens`` only
        lowers it); each generated token costs 8 bytes per top-K alternative
        plus about 24 bytes of scalars and text. A prompt echo costs about
        2.08 bytes per prompt token, requested only for image prompts.
        """
        generated = min(self.budget.segment_tokens, self.budget.max_generated_tokens)
        width = self.top_logprobs or 0
        size = generated * (8 * width + 24)
        if self.budget.max_images != 0:
            size += math.ceil(self.budget.max_context_tokens * 2.08)
        return size

    def _result_credit_bytes(self, setting: int, mode: str, streams: int) -> int:
        """The client's credit setting, raised to the per-subscription floor."""
        if mode == "poll":
            return setting
        largest = self._max_result_bytes()
        floor = 8 * largest * streams
        budget = max(setting, floor)
        log = logging.getLogger("river_client.rl")
        log.info(
            "Sampling result credit: %d bytes (setting %d, floor %d = 8 x %d "
            "largest result x %d subscriptions)",
            budget,
            setting,
            floor,
            largest,
            streams,
        )
        if floor > setting:
            warnings.warn(
                f"TransportOptions.result_credit_bytes={setting} is below eight "
                f"of the largest result ({largest} bytes) per subscription; "
                f"using {floor} so large results do not serialize.",
                RuntimeWarning,
                stacklevel=3,
            )
        return budget

    def sampling_metrics(self):
        """Cumulative sampling counters and current admission pressure."""
        if self._collector is None:
            core, ready = self._ready.metrics()
            # The core counts requests; the engine counts what samples hold.
            return {
                **self._sampling,
                **core,
                "ready_prompts": ready,
                "max_sample_requests": self.schedule.sample_request_limit,
                "max_rpc_workers": self.schedule.max_rpc_workers,
                "max_batch": self.schedule.max_batch,
                "max_batch_bytes": self.schedule.max_batch_bytes,
                "elapsed_seconds": (self._stopped_at or time.monotonic())
                - self._started_at,
            }
        return {
            **self._sampling,
            "ready_prompts": self._ready.qsize(),
            "max_sample_requests": self.schedule.sample_request_limit,
            "max_rpc_workers": self.schedule.max_rpc_workers,
            "max_batch": self.schedule.max_batch,
            "max_batch_bytes": self.schedule.max_batch_bytes,
            "completion_rpcs": self._collector.snapshot_rpcs,
            "polled_handles": self._collector.polled_handles,
            "pushed_results": self._collector.pushed_results,
            "pushed_bytes": self._collector.pushed_bytes,
            "not_pushed_results": self._collector.not_pushed,
            "duplicate_results": self._collector.duplicate_results,
            "subscription_streams_opened": self._collector.subscription_streams_opened,
            "subscription_reconnects": self._collector.subscription_reconnects,
            "subscription_fallbacks": self._collector.subscription_fallbacks,
            "submit_attempts": self._collector.submit_attempts,
            "submit_attempt_timeouts": self._collector.submit_attempt_timeouts,
            "submit_wait_seconds": self._collector.submit_wait_seconds,
            "result_credit_bytes": self._collector.credit_budget_bytes,
            "credit_wait_seconds": self._collector.credit_wait_seconds,
            "elapsed_seconds": (self._stopped_at or time.monotonic())
            - self._started_at,
        }

    async def _dispatch(self):
        while True:
            await self._dispatch_batch()

    async def _dispatch_batch(self):
        # Batch-local references must expire before waiting for the next batch.
        # Admission counts outstanding prompts, not RPCs; completed prompts
        # release capacity immediately for continuations.
        await self._operation_slots.acquire()
        transferred = False
        deferred = []
        try:
            first = (await self._ready.get())[2]
            requests = [first]
            batch_bytes = first.estimated_bytes
            deadline = time.monotonic() + self.schedule.window
            batch_limit = (
                min(self.schedule.max_batch, MAX_SAMPLING_BATCH)
                if self._independent_samples
                else self.schedule.max_batch
            )
            while (
                len(requests) < batch_limit
                and batch_bytes < self.schedule.max_batch_bytes
                and (
                    not self._independent_samples or not self._operation_slots.locked()
                )
            ):
                try:
                    item = self._ready.get_nowait()
                except asyncio.QueueEmpty:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        break
                    try:
                        item = await asyncio.wait_for(self._ready.get(), remaining)
                    except TimeoutError:
                        break
                request = item[2]
                if request.future.cancelled():
                    continue
                if (
                    request.cap == first.cap
                    and request.pin == first.pin
                    and (
                        (
                            self.sampling_policy == "segment"
                            and (
                                not self._retained_kv
                                or (request.kv_anchor_id, request.previous_policy_id)
                                == (first.kv_anchor_id, first.previous_policy_id)
                            )
                        )
                        or (
                            self.sampling_policy == "trajectory"
                            and request.pinned_policy_id == first.pinned_policy_id
                        )
                    )
                ):
                    request_bytes = request.estimated_bytes
                    if batch_bytes + request_bytes > self.schedule.max_batch_bytes:
                        deferred.append(item)
                        break
                    batch_bytes += request_bytes
                    requests.append(request)
                    if self._independent_samples:
                        await self._operation_slots.acquire()
                else:
                    deferred.append(item)
            if self._independent_samples:
                for request in requests:
                    request.future.add_done_callback(self._release_sample_slot)
            task = asyncio.create_task(self._sample(requests))
            self._batches.add(task)
            task.add_done_callback(self._sample_finished)
            transferred = True
        finally:
            for item in deferred:
                self._ready.put_nowait(item)
            if not transferred:
                self._operation_slots.release()

    def _release_sample_slot(self, future):
        self._operation_slots.release()

    def _sample_finished(self, task):
        self._batches.discard(task)
        if not self._independent_samples:
            self._operation_slots.release()

    async def _sample(self, requests):
        started = None
        count = 0
        retry = False
        try:
            for request in requests:
                if request.member.cause and not request.future.done():
                    request.future.set_exception(_RolloutStopped())
            requests[:] = [r for r in requests if not r.future.done()]
            if not requests:
                return
            started = time.monotonic()
            count = len(requests)
            self._sampling["requests"] += 1
            self._sampling["prompts"] += count
            self._sampling["peak_batch_bytes_estimate"] = max(
                self._sampling["peak_batch_bytes_estimate"],
                sum(request.estimated_bytes for request in requests),
            )
            self._sampling["queue_seconds"] += sum(
                started - r.queued_at for r in requests
            )
            self._sampling["inflight_requests"] += 1
            self._sampling["inflight_prompts"] += count
            self._sampling["peak_inflight_prompts"] = max(
                self._sampling["peak_inflight_prompts"],
                self._sampling["inflight_prompts"],
            )
            kwargs = {
                "model_input": [r.prompt for r in requests],
                "num_samples": 1,
                "max_tokens": requests[0].cap,
                "temperature": self.temperature,
                "top_p": self.top_p,
                "top_k": self.top_k,
                "stop": sampler_stops(self.renderer),
                "seeds": [r.seed for r in requests],
                "return_prompt_token_ids": any(r.images for r in requests),
                "timeout": self.sample_timeout,
            }
            if self.top_logprobs is not None:
                kwargs["logprobs"] = self.top_logprobs
            if self.filtered_sampling:
                # Exact filtered-policy ratios need each token's sampled mass.
                kwargs["return_sampling_log_mass"] = True
            if self.return_expert_routing:
                kwargs["return_expert_routing"] = True
            if any(r.routing_start is not None for r in requests):
                kwargs["routing_start"] = [r.routing_start for r in requests]
            if self._accepts_routing_key:
                # Always supply the trajectory's routing identity for DP-rank
                # and multi-engine prefix-cache affinity, independent of
                # retained_kv cross-weight-update KV retention.
                kwargs["routing_key"] = [
                    str(r.member.traj._kv_cache_group) for r in requests
                ]
            pinned = requests[0].pin
            if self._retained_kv and pinned is None:
                kwargs["retained_kv_groups"] = [
                    r.member.traj._kv_cache_group for r in requests
                ]
                kwargs["kv_cache_policy"] = {
                    "max_staleness": self.kv_cache.max_staleness,
                    "anchor_policy_id": requests[0].kv_anchor_id or "",
                    "previous_policy_id": requests[0].previous_policy_id or "",
                    "refill_on_limit": self.kv_cache.on_limit == "refill",
                }
            fixed = getattr(self.model, "checkpoint", None) is not None
            if pinned is not None and not fixed:
                kwargs["pinned_policy_id"] = pinned
            elif (
                self.sampling_policy == "trajectory"
                and requests[0].pinned_policy_id
                and not fixed
            ):
                kwargs["pinned_policy_id"] = requests[0].pinned_policy_id
            elif self._latest_snapshot_sampling:
                # Select a snapshot on the first turn; trajectory continuations
                # keep its explicit pin instead of selecting newer weights.
                kwargs["policy_selection"] = "latest_snapshot"
            if self._independent_samples:
                # The engine holds every prompt it submits, so River's sampler
                # need not keep a copy of each for routing samples.
                pending = await _submit_sampling_batch_async(
                    self.model.submit_sampling_batch,
                    self._collector,
                    report_submitted_ids=False,
                    routing_chunks_negotiated=self._chunked_routing,
                    **kwargs,
                )
                self._sampling["submitted_requests"] += 1
                self._sampling["submit_seconds"] += time.monotonic() - started
                del request
                async for completion in pending.as_completed(collector=self._collector):
                    request = requests[completion.prompt_index]
                    requests[completion.prompt_index] = None
                    try:
                        if completion.error is not None:
                            raise completion.error
                        self._accept_sample(request, completion.sample)
                    except Exception as error:
                        if not request.future.done():
                            request.future.set_exception(error)
                    count -= 1
                    self._sampling["inflight_prompts"] -= 1
                    del request, completion
                return
            # Other samplers receive token lists, as model_input documents.
            kwargs["model_input"] = _model_input_lists(kwargs["model_input"])
            if inspect.iscoroutinefunction(getattr(self.model, "sample", None)):
                results = await self.model.sample(**kwargs)
            else:
                pending = await asyncio.get_running_loop().run_in_executor(
                    self._pool, partial(self.model.submit_sample, **kwargs)
                )
                self._sampling["submitted_requests"] += 1
                self._sampling["submit_seconds"] += time.monotonic() - started
                results = await pending.result_async(executor=self._pool)
            if len(results) != len(requests) or any(
                len(group) != 1 for group in results
            ):
                raise ValueError(
                    "sample response does not match the submitted prompt batch"
                )
            for request, samples in zip(requests, results, strict=True):
                try:
                    self._accept_sample(request, samples[0])
                except _RolloutStopped as stopped:
                    # Stop only this member; the rest of the batch still completes.
                    if not request.future.done():
                        request.future.set_exception(stopped)
        except _RoutingChunksUnsupported as refused:
            # A sampler that checks the feature itself refused before it sent
            # anything: the model stopped listing it, or another API replica
            # answered. Chunks the engine chose on its own give way to
            # whole-sequence captures; chunks the caller required do not.
            if self.routing_chunks:
                for request in requests:
                    if request is not None and not request.future.done():
                        request.future.set_exception(refused)
            else:
                if self._chunked_routing:
                    logging.getLogger("river_client.rl").warning(
                        "The sampler refused routing chunks (%s); this engine "
                        "captures whole sequences from here on.",
                        refused,
                    )
                self._chunked_routing = False
                for request in requests:
                    if request is not None:
                        request.routing_start = None
                self._sampling["requests"] -= 1
                self._sampling["prompts"] -= count
                retry = True
        except Exception as exc:
            for request in requests:
                if request is not None and not request.future.done():
                    request.future.set_exception(exc)
        finally:
            if started is not None:
                self._sampling["request_seconds"] += time.monotonic() - started
                self._sampling["inflight_requests"] -= 1
                self._sampling["inflight_prompts"] -= count
        if retry:
            await self._sample(requests)

    def _accept_sample(self, request, sample):
        if (
            self.server_capabilities is not None
            and callable(getattr(self.model, "get_policy_version", None))
            and sample.policy_version is None
        ):
            raise RuntimeError("versioned sampling returned no policy provenance")
        # A pinned request is sent without retained KV.
        retained = self._retained_kv and request.pin is None
        if retained and not sample.retained_kv:
            raise RuntimeError(
                "serving engine did not acknowledge retained-KV mode; upgrade the inference workers"
            )
        if not retained and sample.retained_kv:
            raise RuntimeError("serving engine used retained KV without opting in")
        if retained:
            anchor = sample.kv_cache_policy_version
            policy = sample.policy_version
            if anchor is None or policy is None:
                raise RuntimeError(
                    "bounded KV sampling returned no cache policy provenance"
                )
            if (
                anchor.lineage_id != policy.lineage_id
                or policy.step < anchor.step
                # Full-weight admission enforces the bound in the engine. An
                # update during chunked prefill may precede even the first
                # output token, so its policy cannot stand in for admission.
                or (
                    not self._live_full_weight
                    and policy.step - anchor.step > self.kv_cache.max_staleness
                )
            ):
                raise RuntimeError("sampler exceeded the KV age bound")
            if (
                request.kv_anchor_id
                and self.kv_cache.on_limit == "hold"
                and anchor.id != request.kv_anchor_id
            ):
                raise RuntimeError("sampler refreshed KV despite on_limit='hold'")
            self._sampling["kv_refreshes"] += int(
                bool(request.kv_anchor_id) and anchor.id != request.kv_anchor_id
            )
        # The server validates probabilities; training additionally requires full rows.
        if (
            self.top_logprobs is not None
            and sample.tokens
            and (
                sample.top_logprobs is None
                or len(sample.top_logprobs) != len(sample.tokens)
                or sample.top_logprobs.width != self.top_logprobs
                or np.any(sample.top_logprobs.token_ids < 0)
            )
        ):
            raise ValueError("sampler omitted or misaligned requested top-K metadata")
        if self.filtered_sampling and (
            sample.sampling_log_masses is None
            or len(sample.sampling_log_masses) != len(sample.tokens)
        ):
            raise ValueError("sampler omitted or misaligned sampling log masses")
        self._sampling["prompt_tokens"] += sample.prompt_tokens
        self._sampling["cached_prompt_tokens"] += sample.cached_prompt_tokens
        if (
            request.pin is not None
            and getattr(self.model, "checkpoint", None) is None
            and (
                sample.policy_version is None or sample.policy_version.id != request.pin
            )
        ):
            raise RuntimeError("sampler did not use the request's pinned policy")
        if self.sampling_policy == "trajectory" and request.pin is None:
            previous = next(
                (s for s in request.member.traj.spans if s.kind == "generated"), None
            )
            if previous is not None and (
                sample.policy_version != previous.policy_version
                or (
                    sample.policy_version is None
                    and sample.model_step != previous.policy_step
                )
            ):
                raise RuntimeError("sampler changed the pinned trajectory policy")
        self._sampling["generated_tokens"] += len(sample.tokens)
        if len(sample.tokens) > request.cap:
            raise ValueError("sampler exceeded the requested segment cap")
        if request.images:
            if (
                sample.prompt_token_ids is None
                or len(sample.prompt_token_ids) != request.expected_length
            ):
                raise ValueError(
                    "image expansion disagrees with expected_tokens; refusing misaligned training data"
                )
            offset = 0
            for chunk in request.prompt:
                length = (
                    len(chunk["tokens"])
                    if chunk["type"] == "text"
                    else chunk["expected_tokens"]
                )
                if chunk["type"] == "text" and _token_list(
                    sample.prompt_token_ids[offset : offset + length]
                ) != _token_list(chunk["tokens"]):
                    raise ValueError("image expansion shifted the echoed text tokens")
                offset += length
        elif sample.prompt_token_ids is not None and not _is_concatenation(
            sample.prompt_token_ids, request.prompt
        ):
            raise ValueError("sampler echoed a different token prefix")
        if (
            self._image_placeholder_id is not None
            and self._image_placeholder_id in sample.tokens
        ):
            # A sampled placeholder can be neither continued nor trained on, so end
            # this rollout before the sample joins it. A stop already requested
            # (e.g. a group deadline or discard) keeps its own cause.
            request.member.cause = request.member.cause or "sampled_image_placeholder"
            raise _RolloutStopped
        if not request.future.done():
            request.future.set_result(sample)

    def _carries_image_placeholder(self, messages):
        """Whether environment text spells an unescaped image placeholder.

        Renderers that do not escape the placeholder either encode it to the
        placeholder id or refuse the text, so such a rollout ends before
        rendering.
        """
        text = self._image_placeholder_text
        if text is None:
            return False
        escapes = getattr(self.renderer, "_escapes_image_placeholder", None)
        if callable(escapes) and escapes(text):
            return False
        return any(text in t for t in _message_texts(messages))

    def _chunks_carry_image_placeholder(self, chunks):
        placeholder = self._image_placeholder_id
        return placeholder is not None and any(
            chunk["type"] == "text" and placeholder in chunk["tokens"]
            for chunk in chunks
        )

    @property
    def _uses_per_row_budget(self) -> bool:
        """True when the configured Env overrides ``budget_for`` (static or observed)."""
        return self._seen_per_row_budget or _env_overrides_budget_for(self.env)

    def _validate_budget(self, override: Budget) -> Budget:
        """Validate a per-row ``Budget`` against this engine's ceilings."""
        if not isinstance(override, Budget):
            raise TypeError(
                "Env.budget_for must return a Budget or None, "
                f"got {type(override).__name__}"
            )
        ceiling = self.budget
        for field_name in (
            "max_context_tokens",
            "max_generated_tokens",
            "segment_tokens",
        ):
            value = getattr(override, field_name)
            limit = getattr(ceiling, field_name)
            if value > limit:
                raise ValueError(
                    f"Env.budget_for {field_name}={value} exceeds engine budget "
                    f"ceiling {limit}"
                )
        if ceiling.max_images is not None and (
            override.max_images is None or override.max_images > ceiling.max_images
        ):
            raise ValueError(
                f"Env.budget_for max_images={override.max_images} exceeds engine "
                f"budget ceiling {ceiling.max_images}"
            )
        return override

    def _resolve_budget(self, env: Env, row) -> Budget:
        """Resolve and validate the effective ``Budget`` for one rollout."""
        if type(env).budget_for is not Env.budget_for and not self._uses_per_row_budget:
            raise ValueError(
                "callable env factory returned an Env overriding budget_for(); "
                "pass per_row_budget=True to RolloutEngine or attach .env_cls on "
                "the factory so startup checkpoints enforce compatibility"
            )
        override = env.budget_for(row)
        if override is None:
            return self.budget
        return self._validate_budget(override)

    def _truncate_cause(self, member):
        budget = member.budget or self.budget
        traj = member.traj
        if member.cause:
            return member.cause
        if traj.generated_tokens >= budget.max_generated_tokens:
            return "generated_tokens"
        if traj.context_tokens >= budget.max_context_tokens:
            return "context"
        return None

    async def _environment_call(
        self, awaitable, member=None, *, operation="on_turn", tool_scope=None
    ):
        with self._activities.measure(operation):
            task = asyncio.create_task(awaitable)
            stop = (
                asyncio.create_task(member.stop.wait()) if member is not None else None
            )
            tasks = (task,) if stop is None else (task, stop)
            try:
                done = (
                    await asyncio.wait(
                        tasks,
                        timeout=self.environment_timeout,
                        return_when=asyncio.FIRST_COMPLETED,
                    )
                )[0]
                if task in done:
                    return task.result()
                if stop in done:
                    raise _RolloutStopped
                error = InfrastructureError(
                    "environment watchdog expired; rollout remains unscored"
                )
                if tool_scope is not None and tool_scope.active is not None:
                    # The turn's deadline also bounds in-dispatch handlers. A
                    # timeout during one must not invoke on_error a second time.
                    original, context = tool_scope.active
                    error.__context__ = original
                    raise _HandledToolError(error, context, ErrorAction.RAISE)
                raise error
            finally:
                for pending_task in tasks:
                    if not pending_task.done():
                        pending_task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)

    async def _error_decision(self, member, interruptible, error, context):
        if interruptible is not None and member.stop.is_set():
            raise _RolloutStopped from error
        traj = member.traj
        key = f"errors/{context.operation.value}"
        traj.metrics[key] = traj.metrics.get(key, 0) + 1
        try:
            decision = await self._environment_call(
                member.env.on_error(error, context),
                interruptible,
                operation="on_error",
            )
        except Exception as failure:
            if failure is not error:
                failure.__context__ = error
            raise
        if interruptible is not None and member.stop.is_set():
            raise _RolloutStopped from error
        if (
            decision is ErrorAction.RAISE
            or decision is ErrorAction.DROP
            or isinstance(decision, Recover)
        ):
            return decision
        raise TypeError("Env.on_error must return ErrorAction or Recover") from error

    async def _handled_environment_call(
        self, awaitable, member, row, *, operation: ErrorOperation, cause=None
    ):
        # Grading also runs after a stop request, to score a truncation. Turns
        # and their handlers, unlike grading, must yield to that request.
        interruptible = member if operation is ErrorOperation.ON_TURN else None
        scope = _ToolErrorScope(
            row, partial(self._error_decision, member, interruptible)
        )
        token = _tool_error_scope.set(scope)
        try:
            return await self._environment_call(
                awaitable, interruptible, operation=operation.value, tool_scope=scope
            )
        except _HandledToolError as handled:
            # The dispatcher already consulted the hook, then cancelled and
            # drained its tasks. Do not turn a raise/drop or handler failure into
            # another ON_TURN error. Preserve the original public exception.
            failure, context, decision = (
                handled.error,
                handled.context,
                handled.decision,
            )
        except _RolloutStopped:
            raise
        except Exception as error:
            failure = error
            context = ErrorContext(operation, member.traj, row, cause)
            decision = await self._error_decision(member, interruptible, error, context)
        finally:
            _tool_error_scope.reset(token)
        if interruptible is not None and member.stop.is_set():
            raise _RolloutStopped from failure
        if decision is ErrorAction.RAISE:
            raise failure
        if decision is ErrorAction.DROP:
            _drop_trajectory(failure, context)
            return decision
        return decision.result

    async def _finish(self, member, row, cause=None):
        traj = member.traj
        if traj.pending_tokens:
            traj.final_text = self.renderer.tokenizer.decode(traj.pending_tokens)
            traj.messages.append({"role": "assistant", "content": traj.final_text})
            traj.pending_tokens.clear()
            traj.turns += 1
        traj.active_turn_max_tokens = None
        traj.truncated = cause
        # A reward/verifier is customer code too: it must not hang the trainer.
        score = (
            member.env.reward(traj, row)
            if cause is None
            else member.env.on_truncated(traj, row, cause)
        )
        result = await self._handled_environment_call(
            score,
            member,
            row,
            operation=ErrorOperation.REWARD
            if cause is None
            else ErrorOperation.ON_TRUNCATED,
            cause=cause,
        )
        if traj.dropped:
            return
        reward = float(result)
        if not math.isfinite(reward):
            raise ValueError("environment reward must be finite")
        traj.reward, traj.done, traj.phase = reward, True, "done"

    async def _run_member(self, group, member):
        if member.traj is not None and member.traj.done:
            return
        while (remaining := self._recovery_barrier_until - time.monotonic()) > 0:
            await asyncio.sleep(remaining)
        async with self._slots.hold((group.priority, group.admission_order)):
            started = time.monotonic()
            member.started = started
            member.env = self._env_instance()
            try:
                if member.budget is not None:
                    budget = member.budget = self._validate_budget(member.budget)
                else:
                    budget = member.budget = self._resolve_budget(member.env, group.row)
                    member.save_budget = (
                        type(member.env).budget_for is not Env.budget_for
                    )
                if member.traj is not None and unloaded(member.traj) is not None:
                    # A restored rollout reads its records off the event loop:
                    # in a rollout worker its spans only, its messages read
                    # when used (release_written).
                    if self._arrivals is not None:
                        await asyncio.to_thread(load_spans, [member.traj])
                        readable_messages(member.traj.messages)
                    else:
                        await asyncio.to_thread(ensure_loaded, member.traj)
                if member.traj is None:
                    messages = await self._environment_call(
                        member.env.reset(group.row), operation="reset"
                    )
                    if self._carries_image_placeholder(messages):
                        # Never rendered or sampled: the scored, untrained
                        # trajectory keeps only the placeholder as its prompt.
                        member.traj = Trajectory(
                            [{"type": "text", "tokens": [self._image_placeholder_id]}],
                            messages=messages,
                        )
                        await self._finish(
                            member, group.row, "prompt_image_placeholder"
                        )
                    else:
                        chunks = prompt_chunks(
                            self.renderer,
                            messages,
                            tools=[t.spec for t in member.env.tools],
                        )
                        member.traj = Trajectory(chunks, messages=messages)
                        if self._chunks_carry_image_placeholder(chunks):
                            await self._finish(
                                member, group.row, "prompt_image_placeholder"
                            )
                elif member.env.recovery == "snapshot":
                    await self._environment_call(
                        member.env.restore(member.traj, member.recovery_state),
                        operation="restore",
                    )
                elif member.env.recovery == "stateless":
                    # Rebind per-row tool availability without replacing the
                    # recorded prompt or replaying completed tool calls.
                    await self._environment_call(
                        member.env.reset(group.row), operation="reset"
                    )
                # Checkpoints snapshot the live environment from here on.
                member.restore_pending, member.recovery_state = False, None
                traj = member.traj
                while not traj.done:
                    cause = self._truncate_cause(member)
                    if cause:
                        await self._finish(member, group.row, cause)
                        break
                    if traj.phase == "sample":
                        if member.prompt is None:
                            member.prompt = _Prompt(traj.run)
                        prompt = member.prompt.current(traj)
                        if self._chunks_carry_image_placeholder(prompt):
                            # Context that reached the id without placeholder text
                            # (e.g. chunks from traj.rewrite, or restored state).
                            await self._finish(
                                member, group.row, "prompt_image_placeholder"
                            )
                            break
                        if self.server_capabilities is not None and any(
                            isinstance(chunk.get("data"), ImageHandle)
                            for chunk in prompt
                        ):
                            self.server_capabilities.require("session_image_handles_v1")
                        if (
                            budget.max_images is not None
                            and sum(c["type"] == "image" for c in prompt)
                            > budget.max_images
                        ):
                            raise ValueError(
                                "image budget exceeded; call traj.rewrite explicitly to evict images (cache miss and datum split)"
                            )
                        if self.server_capabilities is not None and any(
                            c["type"] == "image" for c in prompt
                        ):
                            self.server_capabilities.require_model(
                                self.model.base_model, "prompt_token_echo_v1"
                            )
                        cap = budget.next_segment(traj)
                        future = asyncio.get_running_loop().create_future()
                        key = hashlib.sha256(repr(group.row).encode()).hexdigest()
                        priority = (
                            self.length_history.get(key, 0)
                            if self.schedule.priority == "predicted_length"
                            else 0
                        )
                        request = _Request(
                            member,
                            cap,
                            future,
                            prompt,
                            (member.seed + traj.sample_index * 104729) % (2**31),
                            traj.context_tokens,
                            any(c["type"] == "image" for c in prompt),
                            priority,
                            routing_start=(
                                traj.routing_start() if self._chunked_routing else None
                            ),
                        )
                        self._ready_counter += 1
                        await self._ready.put(
                            ((group.priority, -priority), self._ready_counter, request)
                        )

                        try:
                            sample = await future
                            routing_start = request.routing_start
                            del future, request
                        except _RolloutStopped:
                            await self._finish(member, group.row, member.cause)
                            break
                        async with member.lock:
                            if not sample.tokens:
                                await self._finish(member, group.row, "empty_sample")
                                break
                            traj.append_span(
                                sample,
                                policy_step=self._policy_step(sample),
                                routing_start=routing_start,
                            )
                            if self._arrivals is not None:
                                self._arrivals.write_new(
                                    traj._spans, group.id, traj.messages
                                )
                                # Written: what is not needed for the next
                                # turn leaves memory.
                                release_written(
                                    traj.messages,
                                    self.messages_kept,
                                    member.history,
                                )
                            traj.sample_index += 1
                            traj.pending_tokens.extend(sample.tokens)
                            stop_reason = sample.stop_reason
                            del sample
                            group.changed.set()
                            terminated = (
                                sample_stop(self.renderer, traj.pending_tokens)
                                is not None
                            )
                            turn_cap = budget.turn_cap(traj)
                            turn_limit = (
                                turn_cap is not None
                                and len(traj.pending_tokens) >= turn_cap
                            )
                            if (
                                stop_reason == "length"
                                and not terminated
                                and not turn_limit
                            ):
                                remaining = min(
                                    budget.max_generated_tokens - traj.generated_tokens,
                                    budget.max_context_tokens - traj.context_tokens,
                                )
                                if (
                                    budget.final_answer_reserve
                                    and not traj.wrap_up
                                    and remaining <= budget.final_answer_reserve
                                ):
                                    text = self.renderer.tokenizer.decode(
                                        traj.pending_tokens
                                    )
                                    traj.final_text = text
                                    traj.messages.append(
                                        {"role": "assistant", "content": text}
                                    )
                                    traj.pending_tokens.clear()
                                    traj.turns += 1
                                    traj.active_turn_max_tokens = None
                                    if traj.turns >= budget.max_turns:
                                        await self._finish(member, group.row, "turns")
                                        break
                                    messages = [
                                        {
                                            "role": "user",
                                            "content": "Use the remaining budget to give your final answer now, without more tool calls.",
                                        }
                                    ]
                                    chunks = continuation_chunks(
                                        self.renderer, traj, messages
                                    )
                                    length = sum(
                                        len(c["tokens"])
                                        if c["type"] == "text"
                                        else c["expected_tokens"]
                                        for c in chunks
                                    )
                                    if (
                                        traj.context_tokens + length
                                        >= budget.max_context_tokens
                                    ):
                                        await self._finish(member, group.row, "context")
                                        break
                                    traj.append_framing(chunks)
                                    traj.messages.extend(messages)
                                    traj.wrap_up = True
                                continue
                            if stop_reason not in {"stop", "eos", "length"}:
                                raise ValueError(
                                    f"unknown sampler stop reason: {stop_reason!r}"
                                )
                            # Decoding is solely an environment/reward view. These
                            # strings never replace sampled tokens in the prompt.
                            text = self.renderer.tokenizer.decode(traj.pending_tokens)
                            tools = [t.spec for t in member.env.tools]
                            if hasattr(self.renderer, "parse_response_tokens"):
                                parsed = self.renderer.parse_response_tokens(
                                    traj.pending_tokens, tools=tools
                                )
                            else:
                                parsed = self.renderer.parse_response(text, tools=tools)
                            traj.messages.append(parsed.message)
                            traj.final_text = text
                            traj.last_stop_reason = stop_reason
                            traj.pending_tokens.clear()
                            traj.turns += 1
                            traj.active_turn_max_tokens = None
                            traj.phase = "environment"
                    if traj.phase == "environment":
                        async with member.lock:
                            if member.history is None:
                                member.history = _History(traj.run)
                            history = member.history.current(traj)
                            old_run = traj.run
                            if member.cause:
                                await self._finish(member, group.row, member.cause)
                                break
                            if traj.messages[-1].get("tool_calls") and (
                                traj.turns >= budget.max_turns or traj.wrap_up
                            ):
                                await self._finish(
                                    member,
                                    group.row,
                                    "turns" if not traj.wrap_up else "final_answer",
                                )
                                break
                            try:
                                messages = await self._handled_environment_call(
                                    member.env.on_turn(traj),
                                    member,
                                    group.row,
                                    operation=ErrorOperation.ON_TURN,
                                )
                            except _RolloutStopped:
                                await self._finish(member, group.row, member.cause)
                                break
                            if traj.dropped:
                                break
                            turn_max_tokens = None
                            if isinstance(messages, TurnResult):
                                messages, turn_max_tokens = (
                                    messages.messages,
                                    messages.max_turn_tokens,
                                )
                            if messages is not None and not isinstance(messages, list):
                                raise TypeError(
                                    "Env.on_turn must return a list, TurnResult, or None"
                                )
                            if traj.run == old_run and traj.messages != history:
                                raise ValueError(
                                    "Env.on_turn rewrote history; return new messages or call traj.rewrite(). Rewriting costs a full prefix-cache miss and a datum split."
                                )
                            if messages is None:
                                await self._finish(member, group.row)
                                break
                            if traj.turns >= budget.max_turns or traj.wrap_up:
                                await self._finish(
                                    member,
                                    group.row,
                                    "turns" if not traj.wrap_up else "final_answer",
                                )
                                break
                            if traj.run != old_run:
                                if messages:
                                    raise ValueError(
                                        "after traj.rewrite, return [] to sample the new prompt directly"
                                    )
                                traj.active_turn_max_tokens = turn_max_tokens
                                traj.phase = "sample"
                                continue
                            if not messages:
                                raise ValueError(
                                    "a continuation needs new environment messages or an explicit traj.rewrite"
                                )
                            messages = copy.deepcopy(messages)
                            for message in messages:
                                if message["role"] not in {"tool", "user", "system"}:
                                    raise ValueError(
                                        "on_turn may return only environment-authored messages"
                                    )
                                if message["role"] == "tool" and isinstance(
                                    message["content"], str
                                ):
                                    message["content"], elided = elide_middle(
                                        message["content"],
                                        self.renderer.tokenizer,
                                        budget.tool_output_tokens,
                                    )
                                    traj.metrics["tool_elisions"] = traj.metrics.get(
                                        "tool_elisions", 0
                                    ) + int(elided)
                            if self._carries_image_placeholder(messages):
                                await self._finish(
                                    member, group.row, "prompt_image_placeholder"
                                )
                                break
                            reserve = budget.final_answer_reserve
                            if (
                                reserve
                                and min(
                                    budget.max_context_tokens - traj.context_tokens,
                                    budget.max_generated_tokens - traj.generated_tokens,
                                )
                                <= reserve + budget.segment_tokens
                            ):
                                messages.append(
                                    {
                                        "role": "user",
                                        "content": "The remaining budget is reserved for your final answer. Answer now using the available information; no more tool calls.",
                                    }
                                )
                                traj.wrap_up = True
                            chunks = continuation_chunks(self.renderer, traj, messages)
                            if self._chunks_carry_image_placeholder(chunks):
                                await self._finish(
                                    member, group.row, "prompt_image_placeholder"
                                )
                                break
                            length = sum(
                                len(c["tokens"])
                                if c["type"] == "text"
                                else c["expected_tokens"]
                                for c in chunks
                            )
                            if (
                                traj.context_tokens + length
                                >= budget.max_context_tokens
                            ):
                                await self._finish(member, group.row, "context")
                                break
                            traj.append_framing(chunks)
                            traj.messages.extend(messages)
                            traj.active_turn_max_tokens = turn_max_tokens
                            traj.phase = "sample"
                key = hashlib.sha256(repr(group.row).encode()).hexdigest()
                self.length_history[key] = traj.generated_tokens
            finally:
                # Finished and dropped rollouts wait for their group with the
                # trajectory alone.
                if self._core_module is not None and self._ready is not None:
                    self._ready.forget(member)
                member.prompt = member.history = member.budget = None
                member.save_budget = False
                if member.traj is not None:
                    member.traj.elapsed += time.monotonic() - started
                member.started = None
                if not isinstance(self.env, Env):
                    with self._activities.measure("close"):
                        await member.env.close()

    async def _run_group(self, group):
        started = time.monotonic()
        group.started = started
        tasks = [
            asyncio.create_task(self._run_member(group, member))
            for member in group.members
        ]
        for task in tasks:
            # A task may fail before acquiring an environment or during cleanup.
            # Notify only after it settles, even if its coroutine never starts.
            task.add_done_callback(lambda _: group.changed.set())
        try:
            while True:
                group.changed.clear()
                done = [i for i, task in enumerate(tasks) if task.done()]
                for i in done:
                    tasks[i].result()
                elapsed = group.elapsed + time.monotonic() - started
                if (
                    sum(not group.members[i].traj.dropped for i in done)
                    >= group.completion.min_members
                    and group.quorum_elapsed is None
                ):
                    group.quorum_elapsed = elapsed
                    group.quorum_tokens = [
                        m.traj.generated_tokens if m.traj else 0 for m in group.members
                    ]
                policy = group.completion
                due = (
                    policy.mode == "deadline"
                    and not group.closed
                    and group.quorum_elapsed is not None
                    and any(
                        m.traj is not None
                        and m.traj.generated_tokens - group.quorum_tokens[i]
                        >= policy.max_straggler_tokens
                        for i, m in enumerate(group.members)
                        if i not in done
                    )
                )
                if due and len(done) < len(tasks):
                    group.closed = True
                    if policy.on_stragglers != "carry_over":
                        for i, member in enumerate(group.members):
                            if i not in done:
                                member.cause = (
                                    "group_discard"
                                    if policy.on_stragglers == "discard"
                                    else "group_deadline"
                                )
                                member.stop.set()
                                if self._core_module is not None:
                                    self._ready.stop(member)
                    if policy.on_stragglers in {"carry_over", "discard"} and done:
                        group.emitted.update(done)
                        self._emit(
                            CompletedGroup(
                                group.id,
                                group.row,
                                [group.members[i].traj for i in done],
                                False,
                                True,
                                elapsed,
                            )
                        )
                if len(done) == len(tasks):
                    remaining = [
                        m.traj
                        for i, m in enumerate(group.members)
                        if i not in group.emitted
                        and m.traj.truncated != "group_discard"
                    ]
                    group.finished = True
                    if self._arrivals is not None:
                        # Its rollouts sample no more: the file is complete.
                        self._arrivals.close_key(group.id)
                    self._emit(
                        CompletedGroup(
                            group.id, group.row, remaining, True, group.closed, elapsed
                        )
                    )
                    return
                await group.changed.wait()
        except (Exception, asyncio.CancelledError) as exc:
            self._completed.put_nowait(exc)
        finally:
            for task in tasks:
                if not task.done():
                    task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            group.elapsed += time.monotonic() - started
            group.started = None

    async def state_dict(self):
        """Capture rollout state for a checkpoint.

        An in-flight sample may replay one segment after restore. Stateful
        environments are snapshotted at stable boundaries; work inside a tool
        or reset call cannot be resumed from its partial side effects. An
        unfinished trajectory that cannot resume is saved without content:
        restore regenerates it.
        """
        trajectory_state = trajectory_capture.get()
        if self._arrivals is not None:
            # Files of groups this engine no longer runs are complete.
            self._arrivals.retain(self._groups)
        groups = []
        for group in list(self._groups.values()):
            with _capturing_group(group.id):
                members = await self._member_states(group, trajectory_state)
            # Re-emit completed groups on restore. The trainer separately records
            # consumed portions, so they are never used twice.
            groups.append(
                {
                    "id": group.id,
                    "row": encode_state(group.row),
                    "members": members,
                    "completion": vars(group.completion),
                    "priority": group.priority,
                    "admission_order": group.admission_order,
                    "elapsed": group.elapsed
                    + (
                        0 if group.started is None else time.monotonic() - group.started
                    ),
                    "quorum_elapsed": group.quorum_elapsed,
                    "quorum_tokens": group.quorum_tokens,
                    "emitted": sorted(group.emitted),
                    "closed": group.closed,
                    "finished": group.finished,
                }
            )
        has_row_budget = self._uses_per_row_budget or any(
            "budget" in member for group in groups for member in group["members"]
        )
        remaining_barrier = max(0.0, self._recovery_barrier_until - time.monotonic())
        state = {
            # Bump state version to 2 whenever per-row budgets or an active
            # recovery barrier are persisted so older readers fail closed;
            # default runs keep version 1 unchanged.
            "version": 2 if (has_row_budget or remaining_barrier > 0) else 1,
            "counter": self._counter,
            "length_history": self.length_history.copy(),
            "groups": groups,
            "outbox": [group_state(g, trajectory_state) for g in self._outbox],
        }
        if has_row_budget:
            state["per_row_budget"] = True
        if remaining_barrier > 0:
            state["recovery_barrier_seconds"] = remaining_barrier
            state["clean_shutdown"] = False
        return state

    async def _member_states(self, group, trajectory_state):
        """Each member's saved state, trajectory captured (see state_dict)."""
        members = []
        for member in group.members:
            recoverable, env_state, omitted = True, None, None
            if member.restore_pending:
                # Still waiting for a slot or inside Env.restore: the new
                # environment holds nothing to snapshot yet, so keep the
                # state this rollout was loaded with.
                env_state = member.recovery_state
                trajectory = trajectory_state(member.traj)
            elif member.traj is not None and not member.traj.done:
                contract = member.env.recovery if member.env else "drop"
                recoverable = contract == "stateless" or (
                    contract == "snapshot"
                    and not member.lock.locked()
                    and member.traj.phase == "sample"
                )
                if recoverable and contract == "snapshot":
                    async with member.lock:
                        env_state = await member.env.snapshot(member.traj)
                        trajectory = trajectory_state(member.traj)
                elif recoverable:
                    trajectory = trajectory_state(member.traj)
                else:
                    trajectory, omitted = None, member.traj.id
                    spill = trajectory_spill.get()
                    if spill is not None:
                        # Its arrays may still leave memory.
                        spill(member.traj)
            else:
                trajectory = (
                    None if member.traj is None else trajectory_state(member.traj)
                )
            if trajectory is not None and member.started is not None:
                trajectory["elapsed"] += time.monotonic() - member.started
            members.append(
                {
                    "seed": member.seed,
                    "traj": trajectory,
                    "recoverable": recoverable,
                    "env_state": encode_state(env_state),
                    "cause": member.cause,
                    **(
                        {"budget": _budget_state(member.budget)}
                        if member.budget is not None and member.save_budget
                        else {}
                    ),
                    # Without content, the ID still matches a result the
                    # outbox captured after this member finished.
                    **({"omitted": omitted} if omitted else {}),
                }
            )
        return members

    def load_state_dict(
        self,
        state,
        *,
        restart_pinned_trajectories=False,
        trajectories=None,
        rerun_priority=None,
    ):
        """Restore saved rollout state into a fresh engine before starting it.

        Trainers using temporary snapshots restart unfinished pinned rollouts:
        only the restored current policy is guaranteed to have a live snapshot.
        Completed trajectories and standalone engine recovery are unchanged.
        ``trajectories`` maps IDs to completed trajectories the caller already
        restored, such as its pending results, so both share one object.

        Returns the IDs of unfinished groups that kept no generated tokens:
        every member either reruns from reset or has not sampled yet, so all
        of the group's samples come from policies current after this restore.
        ``rerun_priority``, when given, raises those groups' scheduling
        priority to it; a group that kept older samples keeps its priority.
        """
        trajectories = {} if trajectories is None else trajectories
        if state["version"] not in (1, 2) or self._groups:
            raise ValueError(
                "restore requires a fresh engine and supported state version"
            )
        if _state_uses_per_row_budget(state):
            self._seen_per_row_budget = True
        barrier_seconds = _recovery_barrier_seconds(state)
        if barrier_seconds > 0:
            self._recovery_barrier_until = max(
                self._recovery_barrier_until, time.monotonic() + barrier_seconds
            )
        self._counter, self.length_history = (
            state["counter"],
            dict(state["length_history"]),
        )
        for result in state.get("outbox", []):
            self._emit(group_from_state(result, trajectories))
        completed_ids = {g["id"] for g in state.get("outbox", []) if g["final"]}
        returned = {
            traj.id: traj for result in self._outbox for traj in result.trajectories
        }
        groups, rerun = self._restore_groups(
            state["groups"],
            completed_ids=completed_ids,
            returned=returned,
            restart_pinned_trajectories=restart_pinned_trajectories,
            trajectories=trajectories,
            rerun_priority=rerun_priority,
        )
        for group in groups:
            self._groups[group.id] = group
        self._start_restored(self._groups.values())
        return rerun

    def _restore_groups(
        self,
        saved_groups,
        *,
        completed_ids=frozenset(),
        returned=None,
        restart_pinned_trajectories=False,
        trajectories=None,
        rerun_priority=None,
    ):
        """Rebuild saved groups and decide which members resume.

        Returns the groups, not yet started, and the IDs of unfinished groups
        that kept no generated tokens. Saved members may hold restored
        ``Trajectory`` objects in place of their state.
        """
        returned = {} if returned is None else returned
        trajectories = {} if trajectories is None else trajectories
        groups, rerun = [], set()
        for admission_order, saved in enumerate(saved_groups):
            # Outbox serialization happens after awaited environment snapshots.
            # A final result can therefore be newer than the saved members. It
            # authoritatively completes even discarded/already-emitted members
            # absent from that final result; none of this group may run again.
            finished = saved["id"] in completed_ids or saved.get("finished", False)
            members = []
            for item in saved["members"]:
                traj = (
                    None
                    if item["traj"] is None
                    else _shared_trajectory(item["traj"], trajectories)
                )
                if traj is not None and traj.id in returned:
                    traj = returned[traj.id]
                elif traj is None and item.get("omitted") in returned:
                    traj = returned[item["omitted"]]
                if traj is not None and not traj.done and not finished:
                    restart_pin = (
                        restart_pinned_trajectories
                        and self.sampling_policy == "trajectory"
                        and any(
                            span.kind == "generated" and span.policy_version is not None
                            for span in traj.spans
                        )
                    )
                    if item["recoverable"] and not restart_pin:
                        if self._retained_kv:
                            # Recovery may replay updates onto a sibling policy
                            # branch. Keep historical sample provenance untouched,
                            # but prefill the saved prefix into a fresh generation.
                            # Even a repeated crash before the next sample must
                            # never reopen a namespace containing newer KV.
                            traj._kv_cache_group = uuid.uuid4().hex
                            traj._kv_cache_start = len(traj.spans)
                            self.recovery_metrics["kv_generations_restarted"] += 1
                        self.recovery_metrics["trajectories_recovered"] += 1
                    else:
                        self.recovery_metrics["trajectories_dropped_on_resume"] += 1
                        traj = None  # regenerate this member; preserve group membership
                elif traj is None and not item["recoverable"] and not finished:
                    # Saved without content because it could not resume.
                    self.recovery_metrics["trajectories_dropped_on_resume"] += 1
                saved_budget = item.get("budget")
                member_budget = (
                    None
                    if saved_budget is None
                    else self._validate_budget(
                        saved_budget
                        if isinstance(saved_budget, Budget)
                        else Budget(**saved_budget)
                    )
                )
                member = _Member(
                    item["seed"],
                    traj=traj,
                    cause=item["cause"],
                    recovery_state=decode_state(item["env_state"]),
                    restore_pending=traj is not None and not traj.done and not finished,
                    budget=member_budget,
                    save_budget=member_budget is not None,
                )
                if member.cause:
                    member.stop.set()
                members.append(member)
            group = _Group(
                saved["id"],
                decode_state(saved["row"]),
                members,
                GroupCompletion(**saved["completion"]),
                priority=saved.get("priority", 0),
                # Older checkpoints retain their saved group order. New snapshots
                # also retain the original position across assistance stages.
                admission_order=saved.get("admission_order", admission_order),
                elapsed=saved["elapsed"],
                quorum_elapsed=saved["quorum_elapsed"],
                quorum_tokens=saved["quorum_tokens"],
                emitted=set(saved["emitted"]),
                closed=saved["closed"],
                finished=finished,
            )
            # A dropped member does not train, but it still returns with its
            # group and its samples are validated against the reservation.
            if not finished and not any(
                member.traj is not None and has_generated(member.traj)
                for member in members
            ):
                rerun.add(group.id)
                if rerun_priority is not None:
                    group.priority = max(group.priority, rerun_priority)
            groups.append(group)
        return groups, rerun

    def _start_restored(self, groups):
        # Register older reservations first, before any initially free slots
        # can be granted. Dictionary order changes when a stage is resubmitted.
        for group in sorted(groups, key=lambda g: (g.priority, g.admission_order)):
            # Keep completed metadata for acknowledgement or stage replacement,
            # but the saved outbox already contains its result: do not emit twice.
            if not group.finished:
                group.task = asyncio.create_task(self._run_group(group))


# A trainer checkpoint captures trajectories incrementally through state_dict,
# including subclass overrides that wrap it.
trajectory_capture = ContextVar("trajectory_capture", default=Trajectory.state_dict)
# Called with each unfinished trajectory a checkpoint omits.
trajectory_spill = ContextVar("trajectory_spill", default=None)
# The run directory of a checkpoint that moves span arrays out of memory, while
# it captures state; rollout worker processes then move theirs too.
spill_directory = ContextVar("spill_directory", default=None)


def group_state(group, trajectory_state=Trajectory.state_dict):
    with _capturing_group(group.id):
        trajectories = [trajectory_state(t) for t in group.trajectories]
    return {
        "id": group.id,
        "row": encode_state(group.row),
        "trajectories": trajectories,
        "final": group.final,
        "closed_by_deadline": group.closed_by_deadline,
        "wait_seconds": group.wait_seconds,
    }


def _trajectory_from_state(state):
    trajectory = Trajectory.from_state_dict(state)
    # Only trainer recovery opts into expiry fallback. Public trajectory
    # roundtrips preserve the original data and routing handles unchanged.
    recover_routing_from_load(trajectory)
    return trajectory


def _shared_trajectory(state, restored):
    # Completed trajectories cannot change, so every saved copy of one ID is
    # the same rollout; unfinished ones restore independently. Rollout workers
    # receive groups whose trajectories are already restored.
    if isinstance(state, Trajectory):
        if not state.done:
            return state
        return restored.setdefault(state.id, state)
    if not state.get("done") or state.get("id") is None:
        return _trajectory_from_state(state)
    trajectory = restored.get(state["id"])
    if trajectory is None:
        trajectory = restored[state["id"]] = _trajectory_from_state(state)
    return trajectory


def group_from_state(state, restored=None):
    """Restore a completed group; ``restored`` shares trajectories by ID."""
    restored = {} if restored is None else restored
    return CompletedGroup(
        state["id"],
        decode_state(state["row"]),
        [_shared_trajectory(t, restored) for t in state["trajectories"]],
        state["final"],
        state["closed_by_deadline"],
        state["wait_seconds"],
    )
