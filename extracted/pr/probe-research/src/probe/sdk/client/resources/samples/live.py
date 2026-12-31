"""LiveSamplesMixin, Client's methods: which rollouts run now, one watched rollout's turns, and the asks on one rollout
(cancel, retry, watch), each a dict as the route answers it (twin: app/runs/samples). Old `*sample*` names: one
release (`client/renamed.py`)."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any
from urllib.parse import quote

from probe.generated.api_paths import (
    RUN_SAMPLES_LIVE,
    RUN_SAMPLES_LIVE_BY_ATTEMPT_ID_CANCEL,
    RUN_SAMPLES_LIVE_BY_ATTEMPT_ID_RETRY,
    RUN_SAMPLES_LIVE_BY_ATTEMPT_ID_TURNS,
    RUN_SAMPLES_LIVE_BY_ATTEMPT_ID_WATCH,
)

from .....generated.records import CommandKind
from ...renamed import make_renamed


def _quote(value: Any) -> str:
    return quote(str(value), safe="")


class LiveSamplesMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client."""

    def list_live_rollouts(
        self,
        run_id: str,
        *,
        states: Iterable[str] | None = None,
        hung_after: str | None = None,
        window: str | None = None,
        limit: int | None = None,
    ) -> dict:
        """`GET /v1/runs/{id}/samples/live`: which rollouts run now, which are slow, hung or abandoned, and what is
        failing (`LiveSampleList`). ``states``: running, hung, abandoned, superseded, ended (default the first
        three); ``hung_after`` / ``window``: `10m`."""
        query: dict[str, Any] = {"state": [str(state) for state in states or ()]}
        for name, value in (("hung_after", hung_after), ("window", window), ("limit", limit)):
            if value is not None:
                query[name] = value
        return self.transport.get(RUN_SAMPLES_LIVE.format(run_ref=_quote(run_id)), params=query)

    def list_live_turns(self, run_id: str, attempt_id: str, *, after: int | None = None,
                        limit: int | None = None) -> dict:  # fmt: skip
        """`GET /v1/runs/{id}/samples/live/{attempt}/turns`: a watched rollout's turns by seq, after ``after``
        (`LiveTurnList`; pass back its `next_after`)."""
        query = {name: value for name, value in (("after", after), ("limit", limit)) if value is not None}
        return self.transport.get(RUN_SAMPLES_LIVE_BY_ATTEMPT_ID_TURNS.format(run_ref=_quote(run_id), attempt_id=_quote(attempt_id)),
                                  params=query or None)  # fmt: skip

    def ask_rollout_command(self, run_id: str, attempt_id: str, kind: CommandKind, *, note: str | None = None) -> dict:
        """Ask a live rollout's producer to cancel, retry or watch it: the command as written, `open` for its
        producer, or `refused` at once with `reason` (its producer cannot do it, or holds the rollout no more)."""
        asks = {CommandKind.CANCEL: self.cancel_live_rollout, CommandKind.RETRY: self.retry_live_rollout,
                CommandKind.WATCH: self.watch_live_rollout}  # fmt: skip
        if kind not in asks:
            raise ValueError(f"a rollout is asked to cancel, retry or watch, not {kind!r}")
        return asks[CommandKind(kind)](run_id, attempt_id, note=note)

    def cancel_live_rollout(self, run_id: str, attempt_id: str, *, note: str | None = None) -> dict:
        """`POST /v1/runs/{id}/samples/live/{attempt}/cancel`: stop it by its framework's safe path."""
        return self.transport.post(RUN_SAMPLES_LIVE_BY_ATTEMPT_ID_CANCEL.format(run_ref=_quote(run_id), attempt_id=_quote(attempt_id)),
                                   _build_ask(note))  # fmt: skip

    def retry_live_rollout(self, run_id: str, attempt_id: str, *, note: str | None = None) -> dict:
        """`POST /v1/runs/{id}/samples/live/{attempt}/retry`: a fresh attempt in its slot; the answer names it."""
        return self.transport.post(RUN_SAMPLES_LIVE_BY_ATTEMPT_ID_RETRY.format(run_ref=_quote(run_id), attempt_id=_quote(attempt_id)),
                                   _build_ask(note))  # fmt: skip

    def watch_live_rollout(self, run_id: str, attempt_id: str, *, note: str | None = None) -> dict:
        """`POST /v1/runs/{id}/samples/live/{attempt}/watch`: its live turns for 10 min (ask again to renew)."""
        return self.transport.post(RUN_SAMPLES_LIVE_BY_ATTEMPT_ID_WATCH.format(run_ref=_quote(run_id), attempt_id=_quote(attempt_id)),
                                   _build_ask(note))  # fmt: skip

    # The old names, one release (RL agent reads PR1): each warns.
    list_live_samples = make_renamed(list_live_rollouts, "list_live_samples")
    ask_sample_command = make_renamed(ask_rollout_command, "ask_sample_command")
    cancel_live_sample = make_renamed(cancel_live_rollout, "cancel_live_sample")
    retry_live_sample = make_renamed(retry_live_rollout, "retry_live_sample")
    watch_live_sample = make_renamed(watch_live_rollout, "watch_live_sample")


def _build_ask(note: str | None) -> dict:
    """The ask's body (`CommandAsk`)."""
    return {"note": note} if note else {}
