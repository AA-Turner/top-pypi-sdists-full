"""Request-scoped target for running Copilot evaluations on a Studio deployment."""

from __future__ import annotations

import re
from typing import Mapping, Optional

from pydantic import BaseModel, ConfigDict, SecretStr

from rasa.builder.constants import HEADER_DEPLOYMENT_ID
from rasa.builder.copilot.deployment import model_service_access_from_headers

# Model-service deployment ids are `<project id>-<commit>` or
# `<project id>-copilot-<commit>`; anything else is not one of ours.
_DEPLOYMENT_ID_PATTERN = re.compile(r"[A-Za-z0-9._-]{1,255}")


class RemoteEvalTarget(BaseModel):
    """The deployment an evaluation runs against, and the credential to reach it.

    ``authorization`` is a ``SecretStr`` so it never shows up in a repr, a log
    line or a trace of the run context that carries this object.
    """

    model_config = ConfigDict(frozen=True)

    deployment_id: str
    authorization: SecretStr


def remote_eval_target_from_headers(
    headers: Mapping[str, str],
) -> Optional[RemoteEvalTarget]:
    """Return the evaluation target Studio sent with a Copilot request, if any.

    Returns None, so ``evaluate_agent`` stays hidden, when the builder has no
    ``MODEL_SERVICE_URL``, either header is missing, or a value does not have
    the expected shape. A malformed value is dropped rather than rejected: the
    rest of the Copilot turn does not depend on it.

    Args:
        headers: The incoming request's headers.

    Returns:
        The target, or None when evaluations cannot run for this request.
    """
    model_service = model_service_access_from_headers(headers)
    if model_service is None:
        return None
    deployment_id = headers.get(HEADER_DEPLOYMENT_ID)
    if not deployment_id or not _DEPLOYMENT_ID_PATTERN.fullmatch(deployment_id):
        return None
    return RemoteEvalTarget(
        deployment_id=deployment_id, authorization=model_service.authorization
    )
