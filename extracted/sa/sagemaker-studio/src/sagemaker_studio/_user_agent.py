"""User-Agent tagging for the AWS clients the SDK builds to run SQL queries.

Those clients carry ``sagemaker_unified_studio_python_sdk`` in their User-Agent header, so the
services (and CloudTrail's ``userAgent`` field) can tell SageMaker Unified Studio traffic apart
from any other boto3 caller. The prefix matches the connection magic's
``sagemaker_unified_studio_connection_magic``, so one ``LIKE '%sagemaker_unified_studio%'``
filter covers both.
"""

from typing import TypeVar

USER_AGENT = "sagemaker_unified_studio_python_sdk"

_Client = TypeVar("_Client")


def tag_client(client: _Client) -> _Client:
    """Add the SDK's token to ``client``'s User-Agent and return the client.

    Set on the built client rather than passed as a creation-time ``Config``: any ``Config``
    pins ``connect_timeout`` to botocore's 60s default, overriding the shorter connect timeout
    of an ``AWS_DEFAULTS_MODE`` the caller opted into. botocore reads the value per request.
    A client without a botocore config is returned untouched.
    """
    config = getattr(getattr(client, "meta", None), "config", None)
    if config is not None:
        extra = config.user_agent_extra
        config.user_agent_extra = f"{extra} {USER_AGENT}" if extra else USER_AGENT
    return client
