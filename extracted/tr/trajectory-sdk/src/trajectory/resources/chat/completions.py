# File generated from our OpenAPI spec by Spotless. See CONTRIBUTING.md for details.

from __future__ import annotations

from functools import cached_property
from typing import Any, Iterable, Literal, Mapping, overload

import httpx2

from trajectory._base_client import DEFAULT_TIMEOUT, make_request_options, serialize_header
from trajectory._resource import APIResource
from trajectory._response import to_raw_response_wrapper
from trajectory._streaming import Stream
from trajectory._types import Headers, NotGiven, Omit, not_given, omit
from trajectory._utils import maybe_transform
from trajectory.lib.inference_stream import ChatStream
from trajectory.types.chat_completion_params import ChatCompletionParams, ChatMessageParam
from trajectory.types.inference.chat_completion_chunk import ChatCompletionChunk
from trajectory.types.inference.chat_completion_response import ChatCompletionResponse


class Completions(APIResource):
  @cached_property
  def with_raw_response(self) -> CompletionsWithRawResponse:
    return CompletionsWithRawResponse(self)

  @overload
  def create(
    self,
    *,
    model: str,
    messages: Iterable[ChatMessageParam | Mapping[str, Any]],
    x_trajectory_id: str | None | Omit = omit,
    idempotency_key: str | None | Omit = omit,
    stream: Literal[False] | None | Omit = omit,
    disable_thinking: bool | None | Omit = omit,
    temperature: float | None | Omit = omit,
    max_tokens: int | None | Omit = omit,
    top_p: float | None | Omit = omit,
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> ChatCompletionResponse: ...

  @overload
  def create(
    self,
    *,
    model: str,
    messages: Iterable[ChatMessageParam | Mapping[str, Any]],
    x_trajectory_id: str | None | Omit = omit,
    idempotency_key: str | None | Omit = omit,
    stream: Literal[True],
    disable_thinking: bool | None | Omit = omit,
    temperature: float | None | Omit = omit,
    max_tokens: int | None | Omit = omit,
    top_p: float | None | Omit = omit,
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> Stream[ChatCompletionChunk]: ...

  @overload
  def create(
    self,
    *,
    model: str,
    messages: Iterable[ChatMessageParam | Mapping[str, Any]],
    x_trajectory_id: str | None | Omit = omit,
    idempotency_key: str | None | Omit = omit,
    stream: bool,
    disable_thinking: bool | None | Omit = omit,
    temperature: float | None | Omit = omit,
    max_tokens: int | None | Omit = omit,
    top_p: float | None | Omit = omit,
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> ChatCompletionResponse | Stream[ChatCompletionChunk]: ...

  def create(
    self,
    *,
    model: str,
    messages: Iterable[ChatMessageParam | Mapping[str, Any]],
    x_trajectory_id: str | None | Omit = omit,
    idempotency_key: str | None | Omit = omit,
    stream: bool | None | Omit = omit,
    disable_thinking: bool | None | Omit = omit,
    temperature: float | None | Omit = omit,
    max_tokens: int | None | Omit = omit,
    top_p: float | None | Omit = omit,
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> ChatCompletionResponse | Stream[ChatCompletionChunk]:
    """Create Chat Completion

    Args:
      x_trajectory_id: ID returned by creating a trajectory. Required for every Chat Completions request,
        including requests authenticated with an organization API key. An SDK client can
        supply it in its default headers.

      max_tokens: Maximum generated tokens, including reasoning tokens when emitted.

      extra_headers: Send extra headers

      extra_query: Add additional query parameters to the request

      extra_body: Add additional JSON properties to the request

      timeout: Override the default timeout, in seconds; Default timeout is 90 mins for this endpoint
    """
    if isinstance(timeout, NotGiven):
      timeout = httpx2.Timeout(DEFAULT_TIMEOUT)
      timeout.read = 90 * 60
    return self._post(
      "/v1/chat/completions",
      cast_to=ChatCompletionResponse,
      stream=stream is True,
      stream_cls=ChatStream[ChatCompletionChunk],
      body=maybe_transform(
        {
          "model": model,
          "messages": messages,
          "stream": stream,
          "disable_thinking": disable_thinking,
          "temperature": temperature,
          "max_tokens": max_tokens,
          "top_p": top_p,
        },
        ChatCompletionParams,
      ),
      options=make_request_options(
        headers={
          "X-Trajectory-Id": serialize_header(x_trajectory_id),
          "Idempotency-Key": serialize_header(idempotency_key),
        },
        extra_headers=(
          {"Idempotency-Key": omit, **(extra_headers or {})}
          if idempotency_key is None
          else extra_headers
        ),
        extra_query=extra_query,
        extra_body=extra_body,
        timeout=timeout,
        idempotency_header=("Idempotency-Key" if isinstance(idempotency_key, Omit) else None),
      ),
    )


class CompletionsWithRawResponse:
  def __init__(self, resource: Completions) -> None:
    self._resource = resource
    self.create = to_raw_response_wrapper(resource.create)
