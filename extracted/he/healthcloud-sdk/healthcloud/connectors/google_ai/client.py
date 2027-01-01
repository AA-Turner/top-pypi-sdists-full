from __future__ import annotations

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    GoogleAIEmbedRequest,
    GoogleAIGenerateRequest,
    GoogleAIInvokeA1cVisionCaptureRequest,
)
from .models import (
    GoogleAIEmbedResponse,
    GoogleAIGenerateResponse,
    GoogleAIInvokeA1cVisionCaptureResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "google-ai"


class GoogleAIClient(ConnectorClient):
    """SDK client for the Google Ai connector."""

    def __init__(
        self,
        gateway_url: str,
        *,
        api_key: str,
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials("google_ai", api_key=api_key)
        self._creds: dict[str, JsonValue] = {"api_key": api_key}

    def invoke_a1c_vision_capture(
        self, request: GoogleAIInvokeA1cVisionCaptureRequest
    ) -> GoogleAIInvokeA1cVisionCaptureResponse:
        image_url = request.image_url
        body = self._merge(self._creds, {"image_url": image_url})
        raw = self._post_raw(self._make_path(_SLUG, "invoke-a1c-vision-capture"), body)
        return GoogleAIInvokeA1cVisionCaptureResponse.from_dict(raw)

    def generate(self, request: GoogleAIGenerateRequest) -> GoogleAIGenerateResponse:
        prompt = request.prompt
        model = request.model
        contents = request.contents
        body = self._merge(self._creds, {"prompt": prompt, "model": model, "contents": contents})
        raw = self._post_raw(self._make_path(_SLUG, "generate"), body)
        return GoogleAIGenerateResponse.from_dict(raw)

    def embed(self, request: GoogleAIEmbedRequest) -> GoogleAIEmbedResponse:
        text = request.text
        model = request.model
        body = self._merge(self._creds, {"text": text, "model": model})
        raw = self._post_raw(self._make_path(_SLUG, "embed"), body)
        return GoogleAIEmbedResponse.from_dict(raw)
