from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.receive_app_sumo_licensing_event_body import ReceiveAppSumoLicensingEventBody
from ...models.receive_app_sumo_licensing_event_response_200 import ReceiveAppSumoLicensingEventResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: ReceiveAppSumoLicensingEventBody,
    x_appsumo_timestamp: str,
    x_appsumo_signature: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Appsumo-Timestamp"] = str(x_appsumo_timestamp)

    headers["X-Appsumo-Signature"] = str(x_appsumo_signature)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/webhooks/appsumo",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | ReceiveAppSumoLicensingEventResponse200 | None:
    if response.status_code == 200:
        response_200 = ReceiveAppSumoLicensingEventResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = cast(Any, None)
        return response_400

    if response.status_code == 401:
        response_401 = cast(Any, None)
        return response_401

    if response.status_code == 503:
        response_503 = cast(Any, None)
        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | ReceiveAppSumoLicensingEventResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveAppSumoLicensingEventBody,
    x_appsumo_timestamp: str,
    x_appsumo_signature: str,
) -> Response[Any | ReceiveAppSumoLicensingEventResponse200]:
    """Apply an AppSumo Licensing event (purchase, activate, upgrade, downgrade, deactivate).

     **Unauthenticated by design**: AppSumo signs every event, and the signature is the authentication.
    `X-Appsumo-Signature` is the lowercase hex HMAC-SHA256 of `X-Appsumo-Timestamp` + the raw body under
    our partner private key; a bad signature, a timestamp more than five minutes from our clock, or no
    key configured is `401`. Events are ordered per licence key by `(created_at, rank)`; an older event
    is answered `success` and changes nothing. `activate` issues one Freemius lifetime licence for the
    tier (idempotent on redelivery); `deactivate` cancels it; an upgrade or downgrade with a new key
    moves the buyer to the new tier and cancels the old licence. `503` when the licence store cannot be
    reached, so AppSumo re-sends.

    Args:
        x_appsumo_timestamp (str):
        x_appsumo_signature (str):
        body (ReceiveAppSumoLicensingEventBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ReceiveAppSumoLicensingEventResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        x_appsumo_timestamp=x_appsumo_timestamp,
        x_appsumo_signature=x_appsumo_signature,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveAppSumoLicensingEventBody,
    x_appsumo_timestamp: str,
    x_appsumo_signature: str,
) -> Any | ReceiveAppSumoLicensingEventResponse200 | None:
    """Apply an AppSumo Licensing event (purchase, activate, upgrade, downgrade, deactivate).

     **Unauthenticated by design**: AppSumo signs every event, and the signature is the authentication.
    `X-Appsumo-Signature` is the lowercase hex HMAC-SHA256 of `X-Appsumo-Timestamp` + the raw body under
    our partner private key; a bad signature, a timestamp more than five minutes from our clock, or no
    key configured is `401`. Events are ordered per licence key by `(created_at, rank)`; an older event
    is answered `success` and changes nothing. `activate` issues one Freemius lifetime licence for the
    tier (idempotent on redelivery); `deactivate` cancels it; an upgrade or downgrade with a new key
    moves the buyer to the new tier and cancels the old licence. `503` when the licence store cannot be
    reached, so AppSumo re-sends.

    Args:
        x_appsumo_timestamp (str):
        x_appsumo_signature (str):
        body (ReceiveAppSumoLicensingEventBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ReceiveAppSumoLicensingEventResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
        x_appsumo_timestamp=x_appsumo_timestamp,
        x_appsumo_signature=x_appsumo_signature,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveAppSumoLicensingEventBody,
    x_appsumo_timestamp: str,
    x_appsumo_signature: str,
) -> Response[Any | ReceiveAppSumoLicensingEventResponse200]:
    """Apply an AppSumo Licensing event (purchase, activate, upgrade, downgrade, deactivate).

     **Unauthenticated by design**: AppSumo signs every event, and the signature is the authentication.
    `X-Appsumo-Signature` is the lowercase hex HMAC-SHA256 of `X-Appsumo-Timestamp` + the raw body under
    our partner private key; a bad signature, a timestamp more than five minutes from our clock, or no
    key configured is `401`. Events are ordered per licence key by `(created_at, rank)`; an older event
    is answered `success` and changes nothing. `activate` issues one Freemius lifetime licence for the
    tier (idempotent on redelivery); `deactivate` cancels it; an upgrade or downgrade with a new key
    moves the buyer to the new tier and cancels the old licence. `503` when the licence store cannot be
    reached, so AppSumo re-sends.

    Args:
        x_appsumo_timestamp (str):
        x_appsumo_signature (str):
        body (ReceiveAppSumoLicensingEventBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ReceiveAppSumoLicensingEventResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        x_appsumo_timestamp=x_appsumo_timestamp,
        x_appsumo_signature=x_appsumo_signature,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveAppSumoLicensingEventBody,
    x_appsumo_timestamp: str,
    x_appsumo_signature: str,
) -> Any | ReceiveAppSumoLicensingEventResponse200 | None:
    """Apply an AppSumo Licensing event (purchase, activate, upgrade, downgrade, deactivate).

     **Unauthenticated by design**: AppSumo signs every event, and the signature is the authentication.
    `X-Appsumo-Signature` is the lowercase hex HMAC-SHA256 of `X-Appsumo-Timestamp` + the raw body under
    our partner private key; a bad signature, a timestamp more than five minutes from our clock, or no
    key configured is `401`. Events are ordered per licence key by `(created_at, rank)`; an older event
    is answered `success` and changes nothing. `activate` issues one Freemius lifetime licence for the
    tier (idempotent on redelivery); `deactivate` cancels it; an upgrade or downgrade with a new key
    moves the buyer to the new tier and cancels the old licence. `503` when the licence store cannot be
    reached, so AppSumo re-sends.

    Args:
        x_appsumo_timestamp (str):
        x_appsumo_signature (str):
        body (ReceiveAppSumoLicensingEventBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ReceiveAppSumoLicensingEventResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            x_appsumo_timestamp=x_appsumo_timestamp,
            x_appsumo_signature=x_appsumo_signature,
        )
    ).parsed
