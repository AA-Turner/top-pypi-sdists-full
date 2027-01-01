"""Public exceptions for Mantle TTS engines."""

import aiohttp

from rasa.shared.exceptions import ConnectionException, RasaException


class TTSError(RasaException):
    """Error raised when a TTS engine fails to synthesize speech."""


class TTSConfigError(RasaException):
    """Error raised when TTS configuration is invalid."""

    pass


# What a TTS engine call can raise when the provider connection fails. Engines
# raise TTSError for most problems, but a dead aiohttp transport or a failed
# connect can surface as the underlying client or connection error.
TTS_PROVIDER_FAILURES = (
    TTSError,
    ConnectionException,
    aiohttp.ClientError,
    OSError,
)
