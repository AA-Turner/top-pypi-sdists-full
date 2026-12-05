"""Experimental file uploads for messages to deployment-backed agents."""

from collections.abc import AsyncIterator
from pathlib import Path

from mistralai.vibe.harness.app_server import session as harness_session
from mistralai.vibe_agents.sdk.authoring.agent import Agent
from mistralai.vibe_agents.sdk.authoring.errors import public_errors
from mistralai.vibe_agents.sdk.transport import remote


@public_errors
async def upload_file(
    agent: Agent,
    source: str | Path | bytes | AsyncIterator[bytes],
    *,
    name: str | None = None,
    media_type: str | None = None,
) -> harness_session.ResourceLinkContentBlock:
    """Upload a file for a message to a deployed agent's sessions.

    Works before any session exists. Returns an ``upload://agents/<id>`` resource link
    to put in a message. The upload belongs to the caller until an accepted message
    attaches it to a session; a link no message sends expires after 24 hours.
    The link includes its URI, name, MIME type and size.

    A path or an async iterator is read in full before the upload starts, so a retry
    sends the same bytes even if the source file changes.

    Only a deployed agent's sessions take these links. A session in your own process
    refuses them: use its Session client's upload_file() to stage a file or embed its
    content. Staging applies the same type, size and text rules.

    The upload authenticates like the agent's other API calls. No storage credential
    reaches your process.

    Args:
        agent: A deployed agent, such as one returned by ``Agent.load_from``.
        source: A path, bytes or an async iterator of bytes, of 1 byte to 100 MiB.
        name: The file name shown in the resource link. Defaults to the path's file name;
            required for bytes and iterators.
        media_type: The declared media type. Defaults to detection from the name's extension,
            then the content (UTF-8 text is ``text/plain``).

    Raises:
        TypeError: ``agent`` is not an ``agents.Agent``.
        UnsupportedSessionProcedureError: The agent has no deployment, raised before
            reading ``source``; or file uploads are not enabled for the workspace.
        SdkError: The file is empty, over 100 MiB, of a type the control plane refuses,
            or text that is not UTF-8; or the client encrypts sessions (experimental), whose files
            would be stored in clear. It is a ``ValueError``.
        FileUploadError: The Agents API or storage failed the upload after retries,
            or the content scan refused it.
    """

    if not isinstance(agent, Agent):
        raise TypeError("upload_file() takes an agents.Agent as its first argument")
    deployment = agent._bundle.remote_deployment
    if deployment is None:
        raise harness_session.UnsupportedSessionProcedureError(
            method="experimental.upload_file",
            backend="local",
            reason=(
                "only a deployed Agent, from Agent.load_from(), uploads without a session; "
                "upload to a local session with session_protocol.attach(session).upload_file()"
            ),
        )
    return await remote.upload_file(deployment, source, name=name, media_type=media_type)
