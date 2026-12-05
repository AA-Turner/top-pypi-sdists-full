"""Custom exception hierarchy for the tracebloc SDK.

All SDK errors inherit from :class:`TraceblocError` so callers can catch
everything raised by the SDK with a single ``except TraceblocError``
clause.

:class:`FrameworkNotInstalledError` also inherits :class:`ImportError`
so existing ``except ImportError`` handlers keep working unchanged.
"""

import logging
import sys
from types import TracebackType

from .console.logger import say


class TraceblocError(Exception):
    """Base exception for all tracebloc SDK errors."""


class FrameworkNotInstalledError(TraceblocError, ImportError):
    """Raised when a required ML framework is missing.

    The message always includes the exact ``pip install`` command to
    install the matching extra.
    """


class AuthenticationError(TraceblocError):
    """Raised when login fails or a token is rejected by the API."""


class TwoFactorRequiredError(AuthenticationError):
    """Raised when sign-in needs a two-factor code and no code was given or
    could be asked for. ``detail`` is the platform's own explanation."""

    def __init__(self, message: str, detail: str | None = None):
        self.detail = detail
        super().__init__(message)


class TwoFactorLockedError(AuthenticationError):
    """Raised when too many two-factor codes were tried and sign-in is paused.
    ``retry_after`` is the seconds until a code is taken again, when known."""

    def __init__(self, message: str, retry_after: int | None = None):
        self.retry_after = retry_after
        super().__init__(message)


class APIError(TraceblocError):
    """Raised on a non-2xx response from the tracebloc HTTP API.

    ``code`` is the platform's stable name for the refusal, or ``None`` when
    the response names none.
    """

    def __init__(self, status_code: int, message: str, code: str | None = None):
        self.status_code = status_code
        self.message = message
        self.code = code
        super().__init__(f"API error {status_code}: {message}")


class ModelValidationError(TraceblocError):
    """Raised when a model file fails one of the upload validation checks."""


class ModelRefusedError(ModelValidationError):
    """Raised when the platform refuses an uploaded model on its own checks.

    The message is the platform's, written for the person who uploaded. A
    refusal is an answer, not a fault, so it is shown without a traceback:
    IPython reads ``_render_traceback_``, and a script that does not catch it
    gets :func:`show_refusals_without_traceback`'s hook.
    """

    def _render_traceback_(self) -> list[str]:
        return str(self).splitlines()


def show_refusals_without_traceback() -> None:
    """Make an uncaught :class:`ModelRefusedError` print as its message alone.

    Replaces only Python's own default ``sys.excepthook``, never one someone
    else installed (IPython's included), and hands every other exception to it.
    """
    if sys.excepthook is not sys.__excepthook__:
        return
    default = sys.excepthook

    def hook(
        etype: type[BaseException], value: BaseException, tb: TracebackType | None
    ) -> None:
        if isinstance(value, ModelRefusedError):
            say(value, level=logging.ERROR, stderr=True)
        else:
            default(etype, value, tb)

    sys.excepthook = hook


class UnsupportedModelTypeError(ModelValidationError):
    """Raised when a model file's ``model_type`` is not one its task's training
    step handles. ``fix`` says what to declare instead, naming the values that
    are handled."""

    def __init__(self, message: str, fix: str):
        self.fix = fix
        super().__init__(message)


class DatasetLinkingError(TraceblocError):
    """Raised when linking a model to a dataset fails."""


class RawModeCheckError(DatasetLinkingError):
    """Raised when a model that brings its own data preparation
    (``DATA_PREPARATION = "model"``) does not fit the dataset it is linked to:
    a column it reads that the dataset lacks, a class the dataset does not have,
    a model fitted on an array, which names no columns, or (PyTorch) a
    preparation or output the platform cannot score."""


class UnsupportedPairError(TraceblocError, ValueError):
    """Raised when a ``(category, framework)`` pair is not one the SDK trains."""


class NotebookContextError(TraceblocError, ValueError):
    """Raised when a notebook render's context has an unknown key or a non-literal
    value, or ``TRACEBLOC_RENDER_CONTEXT`` is not a JSON object. A ``None`` or
    blank value is not an error: it counts as absent."""


class LifelinesWeightsError(TraceblocError, ValueError):
    """Raised when a downloaded lifelines weights file cannot be loaded into a
    fitter (``tracebloc.downloads.lifelines_weights.load_lifelines_model``): it is not a
    coefficients file of the version this SDK reads, or the model given is not a
    fitter of the file's estimator."""


class InferenceRefusedError(TraceblocError):
    """The platform refused to start an inference-only run
    (``User.run_inference``).

    ``message`` is the platform's reason as it wrote it, ``status_code`` the
    HTTP status, ``code`` the platform's stable name for the refusal, or
    ``None`` when the response names none.
    """

    def __init__(self, status_code: int, code: str | None, message: str):
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(message)
