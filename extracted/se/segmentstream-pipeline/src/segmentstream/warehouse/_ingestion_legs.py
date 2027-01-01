"""A row ingestion written over several calls and legs, into one staging table per attempt.

An ingestion whose extract outlasts one function invocation returns one page per call and asks
for another (see ``docs/pipeline-engine-continuation-spec.md``). Its caller (the SegmentStream
engine) runs the calls in legs, one function invocation each, and drives one
:class:`IngestionLeg` per leg:

- :meth:`IngestionLeg.stage` for each call's rows: they are spooled to gzip-compressed local
  files of at most the configured size and a quarter of the disk free when each opens (see
  :class:`~segmentstream._ingestion._spool.Spool`), and a file is loaded into the attempt's
  staging table as soon as it is full and then deleted, so a leg holds one file on disk however
  large the extract;
- :meth:`IngestionLeg.end_leg` when the leg ends with calls still to come: the open file is
  loaded, the staging table's row count is compared with the running total, its expiry is
  pushed to a day from now, and the state the next leg starts from is returned as a plain JSON
  value;
- :meth:`IngestionLeg.finish` after the last call: the open file is loaded, the counts are
  compared, today's validations run over the whole staging table, the rows publish inside the
  caller's publication fence as one call's would, and the staging table is dropped.

The staging table and the load jobs are named from the caller's key, which it derives from run,
step and attempt, so a later leg finds what earlier ones wrote, a load whose answer was lost is
waited on by its id and never loaded twice, and no other attempt ever finds them. The carried
state holds the running totals, the union of the calls' replacement scopes, a snapshot's
capture time and the declaration every call must keep; a call that declares another schema is
refused. A failure drops the staging table; :class:`~segmentstream.warehouse._leg.LegEnded`
and a leg's end never do.
"""

from __future__ import annotations

import hashlib
import logging
import shutil
import tempfile
from collections.abc import Callable, Mapping, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass, replace
from datetime import date, datetime
from pathlib import Path
from types import MappingProxyType, TracebackType
from typing import Any

import ibis

from segmentstream._ingestion import IngestionResource, SchemaEvolution
from segmentstream._ingestion._snapshot import SnapshotObservation, observe, snapshot_id
from segmentstream._ingestion._spool import (
    DEFAULT_FILE_MAX_BYTES,
    Spool,
    SpoolFile,
    schema_fingerprint,
)
from segmentstream.warehouse._errors import WarehouseMaterializationError
from segmentstream.warehouse._ingestion import (
    IngestionResult,
    IngestionStagingAdapter,
    StagedRows,
    ingestion_failures,
    json_size,
    storage_partitions,
    validate_partition_arguments,
)
from segmentstream.warehouse._leg import LegEnded
from segmentstream.warehouse._publication import PublicationJobs
from segmentstream.warehouse._relations import RelationAddress

#: The carried state's format; a state of another one is refused.
STATE_VERSION = 1

type Scope = Mapping[str, str | int]


@dataclass(frozen=True)
class IngestionState:
    """What one leg of an attempt's ingestion hands the next: small, and plain JSON carried."""

    #: Which attempt the state belongs to: a digest of the caller's key.
    attempt: str
    name: str
    #: The staged columns and their types (a snapshot's own columns included), in order.
    schema: tuple[tuple[str, str], ...]
    primary_key: tuple[str, ...]
    schema_evolution: SchemaEvolution
    fingerprint: str
    #: The union of the calls' replacement scopes; ``None`` for an ingestion without scopes.
    scopes: tuple[Scope, ...] | None
    #: A snapshot's capture time, taken at the attempt's first call; ``None`` for no snapshot.
    snapshot_at: datetime | None
    rows: int
    bytes: int
    #: The number of files each ended leg loaded, leg 1 first.
    leg_files: tuple[int, ...]
    calls: int

    @property
    def files(self) -> int:
        return sum(self.leg_files)

    def to_json(self) -> dict[str, Any]:
        return {
            "version": STATE_VERSION,
            "attempt": self.attempt,
            "resource": {
                "name": self.name,
                "schema": [[column, data_type] for column, data_type in self.schema],
                "primary_key": list(self.primary_key),
                "schema_evolution": self.schema_evolution.value,
                "fingerprint": self.fingerprint,
            },
            "scopes": None if self.scopes is None else [dict(scope) for scope in self.scopes],
            "snapshot_at": None if self.snapshot_at is None else self.snapshot_at.isoformat(),
            "rows": self.rows,
            "bytes": self.bytes,
            "leg_files": list(self.leg_files),
            "calls": self.calls,
        }

    @classmethod
    def from_json(cls, value: object) -> IngestionState:
        """The state a leg returned; one this SDK did not write is refused, never retried."""
        try:
            return _decode_state(value)
        except (KeyError, TypeError, ValueError) as error:
            raise WarehouseMaterializationError(
                f"The carried ingestion state is not one this SDK wrote: {error}"
            ) from error

    def ibis_schema(self) -> ibis.Schema:
        return ibis.schema(dict(self.schema))


class IngestionLeg:
    """One leg of a row ingestion that stages its calls' rows into one table per attempt.

    Use it as a context manager around the leg: leaving it by an error drops the staging table,
    as a failed ingestion's always is, except by :class:`LegEnded`, which keeps it for the next
    leg; leaving it without :meth:`end_leg` or :meth:`finish` is a mistake, which drops it too.
    """

    def __init__(
        self,
        adapter: IngestionStagingAdapter,
        *,
        address: RelationAddress,
        key: str,
        leg: int,
        carried: object,
        run_id: str,
        asset_key: str,
        partition_column: str | None = None,
        partition_dates: Sequence[date] | None = None,
        file_max_bytes: int = DEFAULT_FILE_MAX_BYTES,
    ) -> None:
        if leg < 1:
            raise ValueError("Legs are numbered from 1.")
        if (carried is None) != (leg == 1):
            raise ValueError(
                "The first leg starts with no carried state, and every later leg with the state "
                "the leg before it returned."
            )
        self._adapter = adapter
        self._address = address
        self._key = key
        self._leg = leg
        self._run_id = run_id
        self._asset_key = asset_key
        self._partition_column = partition_column
        self._partition_dates = partition_dates
        self._file_max_bytes = file_max_bytes
        self._attempt = hashlib.sha256(key.encode()).hexdigest()[:16]
        self._staging = adapter.staging_table(address, key)
        self._carried: IngestionState | None = None
        if carried is not None:
            self._carried = IngestionState.from_json(carried)
            self._check_carried(self._carried)
        self._state = self._carried
        self._schema = None if self._state is None else self._state.ibis_schema()
        self._scopes: dict[tuple[tuple[str, str | int], ...], Scope] = {}
        if self._state is not None and self._state.scopes is not None:
            self._scopes = {_scope_key(scope): scope for scope in self._state.scopes}
        self._found = False
        self._directory: Path | None = None
        self._spool: Spool | None = None
        self._load_job_ids: list[str] = []
        self._closed = False

    def __enter__(self) -> IngestionLeg:
        return self

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if self._closed:
            return
        if error is None:
            self.discard()
            raise RuntimeError("An ingestion leg must end with end_leg() or finish().")
        self._abort(error)

    @property
    def staging(self) -> RelationAddress:
        """The attempt's staging table."""
        return self._staging

    @property
    def row_count(self) -> int:
        """The rows the attempt has staged so far, over every leg."""
        return (0 if self._carried is None else self._carried.rows) + self._spooled("row_count")

    @property
    def state(self) -> dict[str, Any] | None:
        """The state as it stands, as a plain JSON value; ``None`` before the first call.

        It counts this leg's files as loaded: read it after :meth:`end_leg`, or after a
        :class:`LegEnded` from :meth:`finish`, whose files were all loaded first.
        """
        state = self._current()
        return None if state is None else state.to_json()

    @property
    def encoded_size(self) -> int:
        """The size of :attr:`state` encoded as compact JSON, in bytes."""
        return json_size(self.state)

    def stage(self, resource: IngestionResource) -> None:
        """Stages one call's rows, read lazily from ``resource``, which is closed once read.

        ``resource`` is the call's rows as the function returned them: a snapshot is observed
        here, with the capture time of the attempt's first call. Its replacement scopes, frozen
        before its rows are read, join the union. A call whose schema, key or scoping differs
        from the attempt's first call is refused, and is never retried.
        """
        self._require_open()
        try:
            observed = self._observe(resource)
            self._admit(observed)
            self._open_spool().write(observed)
            assert self._state is not None
            self._state = replace(self._state, calls=self._state.calls + 1)
        except BaseException as error:
            resource.close()
            self._abort(error)
            raise

    def end_leg(self) -> dict[str, Any]:
        """Ends the leg with calls still to come and returns the state the next leg starts from.

        The open file is loaded, the staging table's row count is compared with the running
        total (a mismatch fails, retryably, with both numbers), and the table's expiry is
        pushed to a day from now, best effort, as after a leg its budget ended: within the time
        the leg's end allows (see :meth:`IngestionStagingAdapter.extend_staging`), else the
        table keeps the expiry its last push gave, and a later leg that misses it fails
        retryably. The staging table stays for the next leg.
        """
        self._require_open()
        try:
            state = self._require_state()
            self._flush()
            with ingestion_failures(state.name, self._address):
                self._find()
                self._adapter.check_staged_count(self._staging, self.row_count, name=state.name)
            carried = self.state
        except BaseException as error:
            self._abort(error)
            raise
        self._extend()
        self._close()
        assert carried is not None
        return carried

    def finish(
        self,
        *,
        publishing: Callable[[], AbstractContextManager[PublicationJobs | None]] | None = None,
        failing: Callable[[BaseException], None] | None = None,
    ) -> IngestionResult:
        """After the attempt's last call: validates every staged row, publishes, drops staging.

        The open file is loaded and the counts compared as at a leg's end; then today's
        validations run over the whole staging table (primary-key nulls and duplicates,
        partition dates, scope membership against the union), and the rows publish inside
        ``publishing`` exactly as one call's would: the union of scopes is replaced, a scope
        declared with no rows by nothing. The result, and a snapshot's ledger record, carry
        the running totals. Each of these is a step of the adapter a caller can wrap.

        ``failing``, when given, is called with the error when this fails, before the staging
        table is dropped: a caller stops there what the failure left running against it. It must
        not raise.
        """
        self._require_open()
        try:
            self._require_state()
            self._flush()
            staged = self.staged_rows()
            column, dates = storage_partitions(
                staged.snapshot, self._partition_column, self._partition_dates
            )
            with ingestion_failures(staged.name, self._address):
                self._find()
                self._adapter.check_staged_count(self._staging, staged.row_count, name=staged.name)
                self._adapter.validate_staging(self._staging, staged, column, dates)
                result = self._adapter.publish_staging(
                    self._staging,
                    self._address,
                    staged,
                    column,
                    dates,
                    publishing,
                    self.load_job_ids(),
                )
        except BaseException as error:
            if failing is not None and not isinstance(error, LegEnded):
                failing(error)
            self._abort(error)
            raise
        self._adapter.drop_staging(self._staging)
        self._close()
        return result

    def discard(self) -> None:
        """Ends the attempt's ingestion without publishing: drops staging and the local files.

        For a failure outside the leg's own work (the function raised before returning rows, a
        refused continuation). It never raises.
        """
        if not self._closed:
            self._abort(None)

    def staged_rows(self) -> StagedRows:
        """What the staging table holds once this leg's files are loaded, and how it publishes."""
        state = self._current()
        if state is None or self._schema is None:
            raise RuntimeError("Nothing is staged before the attempt's first call.")
        snapshot = None
        if state.snapshot_at is not None:
            snapshot = SnapshotObservation(
                snapshot_id(run_id=self._run_id, asset_key=self._asset_key), state.snapshot_at
            )
        return StagedRows(
            name=state.name,
            schema=self._schema,
            primary_key=state.primary_key,
            schema_evolution=state.schema_evolution,
            scopes=() if state.scopes is None else state.scopes,
            snapshot=snapshot,
            row_count=state.rows,
            byte_count=state.bytes,
            file_count=state.files,
            schema_fingerprint=state.fingerprint,
        )

    def load_job_ids(self) -> tuple[str, ...]:
        """Every load job of the attempt so far, in order."""
        earlier = () if self._carried is None else self._carried.leg_files
        derived = [
            self._adapter.load_job_id(self._address, self._key, leg, number)
            for leg, count in enumerate(earlier, start=1)
            for number in range(count)
        ]
        return (*derived, *self._load_job_ids)

    # ---- the leg's own work -------------------------------------------------------------

    def _check_carried(self, carried: IngestionState) -> None:
        if carried.attempt != self._attempt:
            raise WarehouseMaterializationError(
                "The carried ingestion state belongs to another attempt; a continuation is "
                "never handed from one attempt to another."
            )
        if len(carried.leg_files) != self._leg - 1:
            raise WarehouseMaterializationError(
                f"The carried ingestion state follows {len(carried.leg_files)} legs, but this "
                f"is leg {self._leg}."
            )

    def _observe(self, resource: IngestionResource) -> IngestionResource:
        if resource.snapshot is not None:
            raise ValueError(
                "An ingestion leg takes a call's rows as its function returned them; it observes "
                "the snapshot itself."
            )
        if not resource.retain_history:
            return resource
        # The first call's capture time (its start), carried to every later call of the attempt.
        return observe(
            resource,
            run_id=self._run_id,
            asset_key=self._asset_key,
            started_at=None if self._state is None else self._state.snapshot_at,
        )

    def _admit(self, resource: IngestionResource) -> None:
        """Takes the call's declaration and scopes, before any of its rows is read."""
        scoped = bool(resource.replacement_scopes)
        if self._state is None:
            self._first_call(resource)
        else:
            self._same_declaration(resource, scoped)
            with ingestion_failures(self._state.name, self._address):
                self._find()
        if scoped:
            for scope in resource.replacement_scopes:
                self._scopes.setdefault(_scope_key(scope), MappingProxyType(dict(scope)))
            assert self._state is not None
            self._state = replace(self._state, scopes=tuple(self._scopes.values()))

    def _first_call(self, resource: IngestionResource) -> None:
        validate_partition_arguments(
            resource.schema,
            partition_column=self._partition_column,
            partition_dates=self._partition_dates,
        )
        storage_partitions(resource.snapshot, self._partition_column, self._partition_dates)
        self._schema = resource.schema
        self._state = IngestionState(
            attempt=self._attempt,
            name=resource.name,
            schema=tuple((column, str(data_type)) for column, data_type in resource.schema.items()),
            primary_key=resource.primary_key,
            schema_evolution=resource.schema_evolution,
            fingerprint=schema_fingerprint(resource.schema),
            scopes=() if resource.replacement_scopes else None,
            snapshot_at=None if resource.snapshot is None else resource.snapshot.started_at,
            rows=0,
            bytes=0,
            leg_files=(),
            calls=0,
        )
        with ingestion_failures(resource.name, self._address):
            self._adapter.create_staging(self._staging, resource.schema)
        self._found = True

    def _same_declaration(self, resource: IngestionResource, scoped: bool) -> None:
        state = self._state
        assert state is not None
        fingerprint = schema_fingerprint(resource.schema)
        if fingerprint != state.fingerprint:
            raise WarehouseMaterializationError(
                f"Call {state.calls + 1} of ingestion {state.name!r} declares schema "
                f"{fingerprint[:12]}, but the attempt's first call declared "
                f"{state.fingerprint[:12]}; a schema cannot change within an attempt."
            )
        if (
            resource.name != state.name
            or resource.primary_key != state.primary_key
            or resource.schema_evolution is not state.schema_evolution
            or scoped != (state.scopes is not None)
        ):
            raise WarehouseMaterializationError(
                f"Call {state.calls + 1} of ingestion {state.name!r} declares another resource, "
                "key, schema evolution or scoping than the attempt's first call."
            )

    def _find(self) -> None:
        if not self._found:
            self._adapter.find_staging(self._staging)
            self._found = True

    def _open_spool(self) -> Spool:
        if self._spool is None:
            self._directory = Path(tempfile.mkdtemp(prefix="segmentstream-ingestion-"))
            # Compressed and bounded by the free disk: the function's local disk is small and
            # shared by the invocations on one instance.
            self._spool = Spool(
                self._directory / "spool",
                file_max_bytes=self._file_max_bytes,
                full=self._load,
                compressed=True,
            )
        return self._spool

    def _load(self, spooled: SpoolFile) -> None:
        """Loads a full (or the leg's last) file into staging, then deletes it."""
        state = self._state
        assert state is not None and self._schema is not None
        job_id = self._adapter.load_job_id(
            self._address, self._key, self._leg, len(self._load_job_ids)
        )
        with ingestion_failures(state.name, self._address):
            self._load_job_ids.append(
                self._adapter.load_staging(self._staging, self._schema, spooled, job_id)
            )
        spooled.path.unlink(missing_ok=True)

    def _flush(self) -> None:
        if self._spool is not None:
            self._spool.flush()

    def _current(self) -> IngestionState | None:
        if self._state is None:
            return None
        base = self._carried
        return replace(
            self._state,
            rows=(0 if base is None else base.rows) + self._spooled("row_count"),
            bytes=(0 if base is None else base.bytes) + self._spooled("byte_count"),
            leg_files=(*(() if base is None else base.leg_files), len(self._load_job_ids)),
        )

    def _spooled(self, total: str) -> int:
        return 0 if self._spool is None else int(getattr(self._spool, total))

    def _require_state(self) -> IngestionState:
        if self._state is None:
            raise RuntimeError("An ingestion leg ends after at least one call has staged rows.")
        return self._state

    def _require_open(self) -> None:
        if self._closed:
            raise RuntimeError("This ingestion leg has ended.")

    def _abort(self, error: BaseException | None) -> None:
        """Ends the leg after ``error``: the staging table is kept for the next leg only when
        the leg ended by its budget, its expiry pushed a day on as at every leg's end, and
        dropped for any failure."""
        if self._spool is not None:
            self._spool.discard()
        if isinstance(error, LegEnded):
            self._extend()
        else:
            self._adapter.drop_staging(self._staging)
        self._close()

    def _extend(self) -> None:
        """Pushes the staging table's expiry at a leg's end; best effort, since the leg ends
        anyway and the next one fails retryably if the table is gone."""
        if self._state is None:
            return
        try:
            with ingestion_failures(self._state.name, self._address):
                self._adapter.extend_staging(self._staging)
        except Exception:  # noqa: BLE001 - logged; the leg's end is not a failure
            logging.getLogger(__name__).exception(
                "Could not extend ingestion staging table %s", self._staging.qualified_name
            )

    def _close(self) -> None:
        self._closed = True
        if self._directory is not None:
            shutil.rmtree(self._directory, ignore_errors=True)
            self._directory = None


def _scope_key(scope: Scope) -> tuple[tuple[str, str | int], ...]:
    return tuple(sorted(scope.items()))


def _decode_state(value: object) -> IngestionState:
    if not isinstance(value, dict):
        raise TypeError("the state is not a JSON object")
    if value.get("version") != STATE_VERSION:
        raise ValueError(f"version {value.get('version')!r} is not {STATE_VERSION}")
    resource = _object(value["resource"])
    schema = tuple(
        (_str(column), _str(data_type))
        for column, data_type in (_pair(item) for item in _list(resource["schema"]))
    )
    fingerprint = _str(resource["fingerprint"])
    if schema_fingerprint(ibis.schema(dict(schema))) != fingerprint:
        raise ValueError("its schema does not match its fingerprint")
    scopes = value["scopes"]
    snapshot_at = value["snapshot_at"]
    return IngestionState(
        attempt=_str(value["attempt"]),
        name=_str(resource["name"]),
        schema=schema,
        primary_key=tuple(_str(column) for column in _list(resource["primary_key"])),
        schema_evolution=SchemaEvolution(_str(resource["schema_evolution"])),
        fingerprint=fingerprint,
        scopes=None
        if scopes is None
        else tuple(MappingProxyType(_scope(scope)) for scope in _list(scopes)),
        snapshot_at=None if snapshot_at is None else _utc(_str(snapshot_at)),
        rows=_count(value["rows"]),
        bytes=_count(value["bytes"]),
        leg_files=tuple(_count(files) for files in _list(value["leg_files"])),
        calls=_count(value["calls"]),
    )


def _object(value: object) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise TypeError("expected a JSON object")
    return value


def _list(value: object) -> list[Any]:
    if not isinstance(value, list):
        raise TypeError("expected a JSON array")
    return value


def _pair(value: object) -> tuple[object, object]:
    items = _list(value)
    if len(items) != 2:
        raise ValueError("expected a column and its type")
    return items[0], items[1]


def _str(value: object) -> str:
    if not isinstance(value, str):
        raise TypeError("expected a string")
    return value


def _count(value: object) -> int:
    if type(value) is not int or value < 0:
        raise ValueError("expected a count")
    return value


def _scope(value: object) -> dict[str, str | int]:
    scope = _object(value)
    for column, item in scope.items():
        if not isinstance(column, str) or type(item) not in (str, int):
            raise TypeError("expected a scope of strings and integers")
    return scope


def _utc(value: str) -> datetime:
    moment = datetime.fromisoformat(value)
    if moment.utcoffset() is None:
        raise ValueError("expected a time with its offset")
    return moment


__all__ = ["STATE_VERSION", "IngestionLeg", "IngestionState"]
