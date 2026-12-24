# File generated from our OpenAPI spec by Spotless. See CONTRIBUTING.md for details.

from __future__ import annotations

from functools import cached_property
from typing import Any, Iterable, Literal, Mapping

import httpx2

from trajectory._base_client import make_request_options, path_template, serialize_header
from trajectory._resource import APIResource
from trajectory._response import to_raw_response_wrapper
from trajectory._types import Headers, NotGiven, Omit, not_given, omit
from trajectory._utils import maybe_transform
from trajectory.types.benchmark_ingestion_operation_page import BenchmarkIngestionOperationPage
from trajectory.types.benchmark_ingestion_session import BenchmarkIngestionSession
from trajectory.types.benchmark_ingestion_upload_urls import BenchmarkIngestionUploadUrls
from trajectory.types.specs.ingestion.benchmark_ingestion_operation_status import (
  BenchmarkIngestionOperationStatus,
)
from trajectory.types.specs.ingestion.ingestion_allocate_uploads_params import (
  BenchmarkIngestionUploadObjectParam,
  IngestionAllocateUploadsParams,
)
from trajectory.types.specs.ingestion.ingestion_create_session_params import (
  IngestionCreateSessionParams,
)
from trajectory.types.specs.ingestion.ingestion_finalize_params import IngestionFinalizeParams
from trajectory.types.specs.ingestion.ingestion_validate_task_part_params import (
  IngestionValidateTaskPartParams,
)
from trajectory.types.specs.task_spec_param import TaskSpecParam


class Ingestion(APIResource):
  @cached_property
  def with_raw_response(self) -> IngestionWithRawResponse:
    return IngestionWithRawResponse(self)

  def create_session(
    self,
    *,
    idempotency_key: str,
    metadata: Mapping[str, Any],
    upload_digest: str,
    spec_name: str,
    build_images: bool | Omit = omit,
    skip_image_cache: bool | Omit = omit,
    project_id: str | None | Omit = omit,
    project_name: str | None | Omit = omit,
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> BenchmarkIngestionSession:
    """Create Spec Submission Session

    Args:
      spec_name: Reusing a spec name pushes a new version of that spec.

      skip_image_cache: Build every image from its Dockerfile without reusing one already built from the
        same files. Requires build_images.

      project_id: The spec's project ID. Provide project_id or project_name for every ingestion.

      project_name: The spec's project name. Provide project_id or project_name for every ingestion.

      extra_headers: Send extra headers

      extra_query: Add additional query parameters to the request

      extra_body: Add additional JSON properties to the request

      timeout: Override the client-level default timeout for this request, in seconds
    """
    return self._post(
      "/api/v1/specs/ingestion/sessions",
      cast_to=BenchmarkIngestionSession,
      body=maybe_transform(
        {
          "metadata": metadata,
          "upload_digest": upload_digest,
          "spec_name": spec_name,
          "build_images": build_images,
          "skip_image_cache": skip_image_cache,
          "project_id": project_id,
          "project_name": project_name,
        },
        IngestionCreateSessionParams,
      ),
      options=make_request_options(
        headers={
          "Idempotency-Key": serialize_header(idempotency_key),
        },
        extra_headers=extra_headers,
        extra_query=extra_query,
        extra_body=extra_body,
        timeout=timeout,
      ),
    )

  def allocate_uploads(
    self,
    operation_id: str,
    *,
    files: Iterable[BenchmarkIngestionUploadObjectParam],
    upload_method: Literal["put", "post"] | Omit = omit,
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> BenchmarkIngestionUploadUrls:
    """Allocate Spec Submission Uploads

    Args:
      files: At most 1000 files and 1024 KiB with `put`, or 5000 files and 4096 KiB with
        `post`.

      upload_method: `put` returns a signed PUT URL per file. `post` returns one signed form-upload
        policy for the whole batch; uploads are checked against their declarations when
        the submission is verified.

      extra_headers: Send extra headers

      extra_query: Add additional query parameters to the request

      extra_body: Add additional JSON properties to the request

      timeout: Override the client-level default timeout for this request, in seconds
    """
    if isinstance(operation_id, str) and not operation_id:
      raise ValueError(
        f"Expected a non-empty value for `operation_id` but received {operation_id!r}"
      )
    return self._post(
      path_template(
        "/api/v1/specs/ingestion/sessions/{operation_id}/uploads",
        operation_id=operation_id,
      ),
      cast_to=BenchmarkIngestionUploadUrls,
      body=maybe_transform(
        {
          "files": files,
          "upload_method": upload_method,
        },
        IngestionAllocateUploadsParams,
      ),
      options=make_request_options(
        extra_headers=extra_headers,
        extra_query=extra_query,
        extra_body=extra_body,
        timeout=timeout,
      ),
    )

  def validate_task_part(
    self,
    *,
    tasks: Iterable[TaskSpecParam],
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> httpx2.Response:
    """Validate task fields before upload. Cross-task and artifact checks run during ingestion.

    Args:
      extra_headers: Send extra headers

      extra_query: Add additional query parameters to the request

      extra_body: Add additional JSON properties to the request

      timeout: Override the client-level default timeout for this request, in seconds
    """
    return self._post(
      "/api/v1/specs/ingestion/task-parts/validate",
      cast_to=None,
      body=maybe_transform(
        {
          "tasks": tasks,
        },
        IngestionValidateTaskPartParams,
      ),
      options=make_request_options(
        extra_headers=extra_headers,
        extra_query=extra_query,
        extra_body=extra_body,
        timeout=timeout,
      ),
    )

  def cancel(
    self,
    operation_id: str,
    *,
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> BenchmarkIngestionOperationStatus:
    """Cancel an uploading, queued, or running submission; finished submissions return 409.

    Args:
      extra_headers: Send extra headers

      extra_query: Add additional query parameters to the request

      extra_body: Add additional JSON properties to the request

      timeout: Override the client-level default timeout for this request, in seconds
    """
    if isinstance(operation_id, str) and not operation_id:
      raise ValueError(
        f"Expected a non-empty value for `operation_id` but received {operation_id!r}"
      )
    return self._post(
      path_template(
        "/api/v1/specs/ingestion/sessions/{operation_id}/cancel",
        operation_id=operation_id,
      ),
      cast_to=BenchmarkIngestionOperationStatus,
      options=make_request_options(
        extra_headers=extra_headers,
        extra_query=extra_query,
        extra_body=extra_body,
        timeout=timeout,
      ),
    )

  def finalize(
    self,
    operation_id: str,
    *,
    object_count: int,
    part_count: int,
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> BenchmarkIngestionOperationStatus:
    """Finalize Spec Submission

    Args:
      extra_headers: Send extra headers

      extra_query: Add additional query parameters to the request

      extra_body: Add additional JSON properties to the request

      timeout: Override the client-level default timeout for this request, in seconds
    """
    if isinstance(operation_id, str) and not operation_id:
      raise ValueError(
        f"Expected a non-empty value for `operation_id` but received {operation_id!r}"
      )
    return self._post(
      path_template(
        "/api/v1/specs/ingestion/sessions/{operation_id}/finalize",
        operation_id=operation_id,
      ),
      cast_to=BenchmarkIngestionOperationStatus,
      body=maybe_transform(
        {
          "object_count": object_count,
          "part_count": part_count,
        },
        IngestionFinalizeParams,
      ),
      options=make_request_options(
        extra_headers=extra_headers,
        extra_query=extra_query,
        extra_body=extra_body,
        timeout=timeout,
      ),
    )

  def retrieve(
    self,
    operation_id: str,
    *,
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> BenchmarkIngestionOperationStatus:
    """Get Spec Submission Operation

    Args:
      extra_headers: Send extra headers

      extra_query: Add additional query parameters to the request

      extra_body: Add additional JSON properties to the request

      timeout: Override the client-level default timeout for this request, in seconds
    """
    if isinstance(operation_id, str) and not operation_id:
      raise ValueError(
        f"Expected a non-empty value for `operation_id` but received {operation_id!r}"
      )
    return self._get(
      path_template(
        "/api/v1/specs/ingestion/operations/{operation_id}",
        operation_id=operation_id,
      ),
      cast_to=BenchmarkIngestionOperationStatus,
      options=make_request_options(
        extra_headers=extra_headers,
        extra_query=extra_query,
        extra_body=extra_body,
        timeout=timeout,
      ),
    )

  def list_items(
    self,
    operation_id: str,
    kind: Literal["result", "failure", "runtime", "runtime_task"],
    *,
    after: str | Omit = omit,
    limit: int | Omit = omit,
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> BenchmarkIngestionOperationPage:
    """List Spec Submission Items

    Args:
      extra_headers: Send extra headers

      extra_query: Add additional query parameters to the request

      extra_body: Add additional JSON properties to the request

      timeout: Override the client-level default timeout for this request, in seconds
    """
    if isinstance(operation_id, str) and not operation_id:
      raise ValueError(
        f"Expected a non-empty value for `operation_id` but received {operation_id!r}"
      )
    if isinstance(kind, str) and not kind:
      raise ValueError(f"Expected a non-empty value for `kind` but received {kind!r}")
    return self._get(
      path_template(
        "/api/v1/specs/ingestion/operations/{operation_id}/{kind}",
        operation_id=operation_id,
        kind=kind,
      ),
      cast_to=BenchmarkIngestionOperationPage,
      options=make_request_options(
        params=maybe_transform(
          {
            "after": after,
            "limit": limit,
          }
        ),
        extra_headers=extra_headers,
        extra_query=extra_query,
        extra_body=extra_body,
        timeout=timeout,
      ),
    )


class IngestionWithRawResponse:
  def __init__(self, resource: Ingestion) -> None:
    self._resource = resource
    self.create_session = to_raw_response_wrapper(resource.create_session)
    self.allocate_uploads = to_raw_response_wrapper(resource.allocate_uploads)
    self.validate_task_part = to_raw_response_wrapper(resource.validate_task_part)
    self.cancel = to_raw_response_wrapper(resource.cancel)
    self.finalize = to_raw_response_wrapper(resource.finalize)
    self.retrieve = to_raw_response_wrapper(resource.retrieve)
    self.list_items = to_raw_response_wrapper(resource.list_items)
