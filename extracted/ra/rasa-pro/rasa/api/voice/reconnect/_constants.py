"""Constants for recovering dropped provider connections."""

from http import HTTPStatus

# HTTP statuses worth retrying: every 5xx (the provider failed and may recover),
# plus 408 Request Timeout and 429 Too Many Requests, the only transient 4xx.
# Other 4xx (e.g. 401 bad API key, 400 bad parameters) fail the same way on
# every attempt, so they are not retried.
RETRYABLE_STATUSES = frozenset(
    {
        HTTPStatus.REQUEST_TIMEOUT,
        HTTPStatus.TOO_MANY_REQUESTS,
        *range(500, 600),
    }
)


# Why a provider connection is being replaced, set as ``rasa.voice.reconnect.cause``.
# ASR: the provider websocket closed abnormally mid-stream.
RECONNECT_CAUSE_CONNECTION_DROPPED = "connection_dropped"
# TTS: the socket was found closed before the next response.
RECONNECT_CAUSE_SOCKET_CLOSED = "socket_closed"
# TTS: the last response failed, so the socket is not trusted even if it still
# looks open.
RECONNECT_CAUSE_PREVIOUS_RESPONSE_FAILED = "previous_response_failed"
