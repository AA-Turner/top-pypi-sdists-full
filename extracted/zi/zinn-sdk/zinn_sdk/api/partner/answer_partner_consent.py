from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.answer_partner_consent_body import AnswerPartnerConsentBody
from ...models.answer_partner_consent_response_200 import AnswerPartnerConsentResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    token: str,
    *,
    body: AnswerPartnerConsentBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner-consents/{token}".format(
            token=quote(str(token), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AnswerPartnerConsentResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = AnswerPartnerConsentResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AnswerPartnerConsentResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: AnswerPartnerConsentBody,
) -> Response[AnswerPartnerConsentResponse200 | Error]:
    """Accept or decline a partner's request to act for your organization.

     `accept` lets the partner register domains in this organization (each order paid by you on our
    payment page), manage their DNS and nameservers and see its sites, domains and invoices; `decline`
    is final for that partner. The link works once. The same membership rule as reading it applies.

    Args:
        token (str):
        body (AnswerPartnerConsentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AnswerPartnerConsentResponse200 | Error]
    """

    kwargs = _get_kwargs(
        token=token,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: AnswerPartnerConsentBody,
) -> AnswerPartnerConsentResponse200 | Error | None:
    """Accept or decline a partner's request to act for your organization.

     `accept` lets the partner register domains in this organization (each order paid by you on our
    payment page), manage their DNS and nameservers and see its sites, domains and invoices; `decline`
    is final for that partner. The link works once. The same membership rule as reading it applies.

    Args:
        token (str):
        body (AnswerPartnerConsentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AnswerPartnerConsentResponse200 | Error
    """

    return sync_detailed(
        token=token,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: AnswerPartnerConsentBody,
) -> Response[AnswerPartnerConsentResponse200 | Error]:
    """Accept or decline a partner's request to act for your organization.

     `accept` lets the partner register domains in this organization (each order paid by you on our
    payment page), manage their DNS and nameservers and see its sites, domains and invoices; `decline`
    is final for that partner. The link works once. The same membership rule as reading it applies.

    Args:
        token (str):
        body (AnswerPartnerConsentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AnswerPartnerConsentResponse200 | Error]
    """

    kwargs = _get_kwargs(
        token=token,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: AnswerPartnerConsentBody,
) -> AnswerPartnerConsentResponse200 | Error | None:
    """Accept or decline a partner's request to act for your organization.

     `accept` lets the partner register domains in this organization (each order paid by you on our
    payment page), manage their DNS and nameservers and see its sites, domains and invoices; `decline`
    is final for that partner. The link works once. The same membership rule as reading it applies.

    Args:
        token (str):
        body (AnswerPartnerConsentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AnswerPartnerConsentResponse200 | Error
    """

    return (
        await asyncio_detailed(
            token=token,
            client=client,
            body=body,
        )
    ).parsed
