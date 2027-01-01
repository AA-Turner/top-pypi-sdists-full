"""Errors raised while recovering a dropped provider connection."""

from rasa.shared.exceptions import ConnectionException


class ReconnectAttemptsExhausted(ConnectionException):
    """Every reconnect attempt failed with a retryable error.

    The last attempt's error is chained as ``__cause__``.
    """
