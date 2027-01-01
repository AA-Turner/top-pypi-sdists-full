"""Pure helpers for preparing Web IQ click and citation feedback."""

import json
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol, Sequence
from urllib.parse import quote


class FeedbackResponse(Protocol):
    instrumentationClickBase: str | None
    instrumentationCitationBase: str | None


class FeedbackResult(Protocol):
    url: str | None
    clickUrl: str | None
    instrumentationSuffix: str | None


class ClickKind(StrEnum):
    REDIRECT = "redirect"
    PING = "ping"
    UNTRACKED = "untracked"


class FeedbackErrorCode(StrEnum):
    MISSING_NAVIGATION_URL = "missing_navigation_url"
    MISSING_CITATION_BASE = "missing_citation_base"
    EMPTY_CITATION_RESULTS = "empty_citation_results"
    MISSING_INSTRUMENTATION_SUFFIX = "missing_instrumentation_suffix"
    MALFORMED_INSTRUMENTATION_SUFFIX = "malformed_instrumentation_suffix"
    INVALID_FEEDBACK_INPUT = "invalid_feedback_input"
    CONNECTION = "feedback_connection"
    TIMEOUT = "feedback_timeout"
    CANCELLED = "feedback_cancelled"
    HTTP = "feedback_http"
    NAVIGATION = "feedback_navigation"


class FeedbackError(ValueError):
    """Raised when feedback inputs cannot produce a valid URL."""

    def __init__(
        self, code: FeedbackErrorCode, message: str, status_code: int | None = None
    ) -> None:
        super().__init__(message)
        self.code = code
        self.status_code = status_code


class InvalidFeedbackInputError(FeedbackError):
    def __init__(
        self,
        message: str = "Invalid feedback input.",
        code: FeedbackErrorCode = FeedbackErrorCode.INVALID_FEEDBACK_INPUT,
    ) -> None:
        super().__init__(code, message)


class MissingInstrumentationError(FeedbackError):
    def __init__(self) -> None:
        super().__init__(
            FeedbackErrorCode.MISSING_CITATION_BASE, "Citation instrumentation is unavailable."
        )


class InvalidInstrumentationSuffixError(FeedbackError):
    def __init__(
        self, code: FeedbackErrorCode = FeedbackErrorCode.MALFORMED_INSTRUMENTATION_SUFFIX
    ) -> None:
        super().__init__(code, "Every cited result requires a valid instrumentation suffix.")


class FeedbackConnectionError(FeedbackError):
    def __init__(self) -> None:
        super().__init__(FeedbackErrorCode.CONNECTION, "Feedback request failed.")


class FeedbackTimeoutError(FeedbackError):
    def __init__(self) -> None:
        super().__init__(FeedbackErrorCode.TIMEOUT, "Feedback request timed out.")


class FeedbackCancelledError(FeedbackError):
    def __init__(self) -> None:
        super().__init__(FeedbackErrorCode.CANCELLED, "Feedback request was cancelled.")


class FeedbackHttpError(FeedbackError):
    def __init__(self, status_code: int) -> None:
        super().__init__(
            FeedbackErrorCode.HTTP,
            "Feedback endpoint returned an unsuccessful response.",
            status_code,
        )


class FeedbackNavigationError(FeedbackError):
    def __init__(self) -> None:
        super().__init__(FeedbackErrorCode.NAVIGATION, "Feedback navigation failed.")


@dataclass(frozen=True, slots=True)
class PreparedClick:
    kind: ClickKind
    navigation_url: str
    ping_url: str | None


def _present(value: str | None) -> bool:
    whitespace = "\t\n\v\f\r \u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000\ufeff"
    return value is not None and bool(value.strip(whitespace))


def build_click_ping_url(response: FeedbackResponse, result: FeedbackResult) -> str | None:
    if (
        _present(result.clickUrl)
        or not _present(response.instrumentationClickBase)
        or not _present(result.instrumentationSuffix)
    ):
        return None
    return f"{response.instrumentationClickBase}{result.instrumentationSuffix}"


def prepare_click(response: FeedbackResponse, result: FeedbackResult) -> PreparedClick:
    if _present(result.clickUrl):
        assert result.clickUrl is not None
        return PreparedClick(ClickKind.REDIRECT, result.clickUrl, None)
    if not _present(result.url):
        raise InvalidFeedbackInputError(
            "A non-empty url or clickUrl is required to prepare a click.",
            FeedbackErrorCode.MISSING_NAVIGATION_URL,
        )
    assert result.url is not None
    ping_url = build_click_ping_url(response, result)
    kind = ClickKind.PING if ping_url is not None else ClickKind.UNTRACKED
    return PreparedClick(kind, result.url, ping_url)


def build_citation_ping_url(response: FeedbackResponse, results: Sequence[FeedbackResult]) -> str:
    base = response.instrumentationCitationBase
    if not _present(base):
        raise MissingInstrumentationError()
    if not results:
        raise InvalidFeedbackInputError(
            "At least one cited result is required.",
            FeedbackErrorCode.EMPTY_CITATION_RESULTS,
        )

    payload: list[dict[str, str]] = []
    for result in results:
        suffix = result.instrumentationSuffix
        if not _present(suffix):
            raise InvalidInstrumentationSuffixError(
                FeedbackErrorCode.MISSING_INSTRUMENTATION_SUFFIX
            )
        assert suffix is not None
        app_namespace, separator, key = suffix.partition(",")
        if not separator or not _present(app_namespace) or not _present(key):
            raise InvalidInstrumentationSuffixError()
        payload.append(
            {"T": "CI.Info", "FID": "LLM", "Name": "citation", "AppNS": app_namespace, "K": key}
        )

    assert base is not None
    encoded = quote(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        safe="-._~",
        encoding="utf-8",
    )
    return base + encoded
