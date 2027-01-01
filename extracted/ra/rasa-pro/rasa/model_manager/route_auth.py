"""The HTTP gate that puts a Sanic route behind the app's auth policy."""

from functools import wraps
from http import HTTPStatus
from inspect import isawaitable
from typing import Any, Callable, Optional, Sequence

import structlog
from sanic import response
from sanic.request import Request

from rasa.model_manager.auth import (
    MODEL_SERVICE_AUTH_POLICY_SLOT,
    AuthenticationError,
    AuthUnavailableError,
    bearer_token,
    policy_from_app,
)
from rasa.server import ErrorResponse

structlogger = structlog.get_logger()


def requires_studio_auth(
    extra_audiences: Sequence[str] = (),
) -> Callable[[Callable], Callable[..., Any]]:
    """Gate a route behind the app's resolved auth policy.

    keycloak-legacy mode passes REST through unauthenticated by design
    (Studio 1.x parity — spec SWI-1437).

    Place it above any capacity or disk gate, so unauthenticated requests never
    reach those gates and cannot observe 429/507 responses pre-auth. Place it
    below sanic-openapi decorators, which key their metadata by the function
    they receive.

    Args:
        extra_audiences: Access-token audiences that the route accepts besides
            the policy's own.
    """

    def decorator(f: Callable) -> Callable:
        @wraps(f)
        async def decorated(request: Request, *args: Any, **kwargs: Any) -> Any:
            rejection = await reject_unauthenticated_request(request, extra_audiences)
            if rejection is not None:
                return rejection

            result = f(request, *args, **kwargs)
            return await result if isawaitable(result) else result

        decorated.__requires_studio_auth__ = True  # type: ignore[attr-defined]
        return decorated

    return decorator


ErrorResponseFactory = Callable[[HTTPStatus, str, str], response.HTTPResponse]


def rasa_error_response(
    status: HTTPStatus, reason: str, message: str
) -> response.HTTPResponse:
    """Return an error in the shape of Rasa's HTTP API."""
    error = ErrorResponse(status, reason, message)
    return response.json(error.error_info, status=error.status)


async def reject_unauthenticated_request(
    request: Request,
    extra_audiences: Sequence[str] = (),
    error_response: ErrorResponseFactory = rasa_error_response,
    policy_slot: str = MODEL_SERVICE_AUTH_POLICY_SLOT,
) -> Optional[response.HTTPResponse]:
    """Return an auth error response, or None when the request may proceed.

    Args:
        request: The incoming request.
        extra_audiences: Access-token audiences that the route accepts besides
            the policy's own.
        error_response: Builds the 401 and 503 answers in the service's shape.
        policy_slot: The slot on `app.ctx` that holds the service's policy.
    """
    policy = policy_from_app(request.app, policy_slot)
    if policy is None:
        return error_response(
            HTTPStatus.SERVICE_UNAVAILABLE,
            "AuthNotConfigured",
            "Authentication is not configured for this service. Set "
            "STUDIO_AUTH_URL to Studio's URL (or KEYCLOAK_URL alone for the "
            "model service with Studio 1.x).",
        )

    if policy.rest_verifier is None:
        # open REST: mark anonymous so the attribute exists in every mode
        request.ctx.authenticated_user = None
        return None

    token = bearer_token(request.headers.get("authorization"))
    if token is None:
        _log_rejected_request(request, "MissingBearerToken")
        return _unauthenticated_response(error_response)

    try:
        user = await policy.verify_bearer_token(token, extra_audiences)
    except AuthenticationError as error:
        _log_rejected_request(request, type(error.__cause__ or error).__name__)
        return _unauthenticated_response(error_response)
    except AuthUnavailableError:
        return error_response(
            HTTPStatus.SERVICE_UNAVAILABLE,
            "AuthUnavailable",
            "Could not verify the token against Studio.",
        )

    request.ctx.authenticated_user = user
    return None


def _unauthenticated_response(
    error_response: ErrorResponseFactory,
) -> response.HTTPResponse:
    # Deliberately does not say WHY the token failed.
    rejection = error_response(
        HTTPStatus.UNAUTHORIZED, "NotAuthenticated", "User is not authenticated."
    )
    rejection.headers["WWW-Authenticate"] = 'Bearer error="invalid_token"'
    return rejection


def _log_rejected_request(request: Request, error_type: str) -> None:
    """Log a 401 by route and error type, so an issuer mismatch is visible."""
    structlogger.info(
        "studio_auth.token_rejected",
        route=request.route.name if request.route else None,
        error_type=error_type,
    )
