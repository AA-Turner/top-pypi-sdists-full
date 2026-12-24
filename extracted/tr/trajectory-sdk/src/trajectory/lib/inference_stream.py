from collections.abc import Iterator
from enum import Enum

import httpx2

from trajectory._exceptions import APIError
from trajectory._streaming import ChunkT, ServerSentEvent, Stream


class StreamKind(Enum):
  CHAT = "chat"
  RESPONSES = "responses"


class InferenceStream(Stream[ChunkT]):
  kind: StreamKind

  def _iter_bytes_until_terminal(self) -> Iterator[bytes]:
    try:
      yield from self.response.iter_bytes()
    except httpx2.TransportError as exc:
      raise self._interrupted_error() from exc
    raise self._interrupted_error()

  def _iter_events(self) -> Iterator[ServerSentEvent]:
    for event in self._decoder.iter_bytes(self._iter_bytes_until_terminal()):
      if event.data.startswith("[DONE]"):
        if self.kind is StreamKind.CHAT and event.data == "[DONE]":
          return
        break
      yield event
      if self.kind is StreamKind.RESPONSES:
        data = event.json()
        if isinstance(data, dict) and data.get("type") in (
          "response.completed",
          "response.incomplete",
          "response.failed",
        ):
          return
    raise self._interrupted_error()

  def _interrupted_error(self) -> APIError:
    message = "Stream closed before its terminal event"
    return APIError(
      message,
      request=self.response.request,
      body={
        "message": message,
        "type": "api_error",
        "code": "stream_interrupted",
        "retryable": True,
      },
    )


class ChatStream(InferenceStream[ChunkT]):
  kind = StreamKind.CHAT


class ResponsesStream(InferenceStream[ChunkT]):
  kind = StreamKind.RESPONSES
