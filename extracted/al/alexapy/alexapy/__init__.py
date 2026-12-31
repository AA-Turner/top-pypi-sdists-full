"""Python Package for controlling Alexa devices (echo dot, etc) programmatically.

SPDX-License-Identifier: Apache-2.0

For more details about this api, please refer to the documentation at
https://gitlab.com/keatontaylor/alexapy
"""

import logging
from importlib.metadata import PackageNotFoundError
from importlib.metadata import metadata as load_metadata

from .activity import (
    activity_rejection_reason,
    is_meaningful_activity,
    is_voice_activity,
)
from .alexaapi import AlexaAPI, HistoryContinuation, HistoryPage
from .alexahttp2 import HTTP2EchoClient
from .alexalogin import AlexaLogin
from .alexaproxy import AlexaProxy
from .alexawebsocket import WebsocketEchoClient
from .errors import (
    AlexapyConnectionError,
    AlexapyLoginCloseRequested,
    AlexapyLoginError,
    AlexapyPyotpInvalidKey,
)
from .helpers import hide_email, hide_serial, obfuscate
from .secureauth import (
    AuthTerminalError,
    AuthTransientError,
    DeviceCredentials,
    EnrollmentError,
    EnrollmentFlow,
    TokenManager,
)


def _repository_url(urls: list[str]) -> str | None:
    """Find the repository among the distribution's Project-URL entries."""
    for entry in urls:
        label, _, url = entry.partition(",")
        if label.strip().casefold() == "repository" and url.strip():
            return url.strip()
    return None


try:
    metadata = load_metadata(__name__)
except PackageNotFoundError:  # pragma: no cover
    logging.getLogger(__name__).debug("No installed metadata for %s", __name__)
else:
    __uri__ = _repository_url(metadata.get_all("Project-URL") or [])
    __title__ = metadata["Name"]
    __summary__ = metadata.get("Summary")
    __license__ = metadata.get("License-Expression") or metadata.get("License")
    __version__ = metadata["Version"]
    __author__ = metadata.get("Author")
    __maintainer__ = metadata.get("Maintainer")
    __contact__ = __maintainer__

__all__ = [
    "AlexaAPI",
    "AlexaLogin",
    "AlexaProxy",
    "AlexapyConnectionError",
    "AlexapyLoginCloseRequested",
    "AlexapyLoginError",
    "AlexapyPyotpInvalidKey",
    "AuthTerminalError",
    "AuthTransientError",
    "DeviceCredentials",
    "EnrollmentError",
    "EnrollmentFlow",
    "HTTP2EchoClient",
    "HistoryContinuation",
    "HistoryPage",
    "TokenManager",
    "WebsocketEchoClient",
    "activity_rejection_reason",
    "hide_email",
    "hide_serial",
    "is_meaningful_activity",
    "is_voice_activity",
    "obfuscate",
]
