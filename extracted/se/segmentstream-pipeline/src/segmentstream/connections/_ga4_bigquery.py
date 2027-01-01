"""Limited GA4 BigQuery client; credentials and result rows stay in BigQuery."""

from __future__ import annotations

import json
import re
import time
from collections.abc import Callable, Mapping, Sequence
from contextlib import AbstractContextManager, nullcontext
from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING, Any

import ibis
import ibis.expr.datatypes as dt
import ibis.expr.types as ir

from segmentstream._managed_credentials import ManagedExecutionCredentialsProvider
from segmentstream._runtime_context import RuntimeContextError

if TYPE_CHECKING:
    from segmentstream._deployment_credentials import DeploymentCredentialsProvider
    from segmentstream.engine.runner import StepRequest


def _scope(step: StepRequest) -> dict[str, Any]:
    return {
        "runId": step.run_id,
        "stepId": step.step.id,
        "attempt": step.attempt,
        "startDate": step.step.keys[0],
        "endDate": step.step.keys[-1],
    }


def cancel_ga4_job(step: StepRequest, key: str, job_id: str) -> bool:
    """Settle through the connection's identity. The warehouse principal does not own this job."""
    from segmentstream._deployment_credentials import DeploymentCredentialsProvider
    from segmentstream._runtime_context import _execution_credentials_provider

    provider = _execution_credentials_provider()
    match = re.fullmatch(r"segmentstream_publish_[a-f0-9]{32}_a([0-9]+)_m0", job_id)
    if not isinstance(provider, DeploymentCredentialsProvider) or not match:
        return False
    answer = provider.ga4_request(
        key,
        "query/cancel",
        {**_scope(step), "assetKey": step.step.asset, "jobId": job_id, "attempt": int(match[1])},
    )
    return answer.get("jobId") == job_id and answer.get("stopped") is True


@dataclass(frozen=True, slots=True)
class Ga4QueryResult:
    asset_key: str
    partition_dates: tuple[str, ...]
    jobs: tuple[Mapping[str, Any], ...]


def _dtype(field: Mapping[str, Any]) -> dt.DataType:
    kind = str(field.get("type", "")).upper()
    mode = str(field.get("mode", "NULLABLE")).upper()
    names = {
        "STRING": "string",
        "BYTES": "binary",
        "INTEGER": "int64",
        "INT64": "int64",
        "FLOAT": "float64",
        "FLOAT64": "float64",
        "BOOLEAN": "boolean",
        "BOOL": "boolean",
        "DATE": "date",
        "DATETIME": "timestamp",
        "TIMESTAMP": "timestamp('UTC')",
        "TIME": "time",
        "JSON": "json",
        "NUMERIC": "decimal(38,9)",
        "BIGNUMERIC": "decimal(76,38)",
        "GEOGRAPHY": "geospatial:geometry",
    }
    if kind in {"RECORD", "STRUCT"}:
        children = field.get("fields")
        if not isinstance(children, list):
            raise RuntimeContextError("GA4 source schema is invalid.")
        value = dt.Struct({str(child["name"]): _dtype(child) for child in children})
    elif kind in names:
        value = ibis.dtype(names[kind])
    else:
        raise RuntimeContextError(f"Unsupported GA4 source field type: {kind}.")
    if mode == "REPEATED":
        return dt.Array(value)
    if mode not in {"REQUIRED", "NULLABLE"}:
        raise RuntimeContextError("GA4 source schema is invalid.")
    return value.copy(nullable=mode != "REQUIRED")


class Ga4BigQueryClient:
    def __init__(
        self,
        key: str,
        context: Any,
        provider: ManagedExecutionCredentialsProvider | DeploymentCredentialsProvider,
    ) -> None:
        from segmentstream._deployment_credentials import DeploymentCredentialsProvider

        self.key = key
        self._dates = tuple(context.partition_keys)
        self._publish: Callable[[], AbstractContextManager[Any]] = nullcontext
        self._scope: dict[str, Any] = {}
        self._step: StepRequest | None = None
        if isinstance(provider, DeploymentCredentialsProvider):
            from segmentstream.engine.execution import EngineContext

            if (
                not isinstance(context, EngineContext)
                or context._model_step is None
                or context._publish_model is None
            ):
                raise RuntimeContextError("GA4 queries require an active model step.")
            step = context._model_step
            if (
                not self._dates
                or self._dates != tuple(step.step.keys)
                or step.step.asset != context.asset_key
            ):
                raise RuntimeContextError("GA4 queries require the model's selected dates.")
            self._asset_key = context.asset_key
            self._publish = context._publish_model
            self._scope = _scope(step)
            self._step = step
        else:
            self._asset_key = context.asset_key.to_user_string()
        self._provider = provider
        self._job: Mapping[str, Any] | None = None

    def _date(self, partition_date: str) -> None:
        try:
            parsed = date.fromisoformat(partition_date)
        except (ValueError, TypeError) as error:
            raise ValueError("GA4 partition date must use YYYY-MM-DD.") from error
        if parsed.isoformat() != partition_date or partition_date not in self._dates:
            raise ValueError("GA4 partition date is outside this model run.")

    def table_for_date(self, partition_date: str) -> ir.Table:
        """Return a schema-only Ibis table for the final or intraday GA4 export."""
        self._date(partition_date)
        result = self._provider.ga4_request(
            self.key,
            "describe",
            {
                "assetKey": self._asset_key,
                "partitionDate": partition_date,
                **self._scope,
            },
        )
        table_id = result.get("tableId")
        fields = result.get("schema")
        if not isinstance(table_id, str) or not isinstance(fields, list) or not fields:
            raise RuntimeContextError("GA4 source discovery returned an invalid table.")
        schema = {str(field["name"]): _dtype(field) for field in fields}
        return ibis.table(schema, name=table_id)

    def query(
        self,
        sql: str,
        *,
        parameters: Sequence[Mapping[str, str]] = (),
        wildcard_sql: str | None = None,
    ) -> Mapping[str, Any]:
        """Atomically replace the selected date range with one BigQuery job."""
        if self._job is not None:
            raise ValueError("Submit only one GA4 query per model run.")
        if not self._dates:
            raise RuntimeContextError("GA4 query requires selected model dates.")
        if not isinstance(sql, str) or not sql.strip():
            raise ValueError("GA4 query SQL must be nonempty.")
        if wildcard_sql is not None and (
            not isinstance(wildcard_sql, str) or not wildcard_sql.strip()
        ):
            raise ValueError("GA4 wildcard SQL must be nonempty.")
        request = {
            "assetKey": self._asset_key,
            "sql": sql,
            "parameters": list(parameters),
            **({"wildcardSql": wildcard_sql} if wildcard_sql is not None else {}),
        }
        if self._step is None:
            self._job = self._submit(request)
            return self._job
        from segmentstream.warehouse._errors import TransientWarehouseError
        from segmentstream.warehouse._journal import current

        journal = current()
        if journal is None:
            raise RuntimeContextError("GA4 queries require the model journal.")
        with self._publish() as jobs:
            for old_id, _ in jobs.jobs.prior():
                if not cancel_ga4_job(self._step, self.key, old_id):
                    if journal.budget is not None:
                        journal.pause_for_broker()
                    raise TransientWarehouseError("A previous GA4 write may still be running.")
            self._job = journal.broker_commit(
                self.key,
                json.dumps([self.key, request], sort_keys=True),
                jobs,
                lambda expected: self._submit({**request, **self._scope}, expected),
            )
            return self._job

    def _submit(self, request: Mapping[str, Any], expected: str | None = None) -> dict[str, Any]:
        from segmentstream.warehouse._journal import current

        journal = current() if self._scope else None
        result = self._provider.ga4_request(self.key, "query", request)
        deadline = time.monotonic() + 6 * 3600
        poll_interval = 2
        while True:
            job_id = result.get("jobId")
            if expected is not None and job_id != expected:
                raise RuntimeContextError("The broker returned a different GA4 job.")
            if result.get("complete") is True:
                return dict(result)
            if not isinstance(job_id, str) or time.monotonic() >= deadline:
                raise RuntimeContextError("GA4 query did not complete before its deadline.")
            if journal is not None and journal.budget is not None:
                if journal.budget.remaining() <= poll_interval:
                    journal.pause_for_broker()
                journal.budget.sleep(poll_interval)
            else:
                time.sleep(poll_interval)
            poll_interval = min(30, poll_interval * 2)
            result = self._provider.ga4_request(
                self.key,
                "query/status",
                {
                    "assetKey": self._asset_key,
                    "jobId": job_id,
                    **self._scope,
                },
            )

    def result(self) -> Ga4QueryResult:
        """Return metadata for the already-written output after all dates finish."""
        if not self._dates or self._job is None:
            raise RuntimeContextError("Submit one GA4 query for this model run.")
        return Ga4QueryResult(self._asset_key, self._dates, (self._job,))
