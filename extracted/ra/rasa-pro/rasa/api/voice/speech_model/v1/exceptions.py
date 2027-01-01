"""Exceptions raised by v1 speech model providers."""

from rasa.shared.exceptions import ConnectionException, InvalidConfigException


class SpeechModelConfigException(InvalidConfigException):
    """Raised when a speech model configuration is invalid."""


class SpeechModelConnectionException(ConnectionException):
    """Raised when a speech model provider connection fails."""


__all__ = ["SpeechModelConfigException", "SpeechModelConnectionException"]
