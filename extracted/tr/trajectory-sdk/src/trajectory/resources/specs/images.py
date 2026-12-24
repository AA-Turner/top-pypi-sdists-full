# File generated from our OpenAPI spec by Spotless. See CONTRIBUTING.md for details.

from __future__ import annotations

from functools import cached_property
from typing import Any

import httpx2

from trajectory._base_client import make_request_options, path_template
from trajectory._resource import APIResource
from trajectory._response import to_raw_response_wrapper
from trajectory._types import Headers, NotGiven, Omit, not_given, omit
from trajectory._utils import maybe_transform
from trajectory.types.benchmark_image_build_response import BenchmarkImageBuildResponse
from trajectory.types.benchmark_images_page import BenchmarkImagesPage


class Images(APIResource):
  @cached_property
  def with_raw_response(self) -> ImagesWithRawResponse:
    return ImagesWithRawResponse(self)

  def list(
    self,
    spec_id: str,
    *,
    cursor: str | None | Omit = omit,
    limit: int | Omit = omit,
    include_build_error: bool | Omit = omit,
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> BenchmarkImagesPage:
    """List the spec's task images with build status in ascending task-ID order, refreshing
    in-flight provider builds on the returned page (building -> ready/failed) as a side
    effect.

    Args:
      include_build_error: Look up safe failure summaries for failed Modal builds on this page.

      extra_headers: Send extra headers

      extra_query: Add additional query parameters to the request

      extra_body: Add additional JSON properties to the request

      timeout: Override the client-level default timeout for this request, in seconds
    """
    if isinstance(spec_id, str) and not spec_id:
      raise ValueError(f"Expected a non-empty value for `spec_id` but received {spec_id!r}")
    return self._get(
      path_template(
        "/api/v1/specs/{spec_id}/images",
        spec_id=spec_id,
      ),
      cast_to=BenchmarkImagesPage,
      options=make_request_options(
        params=maybe_transform(
          {
            "cursor": omit if cursor is None else cursor,
            "limit": limit,
            "include_build_error": include_build_error,
          }
        ),
        extra_headers=extra_headers,
        extra_query=extra_query,
        extra_body=extra_body,
        timeout=timeout,
      ),
    )

  def build(
    self,
    spec_id: str,
    *,
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> BenchmarkImageBuildResponse:
    """Trigger provider image builds for every unbuilt task image of the spec and acknowledge
    the request. Build completion is asynchronous; poll listSpecImages, reading every page
    through next_cursor, until no image reports build_status=building. If the organization's
    image-build limit fills partway, the request is still acknowledged and the images it
    could not admit keep their build_status (pending or failed) until it is requested again;
    a 429 means none were admitted.

    Args:
      extra_headers: Send extra headers

      extra_query: Add additional query parameters to the request

      extra_body: Add additional JSON properties to the request

      timeout: Override the client-level default timeout for this request, in seconds
    """
    if isinstance(spec_id, str) and not spec_id:
      raise ValueError(f"Expected a non-empty value for `spec_id` but received {spec_id!r}")
    return self._post(
      path_template(
        "/api/v1/specs/{spec_id}/images/build",
        spec_id=spec_id,
      ),
      cast_to=BenchmarkImageBuildResponse,
      options=make_request_options(
        extra_headers=extra_headers,
        extra_query=extra_query,
        extra_body=extra_body,
        timeout=timeout,
      ),
    )


class ImagesWithRawResponse:
  def __init__(self, resource: Images) -> None:
    self._resource = resource
    self.list = to_raw_response_wrapper(resource.list)
    self.build = to_raw_response_wrapper(resource.build)
