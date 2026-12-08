from typing import Tuple

from ...functions import udf_exception as udf_exceptions
from ..invoke_response import FormattedError, StatusCode


def classify_exception(e: Exception) -> Tuple[str, Exception]:
    """
    Map an exception raised by the user function to
    ``(StatusCode, reported_exception)``.

    Shared by the classic (``@udf.function()``) and streaming paths so both
    report the same Fabric status for the same failure. Invalid or missing
    request input is reported as ``BadRequest`` by each path's input
    validation step, not here. Exceptions that are not
    ``UserDataFunctionError`` are wrapped in ``UserDataFunctionInternalError``
    so arbitrary exception internals are not surfaced as the error code.
    """
    if not isinstance(e, udf_exceptions.UserDataFunctionError):
        return StatusCode.FAILED, udf_exceptions.UserDataFunctionInternalError(
            properties={
                "error_type": type(e).__name__,
                "error_message": getattr(e, "message", str(e)),
            }
        )
    if type(e) is udf_exceptions.UserDataFunctionTimeoutError:
        return StatusCode.TIMEOUT, e
    if type(e) is udf_exceptions.UserDataFunctionResponseTooLargeError:
        return StatusCode.RESPONSE_TOO_LARGE, e
    if isinstance(e, udf_exceptions.UserThrownError):
        return StatusCode.BAD_REQUEST, e
    return StatusCode.FAILED, e


def to_formatted_error(e: Exception) -> FormattedError:
    return FormattedError(
        getattr(e, "error_code", type(e).__name__),
        getattr(e, "message", str(e)),
        getattr(e, "properties", {}),
    )
