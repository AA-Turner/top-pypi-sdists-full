"""Recognize retryable image infrastructure failures, never task dependency errors."""

import re


class ImageInfrastructureError(RuntimeError):
    """Image preparation can resume after the build infrastructure recovers."""


_TRANSIENT = re.compile(
    rb"forwarding Ping: no such job|"
    rb"(?:rpc error: code = (?:Unavailable|Canceled)|failed to (?:build|solve)).*"
    rb"(?:connection|EOF|context deadline exceeded)|"
    rb"(?:connection reset by peer|use of closed network connection|"
    rb"Cannot connect to the Docker daemon|error reading (?:from server|server preface)|"
    rb"unexpected EOF|TLS handshake timeout|no space left on device)",
    re.IGNORECASE,
)


_PACKAGE_TRANSPORT = re.compile(
    rb"ReadTimeoutError|Cannot connect to proxy|Temporary failure in name resolution|"
    rb"Connection (?:reset|aborted).*remote|Wheel.*(?:read|download) timed out", re.I)


def package_transport(output):
    return bool(_PACKAGE_TRANSPORT.search(output))


def transient(output):
    return bool(_TRANSIENT.search(output))
