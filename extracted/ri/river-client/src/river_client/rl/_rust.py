"""The Rust rollout core (``RolloutEngine(..., core="rust")``).

``river_client._ext.rollout``, built into river-client, owns the per-request sampling runtime:
the ready queue and admission slots, batching, submission envelopes,
retries, deadlines and result collection by polling or push. The engine
keeps its turn loop, group completion, environments, renderer, rewards and
checkpoints, and hands requests here instead of to its own dispatcher.

Each rollout's context lives in the core, varint-encoded as it goes on the
wire, and grows by the chunks a turn adds. The core never calls Python: it
wakes the event loop through a socket, and one ``drain()`` returns every
finished request. Results are parsed by the same code as the Python engine's,
so samples are identical. With a sampler that is not River's own, the core
still admits and batches requests and returns each batch to the engine's
Python sampling path.

Design and v1 scope: ``docs/design-rl-rust-core.md``.
"""

from __future__ import annotations

import asyncio
import itertools
import socket
import time
import uuid
from functools import partial

import numpy as np

from river_client import _extension, _subscription
from river_client.client import (
    _GRPC_MAX_MESSAGE_SIZE_BYTES,
    Model,
    Session,
    _group_sample_dicts,
    _native_sampling_session,
    _sampling_transport,
)
from river_client.sampling import MAX_SAMPLING_BATCH, result_transport
from river_client.rl.rendering import sampler_stops
from river_client.tokenizers import load_tokenizer
from river_client.types import (
    Checkpoint,
    RiverConnectionError,
    RiverError,
    RiverTimeoutError,
    SessionHeartbeatError,
)

# A sampling batch's results are polled this often, as the Python engine's.
_POLL_INTERVAL = 0.1
_HEALTH_INTERVAL = 1.0
_MAX_SAMPLE_TIMEOUT = 24 * 3600


class Unsupported(ValueError):
    """A feature the Rust core does not support yet; core="python" does."""

    def __init__(self, feature):
        super().__init__(
            f'RolloutEngine(core="rust") does not support {feature} yet; '
            'use core="python"'
        )


def load_core():
    """The rollout bindings, once the extension is checked to speak this
    client's protocol (a stale editable build may not)."""
    return _extension.load().rollout


def _source(call):
    """The sampling source behind a native ``submit_sampling_batch``, as the
    core's config, with the tokenizer and step results are parsed with."""
    owner = call.func.__self__
    keywords = call.keywords
    metrics_type = keywords.get("metrics_type", "")
    if isinstance(owner, Model):
        return (
            {
                "kind": "training",
                "model_id": owner._model_id,
                "metrics_type": metrics_type,
            },
            owner._tokenizer,
            lambda: owner._step,
            owner._session,
        )
    session = owner
    base_model = keywords.get("base_model")
    tokenizer = load_tokenizer(keywords.get("tokenizer"), base_model=base_model)
    checkpoint = keywords.get("checkpoint")
    if checkpoint is not None:
        step = checkpoint.step if isinstance(checkpoint, Checkpoint) else 0
        path = checkpoint.path if isinstance(checkpoint, Checkpoint) else checkpoint
        return (
            {
                "kind": "checkpoint",
                "checkpoint_path": path,
                "base_model": base_model,
                "metrics_type": metrics_type,
            },
            tokenizer,
            lambda: step,
            session,
        )
    return (
        {"kind": "base", "base_model": base_model, "metrics_type": metrics_type},
        tokenizer,
        lambda: 0,
        session,
    )


class _Context:
    """What a rollout's core context holds: the chunks of one ``_Prompt``."""

    __slots__ = ("chunks", "pushed")

    def __init__(self):
        self.chunks = None
        self.pushed = 0


class RustSampling:
    """The engine's ready queue and dispatcher, backed by the core."""

    def __init__(self, engine, module):
        self._engine = engine
        submit = getattr(engine.model, "submit_sampling_batch", None)
        self.native = (
            callable(submit) and _native_sampling_session(partial(submit)) is not None
        )
        self._requests = {}
        self._ids = itertools.count(1)
        self._rollouts = itertools.count(1)
        self._contexts = {}
        self._batches = set()
        self._pending = []
        self._session = None
        schedule = engine.schedule
        per_prompt = engine._independent_samples
        config = {
            "schedule": {
                "max_batch": schedule.max_batch,
                "window": schedule.window,
                "max_batch_bytes": schedule.max_batch_bytes,
                "slots": schedule.sample_request_limit,
                "per_prompt": per_prompt,
            },
            "threads": max(2, min(8, schedule.max_rpc_workers)),
            "native": None,
        }
        if self.native:
            call = partial(submit)
            source, self._tokenizer, self._step, self._session = _source(call)
            client = self._session._client
            if client._compression is not None:
                raise Unsupported("gRPC compression (Client(compression=...))")
            if self._session._before_poll is not None:
                raise Unsupported("Session(before_poll=...)")
            # As the Python submission path: retries of one envelope must stay
            # within the server's idempotency retention.
            if not 0 < engine.sample_timeout <= _MAX_SAMPLE_TIMEOUT:
                raise ValueError(
                    "sampling timeout must be positive and at most 24 hours"
                )
            config["endpoint"] = {
                "host": client._endpoint,
                "port": client._port,
                "tls": client._use_ssl,
                "metadata": [(k, v) for k, v in client._get_metadata()],
                "gzip": False,
                "max_message_bytes": _GRPC_MAX_MESSAGE_SIZE_BYTES,
                "enable_retries": client._enable_retries,
            }
            config["native"] = self._native_config(engine, source)
            # The transport the core runs with (TransportOptions and the
            # schedule's deprecated overrides, resolved).
            self.transport = config["native"]["transport"]
        else:
            config["endpoint"] = {
                "host": "localhost",
                "port": 0,
                "tls": False,
                "metadata": [],
                "gzip": False,
                "max_message_bytes": _GRPC_MAX_MESSAGE_SIZE_BYTES,
                "enable_retries": False,
            }
        self._reader, writer = socket.socketpair()
        self._reader.setblocking(False)
        try:
            self._core = module.Core(config, writer.fileno())
        finally:
            writer.close()
        self._woken = asyncio.Event()
        loop = asyncio.get_running_loop()
        loop.add_reader(self._reader.fileno(), self._wake)

    def _native_config(self, engine, source):
        transport = _sampling_transport(engine.model.submit_sampling_batch)
        overrides = engine.schedule._transport_overrides
        stream_window = overrides.get(
            "stream_window_bytes", transport.stream_window_bytes
        )
        max_poll_rpcs = overrides.get("max_poll_rpcs", transport.max_poll_rpcs)
        limit = engine.schedule.sample_request_limit
        mode = result_transport()
        capabilities = engine.server_capabilities
        push = mode == "stream" or (
            mode == "auto"
            and capabilities is not None
            and _subscription.FEATURE in getattr(capabilities, "features", ())
        )
        streams = _subscription.default_shards(limit)
        credit = engine._result_credit_bytes(
            transport.result_credit_bytes, "auto" if push else "poll", streams
        )
        template = {
            "temperature": float(engine.temperature),
            "top_p": float(engine.top_p),
            "top_k": int(engine.top_k),
            "stop": sampler_stops(engine.renderer),
            "logprobs": engine.top_logprobs if engine.top_logprobs else None,
            "return_expert_routing": bool(engine.return_expert_routing),
            "return_sampling_log_mass": bool(engine.filtered_sampling),
        }
        retained = None
        if engine._retained_kv:
            retained = {
                "max_staleness": engine.kv_cache.max_staleness,
                "refill_on_limit": engine.kv_cache.on_limit == "refill",
            }
        policy = {
            # Requests carry a pin only when the engine would send one; a
            # sampler bound to a fixed checkpoint ignores pins.
            "pins": getattr(engine.model, "checkpoint", None) is None,
            "latest_snapshot": engine._latest_snapshot_sampling,
            "retained_kv": retained,
        }
        return {
            "source": source,
            "template": template,
            "policy": policy,
            "transport": {
                "delivery": "push" if push else "poll",
                "max_poll_rpcs": max_poll_rpcs
                if max_poll_rpcs is not None
                else max(4, min(64, -(-limit // MAX_SAMPLING_BATCH))),
                "stream_window_bytes": stream_window,
                "result_credit_bytes": credit,
                "subscriptions": streams,
                "poll_interval": _POLL_INTERVAL,
                "silence": _subscription._SILENCE,
            },
            "sample_timeout": float(engine.sample_timeout),
        }

    def _wake(self):
        try:
            while self._reader.recv(4096):
                pass
        except BlockingIOError:
            pass
        self._woken.set()

    # The engine's ready queue.
    def qsize(self):
        return self._core.metrics()[1] + len(self._pending)

    async def put(self, item):
        self.put_nowait(item)

    def put_nowait(self, item):
        """Queue a request. Requests queued in one event-loop pass reach the
        core together, so they can share a batch as on the Python engine."""
        priority, counter, request = item
        # The engine queues ((group priority, -predicted length), counter).
        group_priority, length = (
            priority if isinstance(priority, tuple) else (priority, 0)
        )
        if any(chunk["type"] != "text" for chunk in request.prompt):
            raise Unsupported("image prompts")
        # Only the core's own submissions need the context; Python samplers
        # receive the request's prompt.
        rollout = self._sync_context(request.member) if self.native else 0
        id = next(self._ids)
        self._requests[id] = request
        request.member._core_request = id
        if self.native:
            request._model_step = self._step()
        compat, pin, anchor, previous, kv_group = self._policy_fields(request)
        self._pending.append(
            (
                id,
                rollout,
                int(group_priority),
                float(-length),
                counter,
                int(request.cap),
                request.estimated_bytes,
                int(request.seed),
                (compat, kv_group, pin, anchor, previous),
                # -1: a routing chunk without a start ("generated").
                -1 if request.routing_start == "generated" else request.routing_start,
            )
        )
        if len(self._pending) == 1:
            asyncio.get_running_loop().call_soon(self._flush)
        request.future.add_done_callback(partial(self._settled, id))

    def _flush(self):
        # A request settled before it reached the core (cancelled or stopped;
        # its done callbacks may not have run yet) never does.
        pending = [
            p
            for p in self._pending
            if p[0] in self._requests and not self._requests[p[0]].future.done()
        ]
        self._pending = []
        if pending:
            self._core.enqueue_many(pending)

    def _policy_fields(self, request):
        engine = self._engine
        raw_group = str(request.member.traj._kv_cache_group)
        if request.pin is not None:
            # Its own batch, pinned, without a retained-KV policy (still carries
            # trajectory routing_key on InferencePrompt.routing_key).
            return f"pin\0{request.pin}", request.pin, "", "", raw_group
        if engine.sampling_policy == "trajectory":
            pin = request.pinned_policy_id or ""
            return pin, pin, "", "", raw_group
        if not engine._retained_kv:
            return "", "", "", "", raw_group
        anchor = request.kv_anchor_id or ""
        previous = request.previous_policy_id or ""
        group = str(uuid.UUID(raw_group))
        return f"{anchor}\0{previous}", "", anchor, previous, group

    def _sync_context(self, member):
        """Brings the core's copy of a rollout's context up to date."""
        rollout = getattr(member, "_core_rollout", None)
        if rollout is None:
            rollout = member._core_rollout = next(self._rollouts)
            self._contexts[rollout] = _Context()
        context = self._contexts[rollout]
        chunks = member.prompt.chunks
        reset = context.chunks is not chunks
        if reset:
            context.chunks, context.pushed = chunks, 0
        new = [
            np.ascontiguousarray(chunk["tokens"], dtype=np.int32)
            for chunk in chunks[context.pushed :]
        ]
        if new or reset:
            self._core.extend(rollout, reset, new)
        context.pushed = len(chunks)
        return rollout

    def stop(self, member):
        """A member was stopped (its group closed): a request of its not yet
        submitted never is, as the Python engine checks before submitting."""
        from .engine import _RolloutStopped

        request = self._requests.get(getattr(member, "_core_request", None))
        if request is None or request.future.done():
            return
        queued = any(p[0] == member._core_request for p in self._pending)
        if queued or self._core.withdraw(member._core_request):
            request.future.set_exception(_RolloutStopped())

    def forget(self, member):
        """A rollout's run of turns ended: drop its context."""
        rollout = getattr(member, "_core_rollout", None)
        if rollout is not None:
            self._core.forget(rollout)
            del self._contexts[rollout]
            member._core_rollout = None

    def _settled(self, id, future):
        request = self._requests.pop(id, None)
        if request is None:
            return
        # Nothing to withdraw once submitted; a request still queued never is.
        self._core.withdraw(id)
        if self._engine._independent_samples:
            self._core.release(id)

    # The engine's dispatcher.
    async def run(self):
        health = asyncio.create_task(self._watch_health()) if self.native else None
        try:
            while True:
                await self._woken.wait()
                self._woken.clear()
                self._handle(self._core.drain())
        finally:
            if health is not None:
                health.cancel()

    async def _watch_health(self):
        while True:
            await asyncio.sleep(_HEALTH_INTERVAL)
            try:
                self._session._check_heartbeat_health()
            except SessionHeartbeatError as error:
                self._core.fail_all(str(error), error.status_code)
                for request in list(self._requests.values()):
                    if not request.future.done():
                        request.future.set_exception(error)

    def _handle(self, events):
        engine = self._engine
        for event in events:
            kind = event[0]
            if kind == "batch":
                _, batch, ids = event
                requests = [self._requests[id] for id in ids if id in self._requests]
                task = asyncio.create_task(self._sample(batch, requests))
                self._batches.add(task)
                task.add_done_callback(self._batches.discard)
                continue
            request = self._requests.get(event[1])
            if request is None or request.future.done():
                continue
            try:
                if kind == "result":
                    engine._accept_sample(
                        request, self._parse(request, event[2], event[3])
                    )
                else:
                    raise _error(*event[2:])
            except Exception as error:  # noqa: BLE001 - delivered to the rollout
                if not request.future.done():
                    request.future.set_exception(error)

    def _parse(self, request, handle, inference):
        from river_client._proto import pb2

        engine = self._engine
        response = pb2.InferenceResponse.FromString(inference)
        return _group_sample_dicts(
            Session._inference_to_dicts(response),
            num_prompts=1,
            num_samples=1,
            tokenizer=self._tokenizer,
            max_tokens=request.cap,
            model_step=request._model_step,
            request_id=handle,
            return_prompt_logprobs=False,
            return_prompt_token_ids=False,
            return_sampling_log_mass=engine.filtered_sampling,
            submitted_prompt_token_ids=None,
            routing_starts=[request.routing_start],
        )[0][0]

    async def _sample(self, batch, requests):
        """A batch for the engine's own sampler (callback mode)."""
        started = time.monotonic()
        try:
            if requests:
                await self._engine._sample(requests)
        finally:
            self._core.finish_batch(len(requests), time.monotonic() - started)
            if not self._engine._independent_samples:
                self._core.release(batch)

    def metrics(self):
        metrics, ready = self._core.metrics()
        return metrics, ready + len(self._pending)

    async def aclose(self):
        for task in list(self._batches):
            task.cancel()
        await asyncio.gather(*self._batches, return_exceptions=True)
        asyncio.get_running_loop().remove_reader(self._reader.fileno())
        await asyncio.get_running_loop().run_in_executor(None, self._core.close)
        self._reader.close()


def _error(handle, kind, message, status, details):
    if kind == "connection":
        return RiverConnectionError(message, status_code=status, details=details)
    if kind == "timeout":
        return RiverTimeoutError(message, request_id=handle)
    if kind == "invalid":
        return ValueError(message)
    return RiverError(message)
