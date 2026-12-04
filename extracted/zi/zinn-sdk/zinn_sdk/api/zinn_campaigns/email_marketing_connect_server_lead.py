from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_connect_lead_result import EmailMarketingConnectLeadResult
from ...models.email_marketing_connect_server_lead_body import EmailMarketingConnectServerLeadBody
from ...models.email_marketing_connect_server_lead_x_zinn_source import EmailMarketingConnectServerLeadXZinnSource
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: EmailMarketingConnectServerLeadBody,
    idempotency_key: str | Unset = UNSET,
    x_zinn_source: EmailMarketingConnectServerLeadXZinnSource | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    if not isinstance(x_zinn_source, Unset):
        headers["X-Zinn-Source"] = str(x_zinn_source)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/email-marketing/connect/leads",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | EmailMarketingConnectLeadResult | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingConnectLeadResult.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = EmailMarketingConnectLeadResult.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Any | EmailMarketingConnectLeadResult | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingConnectServerLeadBody,
    idempotency_key: str | Unset = UNSET,
    x_zinn_source: EmailMarketingConnectServerLeadXZinnSource | Unset = UNSET,
) -> Response[Any | EmailMarketingConnectLeadResult | Error]:
    """A lead from a server (custom app, Joomla, Node, Moodle, a Zapier-style tool).

     Authenticate with `Authorization: Bearer zcs_...` (the website's secret). Idempotent on
    `Idempotency-Key` (or `idempotency_key`). `X-Zinn-Source` (joomla, node, nextjs, moodle) names the
    connector, recorded as the lead's `via`; otherwise `webhook`. The lead becomes a contact in the
    website owner's org; it joins a list only with `consent` and a linked sign-up form, and an
    unsubscribed or bounced address is never re-subscribed. Rate-limited per website (20,000 an hour).

    Args:
        idempotency_key (str | Unset):
        x_zinn_source (EmailMarketingConnectServerLeadXZinnSource | Unset):
        body (EmailMarketingConnectServerLeadBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | EmailMarketingConnectLeadResult | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        idempotency_key=idempotency_key,
        x_zinn_source=x_zinn_source,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingConnectServerLeadBody,
    idempotency_key: str | Unset = UNSET,
    x_zinn_source: EmailMarketingConnectServerLeadXZinnSource | Unset = UNSET,
) -> Any | EmailMarketingConnectLeadResult | Error | None:
    """A lead from a server (custom app, Joomla, Node, Moodle, a Zapier-style tool).

     Authenticate with `Authorization: Bearer zcs_...` (the website's secret). Idempotent on
    `Idempotency-Key` (or `idempotency_key`). `X-Zinn-Source` (joomla, node, nextjs, moodle) names the
    connector, recorded as the lead's `via`; otherwise `webhook`. The lead becomes a contact in the
    website owner's org; it joins a list only with `consent` and a linked sign-up form, and an
    unsubscribed or bounced address is never re-subscribed. Rate-limited per website (20,000 an hour).

    Args:
        idempotency_key (str | Unset):
        x_zinn_source (EmailMarketingConnectServerLeadXZinnSource | Unset):
        body (EmailMarketingConnectServerLeadBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | EmailMarketingConnectLeadResult | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        idempotency_key=idempotency_key,
        x_zinn_source=x_zinn_source,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingConnectServerLeadBody,
    idempotency_key: str | Unset = UNSET,
    x_zinn_source: EmailMarketingConnectServerLeadXZinnSource | Unset = UNSET,
) -> Response[Any | EmailMarketingConnectLeadResult | Error]:
    """A lead from a server (custom app, Joomla, Node, Moodle, a Zapier-style tool).

     Authenticate with `Authorization: Bearer zcs_...` (the website's secret). Idempotent on
    `Idempotency-Key` (or `idempotency_key`). `X-Zinn-Source` (joomla, node, nextjs, moodle) names the
    connector, recorded as the lead's `via`; otherwise `webhook`. The lead becomes a contact in the
    website owner's org; it joins a list only with `consent` and a linked sign-up form, and an
    unsubscribed or bounced address is never re-subscribed. Rate-limited per website (20,000 an hour).

    Args:
        idempotency_key (str | Unset):
        x_zinn_source (EmailMarketingConnectServerLeadXZinnSource | Unset):
        body (EmailMarketingConnectServerLeadBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | EmailMarketingConnectLeadResult | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        idempotency_key=idempotency_key,
        x_zinn_source=x_zinn_source,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingConnectServerLeadBody,
    idempotency_key: str | Unset = UNSET,
    x_zinn_source: EmailMarketingConnectServerLeadXZinnSource | Unset = UNSET,
) -> Any | EmailMarketingConnectLeadResult | Error | None:
    """A lead from a server (custom app, Joomla, Node, Moodle, a Zapier-style tool).

     Authenticate with `Authorization: Bearer zcs_...` (the website's secret). Idempotent on
    `Idempotency-Key` (or `idempotency_key`). `X-Zinn-Source` (joomla, node, nextjs, moodle) names the
    connector, recorded as the lead's `via`; otherwise `webhook`. The lead becomes a contact in the
    website owner's org; it joins a list only with `consent` and a linked sign-up form, and an
    unsubscribed or bounced address is never re-subscribed. Rate-limited per website (20,000 an hour).

    Args:
        idempotency_key (str | Unset):
        x_zinn_source (EmailMarketingConnectServerLeadXZinnSource | Unset):
        body (EmailMarketingConnectServerLeadBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | EmailMarketingConnectLeadResult | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            idempotency_key=idempotency_key,
            x_zinn_source=x_zinn_source,
        )
    ).parsed
