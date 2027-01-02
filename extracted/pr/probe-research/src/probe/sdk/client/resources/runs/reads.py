"""RunReadsMixin, Client's methods: read, update, fork and delete one run: sandbox base state,
bundle and reproduce (twin: app/runs)."""

from __future__ import annotations

from probe.generated.api_paths import (
    PROJECT_EXPERIMENT_REPRODUCE,
    RUN,
    RUNS_FAILURES,
    RUN_BUNDLE,
    RUN_CHART_OPENING,
    RUN_CODE_OLD_COPY,
    RUN_DATA,
    RUN_LINEAGE,
    RUN_README,
    RUN_REPRODUCE,
    RUN_SANDBOX_STATE_BASE_STATE_CLAIM,
    RUN_SANDBOX_STATE_DIFF,
    RUN_SANDBOX_STATE_FILE,
)
from probe.generated.enums import RunStatus
from .... import agent_session

from .... import errors
from ....values.run_type import to_run_type
from ....values.total_steps import to_total_steps


# Late import to avoid a cycle at module load (Run needs Client, Client returns Run).
from ....run.run import Run  # noqa: E402
from probe.sdk.routes import WriteOp, path_for

#: Runs one `get_run_failures` call may name (the server's cap).
MAX_FAILURE_IDS = 20


class RunReadsMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client."""

    # -- fork (0185) ---------------------------------------------------------
    def fork_run(
        self,
        source: str,
        *,
        step: int | None = None,
        name: str | None = None,
        **run_kw,
    ) -> Run:
        """Open a NEW run that continues ``source`` from ``step``, leaving the
        source untouched and unmarked — the keep-both alternative to
        ``Rewind``.

        W&B's fork shape: the new run carries ``parent_relation="fork"`` plus
        ``fork_of``/``fork_step`` foreign keys and logs from the checkpoint
        step onward under its own identity, so both curves survive. Works from
        any source status — a fork reads the source's row and writes nothing
        to it (unlike ``supersede``, which is a from-scratch RETRY and tags a
        dead incumbent ``superseded``).
        """
        src = self.get_run(source)
        # No name made up here: `<source>-fork` would read as a chosen one, and nobody would fix it.
        kw = dict(run_kw, parent_run_id=src["id"], parent_relation="fork")
        experiment_id = src.get("experiment_id")
        if experiment_id:
            run = self.create_run(
                experiment_id, name or None, project_id=src.get("project_id"), **kw
            )
        elif src.get("project_id"):
            run = self.create_project_run(src["project_id"], name or None, **kw)
        elif "project_id" in src:
            # Unfiled (an older CLI made it): no home to inherit.
            raise errors.build_unfiled_parent_error(source)
        else:
            raise errors.ValidationError(
                f"run {source} reports neither an experiment nor a project — this "
                "research-os backend predates project-direct runs (0054)."
            )
        links: dict = {"fork_of": src["id"]}
        if step is not None:
            links["fork_step"] = step
        # link() is the sanctioned foreign-keys surface; per-key new-wins.
        run.link(**links)
        return run

    # -- runs (read) --------------------------------------------------------
    def get_run(self, run_id: str) -> dict:
        """``GET /v1/runs/{ref}``, a run id or petname, sent as one path segment: a `#` or `?` in it is the ref's,
        never a fragment or query that cuts it short (`foo#x` is no name for run `foo`)."""
        from urllib.parse import quote

        return self.transport.get(RUN.format(run_ref=quote(str(run_id), safe='')))

    def get_run_failures(self, run_ids: list[str]) -> list[dict]:
        """Why each failed or crashed run failed (`GET /v1/runs/failures`, at most
        `MAX_FAILURE_IDS`): its cause, exception, exit code and last log lines. A run that did not
        fail is left out. A server from before the route raises `NotFoundError`."""
        if len(run_ids) > MAX_FAILURE_IDS:
            raise ValueError(f"at most {MAX_FAILURE_IDS} runs per call, got {len(run_ids)}")
        data = self.transport.get(RUNS_FAILURES, params={"ids": ",".join(run_ids)})
        return list((data or {}).get("failures") or [])

    def claim_sandbox_base_state(self, run_id: str, ref: str, owner_key: str) -> dict:
        """Atomically elect one begin-state capturer for a run-local ref.

        This is intentionally synchronous: a queued claim cannot tell the
        caller whether to archive the environment it is about to execute.
        """
        return self.transport.post(
            RUN_SANDBOX_STATE_BASE_STATE_CLAIM.format(run_ref=run_id),
            {"ref": ref, "owner_key": owner_key},
        )

    def update_run(
        self,
        run_id: str,
        *,
        name: str | None = None,
        description: str | None = None,
        notes: str | None = None,
        status: str | None = None,
        authored_by: str | None = None,
        expected_name: str | None = None,
        run_type: str | None = None,
        total_steps: int | None = None,
        hidden: bool | None = None,
        email_alerts: bool | None = None,
        exit_code: int | None = None,
        exit_reason: str | None = None,
        write_epoch: int | None = None,
        can_queue: bool = False,
    ) -> dict | None:
        """PATCH /v1/runs/{id} — amend a run's authored fields, status, type, total steps or flags.

        ``exit_code`` / ``exit_reason`` record how the run's process ended as seen from outside it (`kubectl
        describe pod`: 137, ``OOMKilled``): the run's failure reason reads them. A server that does not declare
        ``run_exit_record`` would drop them with a 200, so they raise `ValidationError` there, nothing sent.
        ``write_epoch``: the attempt the write belongs to (a `run start` lease's); Probe refuses it (409) once the run
        moved past that attempt, so a superseded attempt's exit never lands on the one that took over.

        ``expected_name`` makes a ``name`` write a compare-and-set: the name read before it, so a rename
        meanwhile refuses the write (409) instead of being overwritten. It marks the script's own name
        being applied to the run its launcher opened (a ``probe exec`` join), so the name goes out like a
        create-time one: undeclared and kept, unless Probe composed it (``agent_session.ComposedName``).

        ``status`` CORRECTS the run's recorded status: no ``started_at``, no
        ``write_epoch``, and a finished status re-sends the run's recorded
        ``ended_at`` (now, if it has none), so the run's start, end and duration
        stay as recorded and the server takes the correction over a close it keeps
        for the run's data (I15d), which only a launcher's finalizer, naming no
        end, never replaces. Closing a run you are running is ``Run.finish``
        (``probe run end``), which stamps the end time.

        0220: a run carries no authored document -- see ``update_project`` and
        ``update_experiment``, whose ``document`` is the Overview page's marked
        block. Read immediately before editing and preserve useful
        sections; ``""`` clears it. A line containing only
        ``[README](https://github.com/owner/repo)`` embeds that README and derives
        the run's read-only ``repo`` field.

        ``notes`` (server 0096) is the door that matters most for that field: a
        run's caveat is nearly always learned after the run finished. It is NOT a
        second description — a description says what the run is, notes says what a
        later reader should distrust about it, and writing the caveat into
        ``description`` means destroying the description to keep it.

        ``run_type`` (``general``, ``sft`` or ``rl``) is a choice and overwrites whatever was declared; so is
        ``total_steps``, the step of the run's last logged point.

        ``hidden`` keeps the run out of the dashboard's run lists; ``email_alerts=False`` emails no one about it
        (its agent still hears). Neither counts as activity: the run's ``updated_at`` stays put (0586).

        Omitting a field leaves it alone; passing ``""`` for ``notes`` clears it.

        ``can_queue``: a send Probe did not answer (unreachable, a 5xx) is queued under the client's own rules
        (`Client.write`) and None returned, instead of raising (outbox T9.12)."""
        body = {
            key: value
            for key, value in {
                "name": name,
                "description": description,
                "notes": notes,
                "status": status,
                "run_type": to_run_type(run_type) if run_type is not None else None,
                "total_steps": to_total_steps(total_steps) if total_steps is not None else None,
                "hidden": bool(hidden) if hidden is not None else None,
                "email_alerts": bool(email_alerts) if email_alerts is not None else None,
                "exit_code": exit_code,
                "exit_reason": exit_reason,
            }.items()
            if value is not None
        }
        if not body:
            raise ValueError(
                "update_run needs at least one of name/description/notes/status/run_type/total_steps/hidden/"
                "email_alerts/exit_code/exit_reason"
            )
        if write_epoch is not None:  # a fence input, never a field to set
            body["write_epoch"] = write_epoch
        if (exit_code is not None or exit_reason is not None) and not self.supports_feature("run_exit_record"):
            raise errors.ValidationError(
                "this Probe server cannot record a run's exit code or reason yet (feature run_exit_record); "
                "nothing was sent"
            )
        if status in (RunStatus.completed, RunStatus.failed, RunStatus.canceled, RunStatus.crashed):
            from ....run.metrics.values import _now

            body["ended_at"] = (self.get_run(run_id) or {}).get("ended_at") or _now()
        # AFTER the emptiness check, deliberately. `authored_by` declares who
        # wrote the OTHER fields; on its own it declares authorship of nothing,
        # and letting it satisfy "at least one field to set" would turn a
        # no-op call into a PATCH.
        if expected_name is not None and name is not None:
            body["expected_name"] = expected_name
        if expected_name is not None and set(body) == {"name", "expected_name"}:
            # The script's own name alone, like a create-time name; a description or note beside it is not.
            body = make_script_name_patch(str(name), expected_name, authored_by)
        else:
            _put_authorship(body, authored_by)
        if can_queue:
            row = self.write("PATCH", path_for(WriteOp.RUN_PATCH, run_id), body)
        else:
            row = self.transport.patch(path_for(WriteOp.RUN_PATCH, run_id), body)
        if row is not None:
            self._warn_if_notes_dropped(notes, row, "runs")
        return row

    def run_bundle(
        self, run_id: str, *, source_read_contract: str | None = None, include: str | None = None
    ) -> dict:
        """GET /v1/runs/{id}/bundle. A SOURCE-BACKED run (a W&B mirror, say)
        answers 422 `unsupported_source_query` unless the caller names the
        coverage read contract: its metric catalog carries the provider's
        coverage receipts, which an older client would render as exact. Pass
        ``source_read_contract=SOURCE_READ_CONTRACT`` where the caller reads
        those receipts (or ignores the catalog); the default sends nothing. ``include="metrics"``
        reads only the run, its metric catalog, chart settings and key metrics (an older server
        ignores it and sends the whole bundle)."""
        params = {
            key: value
            for key, value in (("source_read_contract", source_read_contract), ("include", include))
            if value
        }
        return self.transport.get(RUN_BUNDLE.format(run_ref=run_id), params=params or None)

    def run_chart_opening(self, run_id: str, *, candidate_keys: list[str] | None = None) -> dict | None:
        """Read the bounded native catalog for a run's first chart. Returns None for unsupported runs.

        Supply candidate metric keys to include their families beside the run's pins. In live mode the
        catalog digest describes metadata only; a separate point read must supply its own receipt.
        """
        query = {"candidate_key": candidate_keys} if candidate_keys else None
        return self.transport.get(RUN_CHART_OPENING.format(run_ref=run_id), params=query)

    def run_reproduce(self, run_id: str) -> dict:
        """GET /v1/runs/{id}/reproduce — the server-assembled reproduction record:
        execution record, launch context, restore command, code snapshot,
        inputs-decision (content inlined when small), notes, lockfiles, lineage
        edges, per-event env refs, and a completeness verdict. This is a thin
        passthrough on purpose — the backend is the one place that reads every
        piece together (research-os app/read_models/reproduce.py). A run captured
        before capture-core answers 200 with a degraded body, never a 404."""
        return self.transport.get(RUN_REPRODUCE.format(run_ref=run_id))

    def experiment_reproduce(
        self, experiment_id: str, *, version: int | None = None, project_id: str | None = None
    ) -> dict:
        """GET /v1/projects/{P}/experiments/{E}/reproduce — per-run reproduction summaries (a
        map, not N full assemblies; each summary carries a `reproduce_url` for
        drill-down). `version` pins against a minted experiment_versions manifest;
        omitted reads live rows."""
        params = {"version": version} if version is not None else None
        return self._on_experiment(
            lambda p, e: self.transport.get(
                PROJECT_EXPERIMENT_REPRODUCE.format(project_ref=p, experiment_ref=e), params=params
            ),
            experiment_id,
            project_id,
        )

    def run_lineage(self, run_id: str) -> dict:
        return self.transport.get(RUN_LINEAGE.format(run_ref=run_id))

    def get_old_code_copy(self, run_id: str, *, paths: list[str] | None = None, cursor: str | None = None) -> dict:
        """One page of the copy of its code a run of an older Probe holds: ``archives`` and ``files``, only those at
        ``paths`` (at most 100) when given. A newer run holds none: its code is a commit and a diff."""
        query = {key: value for key, value in (("path", paths), ("cursor", cursor)) if value}
        return self.transport.get(RUN_CODE_OLD_COPY.format(run_ref=run_id), params=query or None)

    def get_run_data(self, run_id: str) -> dict:
        """``GET /v1/runs/{id}/data``: the datasets and checkpoints a run used and made (Uses / Used by)."""
        return self.transport.get(RUN_DATA.format(run_ref=run_id))

    def get_run_readme(self, run_id: str) -> dict:
        """``GET /v1/runs/{id}/readme``: the README of the repo a run points at (`markdown` + source)."""
        return self.transport.get(RUN_README.format(run_ref=run_id))

    def get_sandbox_diff(
        self, run_id: str, trial: str, *, should_include_unchanged: bool | None = None, path_prefix: str | None = None,
        cursor: str | None = None, limit: int | None = None,
    ) -> dict:
        """``GET /v1/runs/{id}/sandbox-state/diff``: one page of a trial's begin/end filesystem diff, plus counts."""
        filters = {
            key: value
            for key, value in {
                "trial": trial, "include_unchanged": should_include_unchanged, "path_prefix": path_prefix,
                "cursor": cursor, "limit": limit,
            }.items()
            if value is not None
        }
        return self.transport.get(RUN_SANDBOX_STATE_DIFF.format(run_ref=run_id), params=filters)

    def get_sandbox_file(self, run_id: str, trial: str, path: str, *, phase: str | None = None) -> dict:
        """``GET /v1/runs/{id}/sandbox-state/file``: one file of a trial's sandbox, at its begin or end ``phase``."""
        filters = {"trial": trial, "path": path, **({"phase": phase} if phase is not None else {})}
        return self.transport.get(RUN_SANDBOX_STATE_FILE.format(run_ref=run_id), params=filters)

    # -- lifecycle (delete = move to the trash) -----------------------------
    def delete_run(self, run_id: str, *, dry_run: bool = False) -> dict | None:
        """Move a run, with its telemetry, to the server's TRASH. Frees its
        natural key.

        Events, metrics, artifacts and lineage go with it. Probe support can
        restore it for 21 days (the returned receipt says until when); after
        that it is deleted for good. A server without the `trash` feature
        deletes PERMANENTLY and returns None. 404 if the run does not exist.
        ``dry_run=True`` changes nothing and answers what would go."""
        if not dry_run:
            return self.transport.delete(RUN.format(run_ref=run_id))
        self._require_dry_run_delete()
        resp = self.transport.request(
            "DELETE", RUN.format(run_ref=run_id), params={"dry_run": "true"}, idempotent=True
        )
        return resp.json() if resp.content else None
def make_script_name_patch(name: str, expected_name: str | None, authored_by: str | None) -> dict:
    """The body that names a joined run after its script's ``probe.init(name=...)``: a compare-and-set on
    ``expected_name``, and undeclared and kept like a create-time name. `composed`: a placeholder lands only on a
    placeholder; a name an agent or person chose is kept (409). ``expected_name`` None: no name to compare with
    (a deferred run's server-minted name, queued right behind its create)."""
    body: dict = {"name": name}
    if expected_name is not None:
        body["expected_name"] = expected_name
    if authored_by is None and isinstance(name, agent_session.ComposedName):
        authored_by = agent_session.AUTHORSHIP_COMPOSED
    _put_authorship(body, authored_by, is_new_run_name=True)
    return body


from probe.sdk.client.authorship import _put_authorship  # noqa: E402 -- pieces need each other; the front door loads this one first
