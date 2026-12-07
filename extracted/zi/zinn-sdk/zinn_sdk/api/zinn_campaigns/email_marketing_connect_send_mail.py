from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_app_mail import EmailMarketingAppMail
from ...models.email_marketing_connect_send_mail_body import EmailMarketingConnectSendMailBody
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: EmailMarketingConnectSendMailBody,
    idempotency_key: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/email-marketing/connect/mail",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | EmailMarketingAppMail | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingAppMail.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = EmailMarketingAppMail.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = Error.from_dict(response.json())

        return response_402

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 410:
        response_410 = cast(Any, None)
        return response_410

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | EmailMarketingAppMail | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingConnectSendMailBody,
    idempotency_key: str | Unset = UNSET,
) -> Response[Any | EmailMarketingAppMail | Error]:
    """Send one e-mail for your own app (a password reset, a receipt) through your sending connection.

     Authenticate with `Authorization: Bearer zcs_...` (the connected website's secret). Idempotent on
    `Idempotency-Key` (or `idempotency_key`): the same key again returns the first answer and never
    sends twice. The message leaves through the org's newest verified sending connection (Zinn® sending,
    your own SMTP server or an e-mail API), or the one `sender_id` names. Managed delivery is not
    offered for app e-mail: a request naming a managed connection, or from an org whose only verified
    connection is managed, is refused with `409` `refusal.campaigns.appMailManaged` and nothing is sent.
    An unsubscribed, bounced or complained address is never sent to (`status: suppressed`). An account
    with an overdue payment sends nothing (`402`) and starts again on its own once it is paid. Rate-
    limited per website (20,000 an hour).

    Args:
        idempotency_key (str | Unset):
        body (EmailMarketingConnectSendMailBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | EmailMarketingAppMail | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingConnectSendMailBody,
    idempotency_key: str | Unset = UNSET,
) -> Any | EmailMarketingAppMail | Error | None:
    """Send one e-mail for your own app (a password reset, a receipt) through your sending connection.

     Authenticate with `Authorization: Bearer zcs_...` (the connected website's secret). Idempotent on
    `Idempotency-Key` (or `idempotency_key`): the same key again returns the first answer and never
    sends twice. The message leaves through the org's newest verified sending connection (Zinn® sending,
    your own SMTP server or an e-mail API), or the one `sender_id` names. Managed delivery is not
    offered for app e-mail: a request naming a managed connection, or from an org whose only verified
    connection is managed, is refused with `409` `refusal.campaigns.appMailManaged` and nothing is sent.
    An unsubscribed, bounced or complained address is never sent to (`status: suppressed`). An account
    with an overdue payment sends nothing (`402`) and starts again on its own once it is paid. Rate-
    limited per website (20,000 an hour).

    Args:
        idempotency_key (str | Unset):
        body (EmailMarketingConnectSendMailBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | EmailMarketingAppMail | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingConnectSendMailBody,
    idempotency_key: str | Unset = UNSET,
) -> Response[Any | EmailMarketingAppMail | Error]:
    """Send one e-mail for your own app (a password reset, a receipt) through your sending connection.

     Authenticate with `Authorization: Bearer zcs_...` (the connected website's secret). Idempotent on
    `Idempotency-Key` (or `idempotency_key`): the same key again returns the first answer and never
    sends twice. The message leaves through the org's newest verified sending connection (Zinn® sending,
    your own SMTP server or an e-mail API), or the one `sender_id` names. Managed delivery is not
    offered for app e-mail: a request naming a managed connection, or from an org whose only verified
    connection is managed, is refused with `409` `refusal.campaigns.appMailManaged` and nothing is sent.
    An unsubscribed, bounced or complained address is never sent to (`status: suppressed`). An account
    with an overdue payment sends nothing (`402`) and starts again on its own once it is paid. Rate-
    limited per website (20,000 an hour).

    Args:
        idempotency_key (str | Unset):
        body (EmailMarketingConnectSendMailBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | EmailMarketingAppMail | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingConnectSendMailBody,
    idempotency_key: str | Unset = UNSET,
) -> Any | EmailMarketingAppMail | Error | None:
    """Send one e-mail for your own app (a password reset, a receipt) through your sending connection.

     Authenticate with `Authorization: Bearer zcs_...` (the connected website's secret). Idempotent on
    `Idempotency-Key` (or `idempotency_key`): the same key again returns the first answer and never
    sends twice. The message leaves through the org's newest verified sending connection (Zinn® sending,
    your own SMTP server or an e-mail API), or the one `sender_id` names. Managed delivery is not
    offered for app e-mail: a request naming a managed connection, or from an org whose only verified
    connection is managed, is refused with `409` `refusal.campaigns.appMailManaged` and nothing is sent.
    An unsubscribed, bounced or complained address is never sent to (`status: suppressed`). An account
    with an overdue payment sends nothing (`402`) and starts again on its own once it is paid. Rate-
    limited per website (20,000 an hour).

    Args:
        idempotency_key (str | Unset):
        body (EmailMarketingConnectSendMailBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | EmailMarketingAppMail | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
