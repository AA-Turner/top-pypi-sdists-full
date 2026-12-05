"""Calls to Mistral's image_generation connector, shared by the generate_image and edit_image tools."""

from typing import Annotated, Literal
from urllib.parse import urlparse

from pydantic import BaseModel, JsonValue, StringConstraints, ValidationError

from mistralai.client.httpclient import httpx as client_http
from mistralai.vibe.harness.app_server.session.models.content import ImageContentBlock
from mistralai.vibe.harness.core import protocol as core_protocol
from mistralai.vibe.harness.runtime.capabilities import McpToolCallFailed
from mistralai.vibe.harness.runtime.content import to_core_image_content
from mistralai.vibe_agents.sdk.assembly.connectors import MistralConnectorApi
from mistralai.vibe_agents.sdk.assembly.local_mistral import MissingLocalMistralIdentity
from mistralai.vibe_agents.sdk.assembly.tool_identity import tool_connector_api
from mistralai.vibe_agents.sdk.authoring.errors import MistralConnectorNotFoundError, SdkError
from mistralai.vibe_agents.sdk.authoring.tool_errors import ToolError
from mistralai.workflows.exceptions import WorkflowError
from mistralai.workflows.worker_client.errors import SDKError as WorkerClientError

_CONNECTOR = "image_generation"
_TOO_MANY_REQUESTS = 429
_UNAVAILABLE = "Tell the user image generation is unavailable."
_CANNOT_ACT_AS_USER = f"Image generation cannot act as the session user. {_UNAVAILABLE}"


class _ImageResult(BaseModel):
    url: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


async def _call_image_tool(
    tool_name: Literal["generate_image", "edit_image"], arguments: dict[str, JsonValue], *, alt_text: str | None = None
) -> ImageContentBlock:
    """Call a tool of the image_generation connector, and return a block that links to the new image.

    The block has no media type: the URL's extension does not always match the file.
    """
    api = _connector_api()
    try:
        result = await api.call_tool_via_gateway(_CONNECTOR, tool_name, arguments, meta=None)
    except WorkflowError as error:
        raise ToolError(_CANNOT_ACT_AS_USER) from error
    except WorkerClientError as error:
        # The executor credentials hook raises WorkflowError for a 400 or 403 on the session user's token request;
        # any other status arrives here as the worker client's SDKError.
        raise _status_error(error.status_code, refused=_CANNOT_ACT_AS_USER) from error
    except MistralConnectorNotFoundError as error:
        raise ToolError(
            f"The {_CONNECTOR} connector is not available for this API key or environment (HTTP 404). {_UNAVAILABLE}"
        ) from error
    except client_http.HTTPStatusError as error:
        status = error.response.status_code
        raise _status_error(status, refused=f"The image service refused the call (HTTP {status}).") from error
    except client_http.TimeoutException as error:
        raise ToolError("The image service did not answer in time. Try again later.") from error
    except client_http.RequestError as error:
        raise ToolError("The image service cannot be reached. Try again later.") from error
    except (RuntimeError, ValueError) as error:
        raise ToolError(f"The image service returned an error ({type(error).__name__}).") from error
    finally:
        await api.close()
    if isinstance(result, McpToolCallFailed):
        raise ToolError(f"The image service reported an error: {result.message}")
    text = next((block.text for block in result.content if isinstance(block, core_protocol.TextContentBlock)), "")
    try:
        url = _ImageResult.model_validate_json(text).url
    except ValidationError as error:
        raise ToolError("The image service returned a response this tool cannot read. Try again later.") from error
    if not _is_valid_image_url(url):
        raise ToolError("The image service returned an image URL that is not valid.")
    return ImageContentBlock(uri=url, alt_text=alt_text)


def _connector_api() -> MistralConnectorApi:
    try:
        return tool_connector_api()
    except MissingLocalMistralIdentity as error:
        raise ToolError(
            f"Image generation is not configured: set MISTRAL_API_KEY or MISTRAL_CLIENT_API_KEY. {_UNAVAILABLE}"
        ) from error
    except SdkError as error:
        # The message names the variable, never the key.
        raise ToolError(f"Image generation is not configured: {error}. {_UNAVAILABLE}") from error


def _status_error(status: int, *, refused: str) -> ToolError:
    if status == _TOO_MANY_REQUESTS or status >= 500:
        return ToolError(f"The image service is busy (HTTP {status}). Try again later.")
    return ToolError(refused)


def _is_valid_image_url(url: str) -> bool:
    """Whether the harness takes ``url`` as a link: HTTP or HTTPS, a host, and no character that needs
    percent-encoding.

    ``to_core_image_content`` is the harness's own check. It does not require a host, so ``https:cat.png``
    passes it.
    """
    try:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            return False
        to_core_image_content(url)
    except ValueError:
        return False
    return True
