"""Public exceptions for Mantle ASR engines."""

from rasa.shared.exceptions import RasaException


class ASRError(RasaException):
    """Error raised when an ASR engine fails to talk to its provider."""


class ASRConfigError(RasaException):
    """Error raised when ASR configuration is invalid."""

    pass
