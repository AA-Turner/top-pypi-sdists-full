"""Dataset operations for the authenticated organization, reached as
``client.datasets``. A dataset is a named bucket of traces scoped to one trace
function. Experiments run against it."""

from __future__ import annotations

from typing import Any, TypedDict
from urllib.parse import quote, urlencode

from bitfab.http import HttpClient
from bitfab.traces import TraceAssertionsResult, _from_wire_assertions_read


class Dataset(TypedDict):
    """A dataset summary. ``golden`` is True when the dataset is marked golden
    for the whole organization as a trusted reference set, and reads False
    from a server that predates golden datasets. ``archived`` is True when the
    dataset is archived, which hides it from the default dataset list, and
    reads False from a server that predates archiving."""

    id: str
    traceFunctionKey: str
    name: str
    description: str | None
    traceCount: int
    golden: bool
    archived: bool
    createdAt: str
    updatedAt: str


class SaveDatasetResult(TypedDict):
    dataset: Dataset
    created: bool


class DatasetTraceIds(TypedDict):
    datasetId: str
    traceIds: list[str]


class DatasetTraceAssertions(TraceAssertionsResult):
    """One dataset trace's assertions, shaped like ``traces.get_assertions`` plus the ``traceId`` they belong to."""

    traceId: str


class AddDatasetTracesResult(TypedDict):
    dataset: Dataset
    addedTraceIds: list[str]
    alreadyPresentTraceIds: list[str]
    skippedTraceIds: list[str]


class RemoveDatasetTracesResult(TypedDict):
    dataset: Dataset
    removedTraceIds: list[str]
    notPresentTraceIds: list[str]


def _with_defaults(dataset: Dataset) -> Dataset:
    return {
        **dataset,
        "golden": dataset.get("golden", False),
        "archived": dataset.get("archived", False),
    }


def _with_dataset_defaults(result: Any) -> Any:
    return {**result, "dataset": _with_defaults(result["dataset"])}


def _dataset_path(dataset_id: str, suffix: str = "") -> str:
    return f"/api/sdk/datasets/{quote(dataset_id, safe='')}{suffix}"


class DatasetsClient:
    """Create, read, and modify datasets, the same operations the Bitfab MCP
    dataset tools expose to a coding agent."""

    def __init__(self, http_client: HttpClient) -> None:
        self._http_client = http_client

    def save(
        self,
        trace_function_key: str,
        name: str,
        description: str | None = None,
        *,
        golden: bool | None = None,
        archived: bool | None = None,
    ) -> SaveDatasetResult:
        """Create a dataset, or update the one already named this way under the
        same trace function. ``created`` reports which happened. ``None`` for
        ``description`` leaves an existing description untouched.

        ``golden=True`` marks the dataset as golden for the whole organization,
        which lists it first in the Bitfab app. ``golden=False`` unmarks it.
        ``None`` leaves it as it is, and a new dataset starts not golden.

        ``archived=True`` archives the dataset, which leaves it out of ``list``
        unless ``include_archived=True``. ``archived=False`` unarchives it.
        ``None`` leaves it as it is, and a new dataset starts not archived."""
        payload: dict[str, Any] = {
            "traceFunctionKey": trace_function_key,
            "name": name,
        }
        if description is not None:
            payload["description"] = description
        if golden is not None:
            payload["golden"] = golden
        if archived is not None:
            payload["archived"] = archived
        result = self._http_client.request("/api/sdk/datasets", payload)
        return _with_dataset_defaults(result)

    def list(
        self,
        trace_function_key: str | None = None,
        *,
        include_archived: bool = False,
    ) -> list[Dataset]:
        """List datasets, scoped to one trace function when given and
        organization-wide otherwise. Archived datasets are left out unless
        ``include_archived=True``. Fetches all pages automatically."""
        datasets: list[Dataset] = []
        query = {"limit": "100"}
        if trace_function_key is not None:
            query["traceFunctionKey"] = trace_function_key
        if include_archived:
            query["includeArchived"] = "true"
        while True:
            result = self._http_client.get(f"/api/sdk/datasets?{urlencode(query)}")
            datasets.extend(_with_defaults(dataset) for dataset in result["datasets"])
            cursor = result.get("nextCursor")
            if cursor is None:
                return datasets
            query["cursor"] = cursor

    def get(self, dataset_id: str) -> Dataset:
        """Fetch one dataset by id. A dataset outside this organization raises
        ``requests.HTTPError`` with a 404."""
        result = self._http_client.get(_dataset_path(dataset_id))
        return _with_defaults(result["dataset"])

    def update(
        self,
        dataset_id: str,
        *,
        name: str | None = None,
        description: str | None = None,
        golden: bool | None = None,
        archived: bool | None = None,
    ) -> Dataset:
        """Rename a dataset or change its description, by id. ``None`` leaves a
        field untouched, and an empty ``description`` clears it. The dataset
        keeps its id and traces. A blank name, or a name another
        dataset under the same trace function already uses, raises
        ``requests.HTTPError`` with a 400. A dataset outside this organization
        raises one with a 404. ``golden=True`` marks the dataset as golden for
        the whole organization and ``golden=False`` unmarks it.
        ``archived=True`` archives the dataset and ``archived=False``
        unarchives it. Passing no field at all raises ``ValueError`` without
        sending a request."""
        payload: dict[str, Any] = {}
        if name is not None:
            payload["name"] = name
        if description is not None:
            payload["description"] = description
        if golden is not None:
            payload["golden"] = golden
        if archived is not None:
            payload["archived"] = archived
        if not payload:
            raise ValueError(
                "Provide name, description, golden, and/or archived to update."
            )
        result = self._http_client.request(
            _dataset_path(dataset_id), payload, method="PATCH"
        )
        return _with_defaults(result["dataset"])

    def list_traces(self, dataset_id: str) -> DatasetTraceIds:
        """The ids of every trace in the dataset, the same membership a scenario run
        with ``dataset_id`` selects. Fetches all pages automatically."""
        trace_ids: list[str] = []
        query = {"limit": "100"}
        while True:
            page = self._http_client.get(
                f"{_dataset_path(dataset_id, '/traces')}?{urlencode(query)}"
            )
            trace_ids.extend(page["traceIds"])
            cursor = page.get("nextCursor")
            if cursor is None:
                return {"datasetId": page["datasetId"], "traceIds": trace_ids}
            query["cursor"] = cursor

    def get_assertions(self, dataset_id: str) -> list[DatasetTraceAssertions]:
        """Every assertion on the dataset's traces, one entry per trace in the
        order ``list_traces`` returns them, including traces with none.

        Each entry is what ``traces.get_assertions`` returns for that trace,
        plus its ``traceId``: draft, confirmed, and rejected assertions alike,
        with or without a category. Reads 100 traces per request and fetches
        every page automatically."""
        traces: list[DatasetTraceAssertions] = []
        query = {"limit": "100"}
        while True:
            page = self._http_client.get(
                f"{_dataset_path(dataset_id, '/assertions')}?{urlencode(query)}"
            )
            traces.extend(_from_wire_assertions_read(entry) for entry in page["traces"])
            cursor = page.get("nextCursor")
            if cursor is None:
                return traces
            query["cursor"] = cursor

    def add_traces(
        self, dataset_id: str, trace_ids: list[str]
    ) -> AddDatasetTracesResult:
        """Add traces to the dataset (1 to 100 ids per call). Traces outside the
        organization or under another trace function are reported in
        ``skippedTraceIds`` rather than failing the call."""
        result = self._http_client.request(
            _dataset_path(dataset_id, "/traces"), {"traceIds": trace_ids}
        )
        return _with_dataset_defaults(result)

    def remove_traces(
        self, dataset_id: str, trace_ids: list[str]
    ) -> RemoveDatasetTracesResult:
        """Remove traces from the dataset. The traces themselves are never
        deleted."""
        result = self._http_client.request(
            _dataset_path(dataset_id, "/removeTraces"), {"traceIds": trace_ids}
        )
        return _with_dataset_defaults(result)
