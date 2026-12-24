# File generated from our OpenAPI spec by Spotless. See CONTRIBUTING.md for details.

from __future__ import annotations

from functools import cached_property
from typing import Any, Literal

import httpx2

from trajectory._base_client import make_request_options, path_template
from trajectory._resource import APIResource
from trajectory._response import to_raw_response_wrapper
from trajectory._types import Headers, NotGiven, Omit, not_given, omit
from trajectory._utils import maybe_transform
from trajectory.resources.specs.diagnostics.findings import Findings, FindingsWithRawResponse
from trajectory.types.benchmark_diagnostic_status_response import BenchmarkDiagnosticStatusResponse
from trajectory.types.benchmark_diagnostics_response import BenchmarkDiagnosticsResponse
from trajectory.types.run_options_param import RunOptionsParam
from trajectory.types.specs.diagnostics.diagnostics_start_params import DiagnosticsStartParams
from trajectory.types.start_benchmark_diagnostics_response import StartBenchmarkDiagnosticsResponse


class Diagnostics(APIResource):
  @cached_property
  def with_raw_response(self) -> DiagnosticsWithRawResponse:
    return DiagnosticsWithRawResponse(self)

  @cached_property
  def findings(self) -> Findings:
    return Findings(self._client)

  def start(
    self,
    *,
    spec_id: str,
    base_model_slug: Literal[
      "meta-models/Muse-Glimmer-30B",
      "meta-models/Muse-Spark-1.2-816B-A42B-NVFP4-open",
      "typesafe/jev-1.14",
      "google/gemini-decision-1",
      "google/gemini-decision-2",
      "baseten/joey-1",
      "baseten/elephant-1",
      "baseten/mammoth-1",
      "baseten/groundhog-1",
      "baseten/bison-1",
      "thinkingmachines/Inkling-2-Small",
      "thinkingmachines/Inkling-2-Mini",
      "deepseek-ai/DeepSeek-V4.1-Flash",
      "thinkingmachines/Inkling-Small",
      "Qwen/Qwen3.5-4B",
      "Qwen/Qwen3.5-9B",
      "Qwen/Qwen3.5-397B-A17B",
      "Qwen/Qwen3.6-35B-A3B",
      "Qwen/Qwen4-35B-A3B",
      "Qwen/Qwen3.8-27B",
      "nvidia/NVIDIA-Nemotron-3-Ultra-550B-A55B-BF16",
      "nvidia/NVIDIA-Nemotron-3-Super-120B-A12B-BF16",
      "nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16",
      "nvidia/NVIDIA-Nemotron-3.5-Super-120B-A12B-BF16",
      "openai/gpt-6.1-sol",
      "openai/gpt-6-luna",
      "openai/gpt-6-sol",
      "openai/gpt-6-astra",
      "openai/gpt-5.6-sol",
      "openai/gpt-5.6-luna",
      "anthropic/claude-opus-5.5",
      "anthropic/claude-sonnet-5.5",
      "openai/gpt-5-mini",
      "openai/gpt-5.4-mini",
      "openai/gpt-5.5",
      "anthropic/claude-sonnet-4.6",
      "google/gemini-3.1-pro-preview",
      "z-ai/glm-5.3",
      "z-ai/glm-5.3-flash",
      "moonshotai/kimi-k3",
    ]
    | Omit = omit,
    options: RunOptionsParam | None | Omit = omit,
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> StartBenchmarkDiagnosticsResponse:
    """Start diagnostics for an existing spec after its images are ready. Defaults to Nemotron
    3.5 Lightning.

    Args:
      options: Evaluation settings, as for createEvalRun, such as reasoning_effort and
        max_output_tokens_per_turn; the diagnostic sets its own sample counts.

      extra_headers: Send extra headers

      extra_query: Add additional query parameters to the request

      extra_body: Add additional JSON properties to the request

      timeout: Override the client-level default timeout for this request, in seconds
    """
    return self._post(
      "/api/v1/specs/diagnostics/run",
      cast_to=StartBenchmarkDiagnosticsResponse,
      body=maybe_transform(
        {
          "spec_id": spec_id,
          "base_model_slug": base_model_slug,
          "options": options,
        },
        DiagnosticsStartParams,
      ),
      options=make_request_options(
        extra_headers=extra_headers,
        extra_query=extra_query,
        extra_body=extra_body,
        timeout=timeout,
      ),
    )

  def get_status(
    self,
    diagnostic_id: str,
    *,
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> BenchmarkDiagnosticStatusResponse:
    """Poll the status of a spec diagnostic.

    Call repeatedly until ``status`` is ``completed``, ``failed``, or ``cancelled``,
    then call ``retrieve()`` to retrieve task outcomes and failure reasons.

    Args:
      extra_headers: Send extra headers

      extra_query: Add additional query parameters to the request

      extra_body: Add additional JSON properties to the request

      timeout: Override the client-level default timeout for this request, in seconds
    """
    if isinstance(diagnostic_id, str) and not diagnostic_id:
      raise ValueError(
        f"Expected a non-empty value for `diagnostic_id` but received {diagnostic_id!r}"
      )
    return self._get(
      path_template(
        "/api/v1/specs/diagnostics/runs/{diagnostic_id}/status",
        diagnostic_id=diagnostic_id,
      ),
      cast_to=BenchmarkDiagnosticStatusResponse,
      options=make_request_options(
        extra_headers=extra_headers,
        extra_query=extra_query,
        extra_body=extra_body,
        timeout=timeout,
      ),
    )

  def retrieve(
    self,
    diagnostic_id: str,
    *,
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> BenchmarkDiagnosticsResponse:
    """Get task outcomes and failure reasons after a spec diagnostic finishes.

    This endpoint returns HTTP 409 while the diagnostic is still pending or running.
    Poll ``get_status()`` until ``status`` is ``completed``, ``failed``, or
    ``cancelled`` before calling this method.

    Args:
      extra_headers: Send extra headers

      extra_query: Add additional query parameters to the request

      extra_body: Add additional JSON properties to the request

      timeout: Override the client-level default timeout for this request, in seconds
    """
    if isinstance(diagnostic_id, str) and not diagnostic_id:
      raise ValueError(
        f"Expected a non-empty value for `diagnostic_id` but received {diagnostic_id!r}"
      )
    return self._get(
      path_template(
        "/api/v1/specs/diagnostics/runs/{diagnostic_id}",
        diagnostic_id=diagnostic_id,
      ),
      cast_to=BenchmarkDiagnosticsResponse,
      options=make_request_options(
        extra_headers=extra_headers,
        extra_query=extra_query,
        extra_body=extra_body,
        timeout=timeout,
      ),
    )


class DiagnosticsWithRawResponse:
  def __init__(self, resource: Diagnostics) -> None:
    self._resource = resource
    self.start = to_raw_response_wrapper(resource.start)
    self.get_status = to_raw_response_wrapper(resource.get_status)
    self.retrieve = to_raw_response_wrapper(resource.retrieve)

  @cached_property
  def findings(self) -> FindingsWithRawResponse:
    return FindingsWithRawResponse(self._resource.findings)
