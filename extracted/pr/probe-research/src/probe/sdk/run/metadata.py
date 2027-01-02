"""MetadataMixin, Run's methods: describe the run -- tags, foreign-key links, metric expectations,
ambient unit/context labels."""

from __future__ import annotations
from typing import Any

from ...foundation.safe_warn import safe_warn as _diagnostics
from ...generated.records import RunType
from .. import agent_session
from ..values.run_type import to_run_type
from ..values.total_steps import to_total_steps
from .context.context import FailureContext, UnitContext
from probe.sdk.routes import WriteOp, path_for


#: A row's run type that proves it was declared: an undeclared run reads `general` too.
_PINNING_TYPES = frozenset({RunType.SFT.value, RunType.RL.value})


def make_metadata_patch(held: dict[str, Any], changes: dict[str, Any] | None = None) -> dict[str, Any]:
    """The run PATCH fields that write ``changes`` over ``held``, the metadata its writer read earlier: the PATCH replaces
    metadata whole, so what was read goes back too. Its `intent` is only carried (`keep_intent`): the server keeps the one
    the run has by then, and an older server, which replaces everything, loses none."""
    body: dict[str, Any] = {"metadata": {**held, **(changes or {})}}
    if "intent" in held and "intent" not in (changes or {}):
        body["keep_intent"] = True
    return body


class MetadataMixin:
    """Part of Run: its methods run with `self` the Run; compose() folds them into Run."""

    # -- below-run coordinates ----------------------------------------------
    def unit(
        self,
        *,
        coords: dict[str, Any] | None = None,
        labels: dict[str, Any] | None = None,
    ) -> UnitContext:
        """Ambient coordinate context for everything logged inside the block::

            with run.unit(coords={"rank": 0}, labels={"sample": 3}):
                run.log({"loss": 0.42}, step=12)   # dimensions/labels merged in
                with run.unit(labels={"uid": "p1"}):
                    ...                            # nested: child = parent ∪ child

        ``coords`` are the bounded grouping axes (SERIES identity: rank/split/...,
        never a per-sample id and never the step axis — an ambient coord is applied
        to EVERY point in the block, so a per-sample one shreds the block into
        one-point series, see :meth:`log`); ``labels`` are unbounded per-sample
        drill-down ids (POINT identity only). Nested units merge with
        the child winning per key; a key in both maps stays a coord and a
        different label value is sent as ``<key>.label``. Maps past Probe's limits
        are stored in a short form, never refused, with one warning (DESIGN.md
        in ``sdk/run/context``). The context is contextvar-
        scoped: thread- and asyncio-task-local, restored on exit, and folded into
        payloads at call time so spooled writes replay with the coordinate that
        was ambient when the value was produced."""
        return UnitContext(coords=coords, labels=labels, run_id=self.id)

    def context(self, **ids: Any) -> FailureContext:
        """Name what the block is processing, for crash reports ONLY::

            for epoch in range(epochs):
                for i, batch in enumerate(loader):
                    with run.context(batch_id=i, epoch=epoch):
                        train_step(batch)   # its run.log() calls are unchanged

        If the block raises, the run's crash report -- and the crash email --
        names the batch, sample or epoch it died on. Unlike :meth:`unit`,
        nothing is stamped onto what is logged inside: no dimensions, no
        labels, so every curve plots exactly as it would without the block.

        Keys: ``batch_id``, ``sample_id`` (also ``sample``/``example_id``/
        ``row_id``), ``task_id``, ``prompt_id``, ``epoch``, ``step``,
        ``split``, ``phase``, ``dataset``, ``model``. Values are ints or
        strings; any other value, and any other key, is dropped. Nested blocks
        merge with the inner one winning per key, and exit restores the outer
        state (thread- and asyncio-task-local). No I/O, never raises: cheap
        enough to enter once per batch."""
        return FailureContext(self.id, ids)

    # -- tags ----------------------------------------------------------------
    @property
    def tags(self) -> list[str]:
        return list(self._data.get("tags") or [])

    def set_tags(self, tags: list[str], *, strict: bool | None = None):
        """REPLACE the run's whole tag list ([] clears). The server normalizes
        to lowercase-kebab and 422s past the caps (CONTRACT.md "tags").
        Granular add/remove is the CLI ``probe run tag`` verb's
        read-modify-write job, not a server op.

        A pre-0066 backend would silently drop the field and 200 the old row;
        the response is verified so that no-op cannot masquerade as success.
        A spooled fail-open write returns None (unverifiable until flush).

        sync=True: that verification is the whole point of the method, and it
        only runs on a returned row -- under async this write journals, `data`
        is None, and the guard silently never fires for the SDK callers it was
        written for. `run.tags` would also keep reporting the pre-write list.
        One tag write per run is not loop traffic, so the round trip is free
        in the only sense that matters here."""
        data = self._client.send(
            "PATCH", path_for(WriteOp.RUN_PATCH, self.id), {"tags": list(tags)}, strict=strict
        )
        if data:
            self._client._verify_tags_written(list(tags), data, "PATCH /v1/runs/{id}")
            self._data = data
        return data

    # -- foreign keys (shadow-SoT handles) ----------------------------------
    def link(self, *, strict: bool | None = None, **foreign_keys: Any):
        """Attach foreign keys (wandb_run_id, mlflow_run_id, s3_prefix, ...) to the
        real ``runs.foreign_keys`` column (fold #8). The server merges per-key
        new-wins via RunPatch, so a late-discovered id attaches without clobbering
        earlier keys and no read-modify-write round-trip is needed."""
        data = self._client.write(
            "PATCH", path_for(WriteOp.RUN_PATCH, self.id), {"foreign_keys": foreign_keys}, strict=strict
        )
        if data:
            self._data = data
        return data

    # -- run type (0495) -----------------------------------------------------
    @property
    def run_type(self) -> str:
        """``sft``, ``rl`` or ``general``; a run nobody declared reads ``general``, as the server reads it."""
        return self._data.get("run_type") or RunType.GENERAL.value

    def set_run_type(self, run_type: str | RunType, *, is_automatic: bool = False):
        """Say what the run is: ``sft`` (supervised fine-tuning), ``rl`` (shows its RL tabs) or
        ``general``.

        A plain call is a choice and overwrites. ``is_automatic=True`` (sent as ``composed``) is a
        library's declaration: the server applies it only to a run whose type nobody set, so it never
        overrides a person's choice. Fail-open like :meth:`link` (the client's own policy decides)."""
        body = {"run_type": to_run_type(run_type)}
        if is_automatic:
            body["authored_by"] = agent_session.AUTHORSHIP_COMPOSED
        return self._send_declared("run_type", body, is_automatic)

    def _send_declared(self, field: str, body: dict, is_automatic: bool) -> dict | None:
        """PATCH one declared ``field`` as this attempt (one that took over refuses it); the handle reads the answer, or
        (queued, no answer yet) what it sent."""
        if self.write_epoch is not None:
            body["write_epoch"] = self.write_epoch
        data = self._client.write("PATCH", path_for(WriteOp.RUN_PATCH, self.id), body)
        if data:
            self._data = data
        elif not is_automatic or self._data.get(field) is None:
            self._data = {**self._data, field: body[field]}
        return data

    # -- pinned metrics (T32) --------------------------------------------------
    def set_chart(self, key: str, *, title: str) -> None:
        """Name this run's chart. An offline run queues the title for ``probe sync``."""
        from ..client import normalize_chart_title

        self._client.write(
            "PUT", path_for(WriteOp.CHART_TITLE, self.id), {"metric_key": key, "title": normalize_chart_title(title)},
            blocking=False,
        )

    def _send_key_metrics(self, key_metrics: list[dict[str, str]], *, run_type: str | None) -> None:
        """Pin this run type's key metrics (``to_key_metrics``'s pairs) for the project, once. Only when the type is
        declared (``run_type``, else this run's row reading ``sft`` or ``rl``): an undeclared run reads Other, whose
        list it would fill. A best-effort write (``blocking=False``): queued after the create and any type PATCH,
        set aside on a transient failure, so it never holds the run's metrics or close; a 4xx is dropped."""
        declared = run_type or (self._data.get("run_type") if self._data.get("run_type") in _PINNING_TYPES else None)
        if declared is None:
            _diagnostics.warn("probe: key_metrics were not pinned: pass run_type=... with key_metrics")
            return
        try:
            self._client.write(
                "PUT", path_for(WriteOp.KEY_METRICS, self.id), {"key_metrics": key_metrics}, blocking=False
            )
        except Exception:  # noqa: BLE001 -- pins never stop training
            pass

    # -- total steps (0515) ---------------------------------------------------
    @property
    def total_steps(self) -> int | None:
        """The step of the run's last logged point, or None when unknown."""
        return self._data.get("total_steps")

    def set_total_steps(self, total_steps: int, *, is_automatic: bool = False):
        """Say the step of the run's last logged point (its progress reads ``current/total``).

        A plain call is a choice and overwrites. ``is_automatic=True`` (sent as ``composed``) is a trainer's own
        count: it replaces only a total a trainer counted, never yours. Fail-open like :meth:`set_run_type`."""
        body: dict = {"total_steps": to_total_steps(total_steps)}
        if is_automatic:
            body["authored_by"] = agent_session.AUTHORSHIP_COMPOSED
        return self._send_declared("total_steps", body, is_automatic)

    # -- declared metric ranges (0263) ----------------------------------------
    def expect(self, ranges: dict[str, Any], *, strict: bool | None = None):
        """Declare where metrics should stay; Probe emails you when one leaves.

        ::

            run.expect({
                "val/acc": (0.5, 1.0),      # email if it goes below 0.5 or above 1
                "train/loss": (None, 20),   # None = no limit on that side
            })

        OPTIONAL AND ADDITIVE. Call it once after the run opens -- before the
        training loop is the natural place -- or at any time later: every value
        already logged for the key is judged too. Calling it again adds or
        changes ranges (an unchanged range keeps its alert state, so a relaunch
        does not re-send an email); ``{"key": None}`` removes one. A range covers
        every series of that key (all ranks and coordinates).

        IT NEVER BREAKS THE SCRIPT: a malformed entry is dropped with a warning,
        and delivery is fail-open like :meth:`log` unless ``strict=True``.
        Returns the server's run row, or None when nothing was sent."""
        from .context import expectations as _expectations

        wire, problems = _expectations.normalize(ranges)
        if strict and problems:
            # The CLI asked: a range it cannot record is an error, not a warning.
            raise ValueError("; ".join(problems))
        try:
            # `_diagnostics.warn`, never `warnings.warn`: under `-W error` a plain
            # warning RAISES, and an optional add-on must not end a training run.
            for problem in problems:
                _diagnostics.warn(f"probe.expect: dropped {problem}", stacklevel=2)
            if not wire:
                return None
            data = self._client.write(
                "PATCH",
                path_for(WriteOp.RUN_PATCH, self.id),
                {"metric_expectations": wire},
                strict=strict,
            )
        except Exception as exc:  # noqa: BLE001 -- an optional add-on cannot break the run
            if strict:
                raise
            _diagnostics.warn(f"probe.expect: not recorded ({exc})", stacklevel=2)
            return None
        if data:
            self._data = data
        return data
