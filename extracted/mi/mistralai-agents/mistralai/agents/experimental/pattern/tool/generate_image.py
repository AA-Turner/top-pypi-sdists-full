"""A tool that generates an image with Mistral's image_generation connector."""

from pydantic import BaseModel, ConfigDict, Field

from mistralai.vibe.harness.app_server.session.models.content import ImageContentBlock
from mistralai.vibe_agents.sdk.authoring.contracts import _mark_acts_for_user
from mistralai.vibe_agents.sdk.authoring.tool import tool

from ._image_generation import _call_image_tool

__all__ = ["GenerateImageArgs", "generate_image"]


class GenerateImageArgs(BaseModel):
    """The arguments the model gives the image generation."""

    model_config = ConfigDict(extra="forbid")

    prompt: str = Field(min_length=1, description="Description of the image to generate.")


@tool(
    name="generate_image",
    description=(
        "Generate an image from a text prompt. Returns the URL of the image. You cannot see the image: do not "
        "describe its content. The URL is signed and expires."
    ),
    input_schema=GenerateImageArgs,
    model_access="direct",
)
async def generate_image(args: GenerateImageArgs) -> ImageContentBlock:
    """Experimental: generate an image from a prompt with Mistral's ``image_generation`` connector.

    Give it to the agent in ``tools=``: ``agents.Agent(tools=[experimental.pattern.tool.generate_image])``.
    It returns one ``ImageContentBlock`` with the signed URL of the image. The model reads the URL, not the
    image. The URL expires, so download the image before it does. In your process, the tool uses
    ``MISTRAL_API_KEY`` or ``MISTRAL_CLIENT_API_KEY``; on a deployed agent, it acts as the session user. A
    missing key, a refused call, a connector error or a response without a valid URL raises
    ``agents.ToolError``.

    Args:
        args: The model's arguments: ``prompt``, the description of the image.
    """
    return await _call_image_tool("generate_image", {"prompt": args.prompt}, alt_text=args.prompt)


_mark_acts_for_user(generate_image)
