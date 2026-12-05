"""A tool that edits an image with Mistral's image_generation connector."""

from pydantic import BaseModel, ConfigDict, Field

from mistralai.vibe.harness.app_server.session.models.content import ImageContentBlock
from mistralai.vibe_agents.sdk.authoring.contracts import _mark_acts_for_user
from mistralai.vibe_agents.sdk.authoring.tool import tool

from ._image_generation import _call_image_tool

__all__ = ["EditImageArgs", "edit_image"]


class EditImageArgs(BaseModel):
    """The arguments the model gives the image edit."""

    model_config = ConfigDict(extra="forbid")

    prompt: str = Field(min_length=1, description="Description of the change to make to the image.")
    image_url: str = Field(min_length=1, description="URL of the image to edit, such as one generate_image returned.")


@tool(
    name="edit_image",
    description=(
        "Edit an image from a text prompt and the URL of the image. Returns the URL of the new image. You cannot "
        "see the image: do not describe its content. The URL is signed and expires."
    ),
    input_schema=EditImageArgs,
    model_access="direct",
)
async def edit_image(args: EditImageArgs) -> ImageContentBlock:
    """Experimental: edit an image from its URL and a prompt with Mistral's ``image_generation`` connector.

    Give it to the agent in ``tools=``: ``agents.Agent(tools=[experimental.pattern.tool.edit_image])``. It
    returns one ``ImageContentBlock`` with the signed URL of the new image. The model reads the URL, not the
    image. The URL expires, so download the image before it does. In your process, the tool uses
    ``MISTRAL_API_KEY`` or ``MISTRAL_CLIENT_API_KEY``; on a deployed agent, it acts as the session user. A
    missing key, a refused call, a connector error (for example, an image it cannot read) or a response
    without a valid URL raises ``agents.ToolError``.

    Args:
        args: The model's arguments: ``prompt``, the change to make, and ``image_url``, the image to edit.
    """
    return await _call_image_tool("edit_image", {"prompt": args.prompt, "image_url": args.image_url})


_mark_acts_for_user(edit_image)
