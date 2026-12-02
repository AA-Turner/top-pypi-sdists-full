from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.receive_email_marketing_managed_ses_events_json_body import ReceiveEmailMarketingManagedSesEventsJsonBody
from ...models.receive_email_marketing_managed_ses_events_response_200 import (
    ReceiveEmailMarketingManagedSesEventsResponse200,
)
from ...types import Response


def _get_kwargs(
    *,
    body: ReceiveEmailMarketingManagedSesEventsJsonBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/webhooks/email-marketing/ses-managed",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | ReceiveEmailMarketingManagedSesEventsResponse200 | None:
    if response.status_code == 200:
        response_200 = ReceiveEmailMarketingManagedSesEventsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = cast(Any, None)
        return response_400

    if response.status_code == 401:
        response_401 = cast(Any, None)
        return response_401

    if response.status_code == 403:
        response_403 = cast(Any, None)
        return response_403

    if response.status_code == 502:
        response_502 = cast(Any, None)
        return response_502

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | ReceiveEmailMarketingManagedSesEventsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveEmailMarketingManagedSesEventsJsonBody,
) -> Response[Any | ReceiveEmailMarketingManagedSesEventsResponse200]:
    """Amazon SNS events of the managed SES (EU) delivery account.

     **Unauthenticated by design**: the Amazon SNS message signature is the authentication
    (SignatureVersion 2, SHA256withRSA, only; version 1 (SHA1) is refused with `401`; verified over the
    canonical string against the signing certificate, which is fetched only from an
    `https://sns.<region>.amazonaws.com/*.pem` URL). `401` when it does not verify, `403` when the
    `TopicArn` is not the platform's own events topic (a subscription confirmation is followed only for
    that topic). A `Notification` carries the SES event of one managed send; the org and recipient come
    from the signed `zinn_fb` message tag, never from the address, and a permanent bounce or a complaint
    suppresses the address in that org at once. Redelivery or replay of the same SNS message is a no-op
    (keyed by the SNS `MessageId`).

    Args:
        body (ReceiveEmailMarketingManagedSesEventsJsonBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ReceiveEmailMarketingManagedSesEventsResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveEmailMarketingManagedSesEventsJsonBody,
) -> Any | ReceiveEmailMarketingManagedSesEventsResponse200 | None:
    """Amazon SNS events of the managed SES (EU) delivery account.

     **Unauthenticated by design**: the Amazon SNS message signature is the authentication
    (SignatureVersion 2, SHA256withRSA, only; version 1 (SHA1) is refused with `401`; verified over the
    canonical string against the signing certificate, which is fetched only from an
    `https://sns.<region>.amazonaws.com/*.pem` URL). `401` when it does not verify, `403` when the
    `TopicArn` is not the platform's own events topic (a subscription confirmation is followed only for
    that topic). A `Notification` carries the SES event of one managed send; the org and recipient come
    from the signed `zinn_fb` message tag, never from the address, and a permanent bounce or a complaint
    suppresses the address in that org at once. Redelivery or replay of the same SNS message is a no-op
    (keyed by the SNS `MessageId`).

    Args:
        body (ReceiveEmailMarketingManagedSesEventsJsonBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ReceiveEmailMarketingManagedSesEventsResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveEmailMarketingManagedSesEventsJsonBody,
) -> Response[Any | ReceiveEmailMarketingManagedSesEventsResponse200]:
    """Amazon SNS events of the managed SES (EU) delivery account.

     **Unauthenticated by design**: the Amazon SNS message signature is the authentication
    (SignatureVersion 2, SHA256withRSA, only; version 1 (SHA1) is refused with `401`; verified over the
    canonical string against the signing certificate, which is fetched only from an
    `https://sns.<region>.amazonaws.com/*.pem` URL). `401` when it does not verify, `403` when the
    `TopicArn` is not the platform's own events topic (a subscription confirmation is followed only for
    that topic). A `Notification` carries the SES event of one managed send; the org and recipient come
    from the signed `zinn_fb` message tag, never from the address, and a permanent bounce or a complaint
    suppresses the address in that org at once. Redelivery or replay of the same SNS message is a no-op
    (keyed by the SNS `MessageId`).

    Args:
        body (ReceiveEmailMarketingManagedSesEventsJsonBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ReceiveEmailMarketingManagedSesEventsResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveEmailMarketingManagedSesEventsJsonBody,
) -> Any | ReceiveEmailMarketingManagedSesEventsResponse200 | None:
    """Amazon SNS events of the managed SES (EU) delivery account.

     **Unauthenticated by design**: the Amazon SNS message signature is the authentication
    (SignatureVersion 2, SHA256withRSA, only; version 1 (SHA1) is refused with `401`; verified over the
    canonical string against the signing certificate, which is fetched only from an
    `https://sns.<region>.amazonaws.com/*.pem` URL). `401` when it does not verify, `403` when the
    `TopicArn` is not the platform's own events topic (a subscription confirmation is followed only for
    that topic). A `Notification` carries the SES event of one managed send; the org and recipient come
    from the signed `zinn_fb` message tag, never from the address, and a permanent bounce or a complaint
    suppresses the address in that org at once. Redelivery or replay of the same SNS message is a no-op
    (keyed by the SNS `MessageId`).

    Args:
        body (ReceiveEmailMarketingManagedSesEventsJsonBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ReceiveEmailMarketingManagedSesEventsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
