from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.receive_app_sumo_uptime_licensing_event_body import ReceiveAppSumoUptimeLicensingEventBody
from ...models.receive_app_sumo_uptime_licensing_event_response_200 import ReceiveAppSumoUptimeLicensingEventResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: ReceiveAppSumoUptimeLicensingEventBody,
    x_appsumo_timestamp: str,
    x_appsumo_signature: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Appsumo-Timestamp"] = str(x_appsumo_timestamp)

    headers["X-Appsumo-Signature"] = str(x_appsumo_signature)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/webhooks/appsumo/uptime",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | ReceiveAppSumoUptimeLicensingEventResponse200 | None:
    if response.status_code == 200:
        response_200 = ReceiveAppSumoUptimeLicensingEventResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = cast(Any, None)
        return response_400

    if response.status_code == 401:
        response_401 = cast(Any, None)
        return response_401

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | ReceiveAppSumoUptimeLicensingEventResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveAppSumoUptimeLicensingEventBody,
    x_appsumo_timestamp: str,
    x_appsumo_signature: str,
) -> Response[Any | ReceiveAppSumoUptimeLicensingEventResponse200]:
    """Apply an AppSumo Licensing event for the Zinn® Uptime lifetime deal.

     **Unauthenticated by design**, the same contract as `/v1/webhooks/appsumo` under the Zinn® Uptime
    listing's own partner private key: `X-Appsumo-Signature` is the lowercase hex HMAC-SHA256 of
    `X-Appsumo-Timestamp` + the raw body; a bad signature, a timestamp more than five minutes from our
    clock, or no key configured is `401`. Events are ordered per licence key; an older event is answered
    `success` and changes nothing. `activate` marks the key active (and grants the lifetime Uptime plan
    when it is already claimed into an organisation); an upgrade or downgrade with a new key moves the
    claim and the tier to the new key; `deactivate` ends the lifetime plan and keeps the organisation.

    Args:
        x_appsumo_timestamp (str):
        x_appsumo_signature (str):
        body (ReceiveAppSumoUptimeLicensingEventBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ReceiveAppSumoUptimeLicensingEventResponse200]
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
    body: ReceiveAppSumoUptimeLicensingEventBody,
    x_appsumo_timestamp: str,
    x_appsumo_signature: str,
) -> Any | ReceiveAppSumoUptimeLicensingEventResponse200 | None:
    """Apply an AppSumo Licensing event for the Zinn® Uptime lifetime deal.

     **Unauthenticated by design**, the same contract as `/v1/webhooks/appsumo` under the Zinn® Uptime
    listing's own partner private key: `X-Appsumo-Signature` is the lowercase hex HMAC-SHA256 of
    `X-Appsumo-Timestamp` + the raw body; a bad signature, a timestamp more than five minutes from our
    clock, or no key configured is `401`. Events are ordered per licence key; an older event is answered
    `success` and changes nothing. `activate` marks the key active (and grants the lifetime Uptime plan
    when it is already claimed into an organisation); an upgrade or downgrade with a new key moves the
    claim and the tier to the new key; `deactivate` ends the lifetime plan and keeps the organisation.

    Args:
        x_appsumo_timestamp (str):
        x_appsumo_signature (str):
        body (ReceiveAppSumoUptimeLicensingEventBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ReceiveAppSumoUptimeLicensingEventResponse200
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
    body: ReceiveAppSumoUptimeLicensingEventBody,
    x_appsumo_timestamp: str,
    x_appsumo_signature: str,
) -> Response[Any | ReceiveAppSumoUptimeLicensingEventResponse200]:
    """Apply an AppSumo Licensing event for the Zinn® Uptime lifetime deal.

     **Unauthenticated by design**, the same contract as `/v1/webhooks/appsumo` under the Zinn® Uptime
    listing's own partner private key: `X-Appsumo-Signature` is the lowercase hex HMAC-SHA256 of
    `X-Appsumo-Timestamp` + the raw body; a bad signature, a timestamp more than five minutes from our
    clock, or no key configured is `401`. Events are ordered per licence key; an older event is answered
    `success` and changes nothing. `activate` marks the key active (and grants the lifetime Uptime plan
    when it is already claimed into an organisation); an upgrade or downgrade with a new key moves the
    claim and the tier to the new key; `deactivate` ends the lifetime plan and keeps the organisation.

    Args:
        x_appsumo_timestamp (str):
        x_appsumo_signature (str):
        body (ReceiveAppSumoUptimeLicensingEventBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ReceiveAppSumoUptimeLicensingEventResponse200]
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
    body: ReceiveAppSumoUptimeLicensingEventBody,
    x_appsumo_timestamp: str,
    x_appsumo_signature: str,
) -> Any | ReceiveAppSumoUptimeLicensingEventResponse200 | None:
    """Apply an AppSumo Licensing event for the Zinn® Uptime lifetime deal.

     **Unauthenticated by design**, the same contract as `/v1/webhooks/appsumo` under the Zinn® Uptime
    listing's own partner private key: `X-Appsumo-Signature` is the lowercase hex HMAC-SHA256 of
    `X-Appsumo-Timestamp` + the raw body; a bad signature, a timestamp more than five minutes from our
    clock, or no key configured is `401`. Events are ordered per licence key; an older event is answered
    `success` and changes nothing. `activate` marks the key active (and grants the lifetime Uptime plan
    when it is already claimed into an organisation); an upgrade or downgrade with a new key moves the
    claim and the tier to the new key; `deactivate` ends the lifetime plan and keeps the organisation.

    Args:
        x_appsumo_timestamp (str):
        x_appsumo_signature (str):
        body (ReceiveAppSumoUptimeLicensingEventBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ReceiveAppSumoUptimeLicensingEventResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            x_appsumo_timestamp=x_appsumo_timestamp,
            x_appsumo_signature=x_appsumo_signature,
        )
    ).parsed
