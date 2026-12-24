# File generated from our OpenAPI spec by Spotless. See CONTRIBUTING.md for details.

from __future__ import annotations

from functools import cached_property
from typing import Any, Iterable, Literal

import httpx2

from trajectory._base_client import SyncPage, make_request_options, path_template
from trajectory._resource import APIResource
from trajectory._response import to_raw_response_wrapper
from trajectory._types import Headers, NotGiven, Omit, SequenceNotStr, not_given, omit
from trajectory._utils import maybe_transform
from trajectory.resources.specs.details import Details, DetailsWithRawResponse
from trajectory.resources.specs.diagnostics.diagnostics import (
  Diagnostics,
  DiagnosticsWithRawResponse,
)
from trajectory.resources.specs.images import Images, ImagesWithRawResponse
from trajectory.resources.specs.ingestion import Ingestion, IngestionWithRawResponse
from trajectory.resources.specs.operations import Operations, OperationsWithRawResponse
from trajectory.resources.specs.runtimes import Runtimes, RuntimesWithRawResponse
from trajectory.resources.specs.tasks import Tasks, TasksWithRawResponse
from trajectory.resources.specs.tools import Tools, ToolsWithRawResponse
from trajectory.types.benchmark_runtime import BenchmarkRuntime
from trajectory.types.create_benchmark_upload_response import CreateBenchmarkUploadResponse
from trajectory.types.delete_benchmark_response import DeleteBenchmarkResponse
from trajectory.types.evals.eval_run import EvalRun
from trajectory.types.ingest_benchmark_response import IngestBenchmarkResponse
from trajectory.types.rl.training_run_response import TrainingRunResponse
from trajectory.types.specs.benchmark_list_item import BenchmarkListItem
from trajectory.types.specs.benchmark_readiness import BenchmarkReadiness
from trajectory.types.specs.benchmark_spec import BenchmarkSpec
from trajectory.types.specs.benchmark_spec_params import BenchmarkSpecParams
from trajectory.types.specs.specs_create_upload_params import (
  BenchmarkUploadFileParam,
  SpecsCreateUploadParams,
)
from trajectory.types.specs.specs_update_params import SpecsUpdateParams


class Specs(APIResource):
  @cached_property
  def with_raw_response(self) -> SpecsWithRawResponse:
    return SpecsWithRawResponse(self)

  @cached_property
  def diagnostics(self) -> Diagnostics:
    return Diagnostics(self._client)

  @cached_property
  def ingestion(self) -> Ingestion:
    return Ingestion(self._client)

  @cached_property
  def operations(self) -> Operations:
    return Operations(self._client)

  @cached_property
  def details(self) -> Details:
    return Details(self._client)

  @cached_property
  def tasks(self) -> Tasks:
    return Tasks(self._client)

  @cached_property
  def images(self) -> Images:
    return Images(self._client)

  @cached_property
  def tools(self) -> Tools:
    return Tools(self._client)

  @cached_property
  def runtimes(self) -> Runtimes:
    return Runtimes(self._client)

  def list(
    self,
    *,
    include_holodeck: bool | Omit = omit,
    latest_only: bool | Omit = omit,
    cursor: str | None | Omit = omit,
    limit: int | Omit = omit,
    sort: str | None | Omit = omit,
    order: Literal["asc", "desc"] | Omit = omit,
    search: str | None | Omit = omit,
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> SyncPage[BenchmarkListItem]:
    """List specs newest first; `search` matches the name or spec ID.

    Args:
      include_holodeck: Include Holodeck specs in the library.

      latest_only: Return only the latest version of each project's spec name.

      extra_headers: Send extra headers

      extra_query: Add additional query parameters to the request

      extra_body: Add additional JSON properties to the request

      timeout: Override the client-level default timeout for this request, in seconds
    """
    return self._get(
      "/api/v1/specs",
      cast_to=SyncPage[BenchmarkListItem],
      options=make_request_options(
        params=maybe_transform(
          {
            "include_holodeck": include_holodeck,
            "latest_only": latest_only,
            "cursor": omit if cursor is None else cursor,
            "limit": limit,
            "sort": sort,
            "order": order,
            "search": search,
          }
        ),
        extra_headers=extra_headers,
        extra_query=extra_query,
        extra_body=extra_body,
        timeout=timeout,
      ),
    )

  def retrieve(
    self,
    spec_id: str,
    *,
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> BenchmarkListItem:
    """Get Spec

    Args:
      extra_headers: Send extra headers

      extra_query: Add additional query parameters to the request

      extra_body: Add additional JSON properties to the request

      timeout: Override the client-level default timeout for this request, in seconds
    """
    if isinstance(spec_id, str) and not spec_id:
      raise ValueError(f"Expected a non-empty value for `spec_id` but received {spec_id!r}")
    return self._get(
      path_template(
        "/api/v1/specs/{spec_id}",
        spec_id=spec_id,
      ),
      cast_to=BenchmarkListItem,
      options=make_request_options(
        extra_headers=extra_headers,
        extra_query=extra_query,
        extra_body=extra_body,
        timeout=timeout,
      ),
    )

  def update(
    self,
    spec_id: str,
    *,
    name: str | None | Omit = omit,
    description: str | None | Omit = omit,
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> dict[str, str]:
    """Update Spec

    Args:
      extra_headers: Send extra headers

      extra_query: Add additional query parameters to the request

      extra_body: Add additional JSON properties to the request

      timeout: Override the client-level default timeout for this request, in seconds
    """
    if isinstance(spec_id, str) and not spec_id:
      raise ValueError(f"Expected a non-empty value for `spec_id` but received {spec_id!r}")
    return self._patch(
      path_template(
        "/api/v1/specs/{spec_id}",
        spec_id=spec_id,
      ),
      cast_to=dict[str, str],
      body=maybe_transform(
        {
          "name": name,
          "description": description,
        },
        SpecsUpdateParams,
      ),
      options=make_request_options(
        extra_headers=extra_headers,
        extra_query=extra_query,
        extra_body=extra_body,
        timeout=timeout,
      ),
    )

  def delete(
    self,
    spec_id: str,
    *,
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> DeleteBenchmarkResponse:
    """Delete this spec version. It disappears at once, and its tasks and files are deleted
    permanently 30 days later.

    Args:
      extra_headers: Send extra headers

      extra_query: Add additional query parameters to the request

      extra_body: Add additional JSON properties to the request

      timeout: Override the client-level default timeout for this request, in seconds
    """
    if isinstance(spec_id, str) and not spec_id:
      raise ValueError(f"Expected a non-empty value for `spec_id` but received {spec_id!r}")
    return self._delete(
      path_template(
        "/api/v1/specs/{spec_id}",
        spec_id=spec_id,
      ),
      cast_to=DeleteBenchmarkResponse,
      options=make_request_options(
        extra_headers=extra_headers,
        extra_query=extra_query,
        extra_body=extra_body,
        timeout=timeout,
      ),
    )

  def create_upload(
    self,
    *,
    files: Iterable[BenchmarkUploadFileParam],
    spec_id: str | None | Omit = omit,
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> CreateBenchmarkUploadResponse:
    """Allocate signed GCS PUT URLs for one batch of spec artifacts. Omit spec_id to mint a new
    spec; pass the returned bench_id as spec_id on later calls to add more files to the same
    spec, which is how a file set over the per-request limit is uploaded. No rows are
    written until the ingest call.

    Args:
      files: Files to sign upload URLs for, one URL returned per declared path.

      spec_id: Omit to mint a new spec. Pass a spec_id returned by an earlier batch to add these
        files to that spec's upload prefix, which is how a file set larger than the
        per-request limit is uploaded. An already-ingested spec_id is rejected.

      extra_headers: Send extra headers

      extra_query: Add additional query parameters to the request

      extra_body: Add additional JSON properties to the request

      timeout: Override the client-level default timeout for this request, in seconds
    """
    return self._post(
      "/api/v1/specs/uploads",
      cast_to=CreateBenchmarkUploadResponse,
      body=maybe_transform(
        {
          "files": files,
          "spec_id": spec_id,
        },
        SpecsCreateUploadParams,
      ),
      options=make_request_options(
        extra_headers=extra_headers,
        extra_query=extra_query,
        extra_body=extra_body,
        timeout=timeout,
      ),
    )

  def register(
    self,
    spec_id: str,
    *,
    manifest: BenchmarkSpec,
    project_id: str | None | Omit = omit,
    project_name: str | None | Omit = omit,
    spec_type: Literal["benchmark", "holodeck_benchmark"] | Omit = omit,
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> IngestBenchmarkResponse:
    """Validate a spec manifest for a spec_id allocated by createSpecUpload, persist it
    canonically, and write the spec, task, and runtime rows.

    Args:
      project_id: The spec's project ID. Provide project_id or project_name for both new specs and
        appends.

      project_name: The spec's project name. Provide project_id or project_name for both new specs and
        appends.

      spec_type: The kind of benchmark push: a real benchmark or a holodeck draft.

      extra_headers: Send extra headers

      extra_query: Add additional query parameters to the request

      extra_body: Add additional JSON properties to the request

      timeout: Override the client-level default timeout for this request, in seconds
    """
    if isinstance(spec_id, str) and not spec_id:
      raise ValueError(f"Expected a non-empty value for `spec_id` but received {spec_id!r}")
    return self._post(
      path_template(
        "/api/v1/specs/{spec_id}/ingest",
        spec_id=spec_id,
      ),
      cast_to=IngestBenchmarkResponse,
      body=maybe_transform(manifest, BenchmarkSpecParams),
      options=make_request_options(
        params=maybe_transform(
          {
            "project_id": project_id,
            "project_name": project_name,
            "spec_type": spec_type,
          }
        ),
        extra_headers=extra_headers,
        extra_query=extra_query,
        extra_body=extra_body,
        timeout=timeout,
      ),
    )

  def list_runtimes(
    self,
    *,
    cursor: str | None | Omit = omit,
    limit: int | Omit = omit,
    sort: str | None | Omit = omit,
    order: Literal["asc", "desc"] | Omit = omit,
    search: str | None | Omit = omit,
    include_build_error: bool | Omit = omit,
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> SyncPage[BenchmarkRuntime]:
    """List the caller's organization-scoped spec runtimes.

    Args:
      include_build_error: Look up safe failure summaries for failed Modal builds on this page.

      extra_headers: Send extra headers

      extra_query: Add additional query parameters to the request

      extra_body: Add additional JSON properties to the request

      timeout: Override the client-level default timeout for this request, in seconds
    """
    return self._get(
      "/api/v1/specs/runtimes",
      cast_to=SyncPage[BenchmarkRuntime],
      options=make_request_options(
        params=maybe_transform(
          {
            "cursor": omit if cursor is None else cursor,
            "limit": limit,
            "sort": sort,
            "order": order,
            "search": search,
            "include_build_error": include_build_error,
          }
        ),
        extra_headers=extra_headers,
        extra_query=extra_query,
        extra_body=extra_body,
        timeout=timeout,
      ),
    )

  def list_training_runs(
    self,
    spec_id: str,
    *,
    has_training_execution: bool | None | Omit = omit,
    status: SequenceNotStr[str] | None | Omit = omit,
    cursor: str | None | Omit = omit,
    limit: int | Omit = omit,
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> SyncPage[TrainingRunResponse]:
    """List training runs by creation time and ID, newest first. Cursors do not hold a
    snapshot.

    Args:
      status: Return only runs in these statuses; repeat for each status.

      extra_headers: Send extra headers

      extra_query: Add additional query parameters to the request

      extra_body: Add additional JSON properties to the request

      timeout: Override the client-level default timeout for this request, in seconds
    """
    if isinstance(spec_id, str) and not spec_id:
      raise ValueError(f"Expected a non-empty value for `spec_id` but received {spec_id!r}")
    return self._get(
      path_template(
        "/api/v1/specs/{spec_id}/training-runs",
        spec_id=spec_id,
      ),
      cast_to=SyncPage[TrainingRunResponse],
      options=make_request_options(
        params=maybe_transform(
          {
            "has_training_execution": has_training_execution,
            "status": status,
            "cursor": omit if cursor is None else cursor,
            "limit": limit,
          }
        ),
        extra_headers=extra_headers,
        extra_query=extra_query,
        extra_body=extra_body,
        timeout=timeout,
      ),
    )

  def list_evaluation_runs(
    self,
    spec_id: str,
    *,
    status: Iterable[
      Literal["pending", "registered", "running", "completed", "failed", "cancelled"]
    ]
    | None
    | Omit = omit,
    training_run_id: str | None | Omit = omit,
    base_model_slug: str | None | Omit = omit,
    cursor: str | None | Omit = omit,
    limit: int | Omit = omit,
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> SyncPage[EvalRun]:
    """List evaluation runs by creation time and ID, newest first. Cursors do not hold a
    snapshot.

    Args:
      status: Return only runs in these statuses; repeat for each status.

      training_run_id: Return only evaluations of this training run's checkpoints.

      base_model_slug: Return only runs of this base model.

      extra_headers: Send extra headers

      extra_query: Add additional query parameters to the request

      extra_body: Add additional JSON properties to the request

      timeout: Override the client-level default timeout for this request, in seconds
    """
    if isinstance(spec_id, str) and not spec_id:
      raise ValueError(f"Expected a non-empty value for `spec_id` but received {spec_id!r}")
    return self._get(
      path_template(
        "/api/v1/specs/{spec_id}/eval-runs",
        spec_id=spec_id,
      ),
      cast_to=SyncPage[EvalRun],
      options=make_request_options(
        params=maybe_transform(
          {
            "status": status,
            "training_run_id": training_run_id,
            "base_model_slug": base_model_slug,
            "cursor": omit if cursor is None else cursor,
            "limit": limit,
          }
        ),
        extra_headers=extra_headers,
        extra_query=extra_query,
        extra_body=extra_body,
        timeout=timeout,
      ),
    )

  def retrieve_readiness(
    self,
    spec_id: str,
    *,
    refresh: bool | Omit = omit,
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> BenchmarkReadiness:
    """Return whether a spec is ready to launch. A spec is ready when it is fully ingested, all
    required organization secrets are available, and all task environments are built. When
    it is not ready, the response identifies the remaining blockers.

    Args:
      refresh: Check in-flight task environment builds with their provider and store the result
        before answering. Set to false to answer from the stored status without changing
        anything; a build that has just finished can then still be reported as building.

      extra_headers: Send extra headers

      extra_query: Add additional query parameters to the request

      extra_body: Add additional JSON properties to the request

      timeout: Override the client-level default timeout for this request, in seconds
    """
    if isinstance(spec_id, str) and not spec_id:
      raise ValueError(f"Expected a non-empty value for `spec_id` but received {spec_id!r}")
    return self._get(
      path_template(
        "/api/v1/specs/{spec_id}/readiness",
        spec_id=spec_id,
      ),
      cast_to=BenchmarkReadiness,
      options=make_request_options(
        params=maybe_transform(
          {
            "refresh": refresh,
          }
        ),
        extra_headers=extra_headers,
        extra_query=extra_query,
        extra_body=extra_body,
        timeout=timeout,
      ),
    )


class SpecsWithRawResponse:
  def __init__(self, resource: Specs) -> None:
    self._resource = resource
    self.list = to_raw_response_wrapper(resource.list)
    self.retrieve = to_raw_response_wrapper(resource.retrieve)
    self.update = to_raw_response_wrapper(resource.update)
    self.delete = to_raw_response_wrapper(resource.delete)
    self.create_upload = to_raw_response_wrapper(resource.create_upload)
    self.register = to_raw_response_wrapper(resource.register)
    self.list_runtimes = to_raw_response_wrapper(resource.list_runtimes)
    self.list_training_runs = to_raw_response_wrapper(resource.list_training_runs)
    self.list_evaluation_runs = to_raw_response_wrapper(resource.list_evaluation_runs)
    self.retrieve_readiness = to_raw_response_wrapper(resource.retrieve_readiness)

  @cached_property
  def diagnostics(self) -> DiagnosticsWithRawResponse:
    return DiagnosticsWithRawResponse(self._resource.diagnostics)

  @cached_property
  def ingestion(self) -> IngestionWithRawResponse:
    return IngestionWithRawResponse(self._resource.ingestion)

  @cached_property
  def operations(self) -> OperationsWithRawResponse:
    return OperationsWithRawResponse(self._resource.operations)

  @cached_property
  def details(self) -> DetailsWithRawResponse:
    return DetailsWithRawResponse(self._resource.details)

  @cached_property
  def tasks(self) -> TasksWithRawResponse:
    return TasksWithRawResponse(self._resource.tasks)

  @cached_property
  def images(self) -> ImagesWithRawResponse:
    return ImagesWithRawResponse(self._resource.images)

  @cached_property
  def tools(self) -> ToolsWithRawResponse:
    return ToolsWithRawResponse(self._resource.tools)

  @cached_property
  def runtimes(self) -> RuntimesWithRawResponse:
    return RuntimesWithRawResponse(self._resource.runtimes)
