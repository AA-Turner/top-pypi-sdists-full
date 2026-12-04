from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_connect_snippet_lead_json_body import EmailMarketingConnectSnippetLeadJsonBody
from ...models.email_marketing_connect_snippet_lead_response_202 import EmailMarketingConnectSnippetLeadResponse202
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    public_key: str,
    *,
    body: EmailMarketingConnectSnippetLeadJsonBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/email-marketing/connect/{public_key}".format(
            public_key=quote(str(public_key), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | EmailMarketingConnectSnippetLeadResponse202 | Error | None:
    if response.status_code == 202:
        response_202 = EmailMarketingConnectSnippetLeadResponse202.from_dict(response.json())

        return response_202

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
) -> Response[Any | EmailMarketingConnectSnippetLeadResponse202 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    public_key: str,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingConnectSnippetLeadJsonBody,
) -> Response[Any | EmailMarketingConnectSnippetLeadResponse202 | Error]:
    """A lead from the website snippet (no login; `text/plain` JSON from sendBeacon).

     Answers `202` for every outcome but an unknown or switched-off key (no address oracle). A post from
    a host the website does not allow is dropped. A lead that ticked a consent box gets the linked sign-
    up form's double opt-in. Rate-limited per visitor and website.

    Args:
        public_key (str):
        body (EmailMarketingConnectSnippetLeadJsonBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | EmailMarketingConnectSnippetLeadResponse202 | Error]
    """

    kwargs = _get_kwargs(
        public_key=public_key,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    public_key: str,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingConnectSnippetLeadJsonBody,
) -> Any | EmailMarketingConnectSnippetLeadResponse202 | Error | None:
    """A lead from the website snippet (no login; `text/plain` JSON from sendBeacon).

     Answers `202` for every outcome but an unknown or switched-off key (no address oracle). A post from
    a host the website does not allow is dropped. A lead that ticked a consent box gets the linked sign-
    up form's double opt-in. Rate-limited per visitor and website.

    Args:
        public_key (str):
        body (EmailMarketingConnectSnippetLeadJsonBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | EmailMarketingConnectSnippetLeadResponse202 | Error
    """

    return sync_detailed(
        public_key=public_key,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    public_key: str,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingConnectSnippetLeadJsonBody,
) -> Response[Any | EmailMarketingConnectSnippetLeadResponse202 | Error]:
    """A lead from the website snippet (no login; `text/plain` JSON from sendBeacon).

     Answers `202` for every outcome but an unknown or switched-off key (no address oracle). A post from
    a host the website does not allow is dropped. A lead that ticked a consent box gets the linked sign-
    up form's double opt-in. Rate-limited per visitor and website.

    Args:
        public_key (str):
        body (EmailMarketingConnectSnippetLeadJsonBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | EmailMarketingConnectSnippetLeadResponse202 | Error]
    """

    kwargs = _get_kwargs(
        public_key=public_key,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    public_key: str,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingConnectSnippetLeadJsonBody,
) -> Any | EmailMarketingConnectSnippetLeadResponse202 | Error | None:
    """A lead from the website snippet (no login; `text/plain` JSON from sendBeacon).

     Answers `202` for every outcome but an unknown or switched-off key (no address oracle). A post from
    a host the website does not allow is dropped. A lead that ticked a consent box gets the linked sign-
    up form's double opt-in. Rate-limited per visitor and website.

    Args:
        public_key (str):
        body (EmailMarketingConnectSnippetLeadJsonBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | EmailMarketingConnectSnippetLeadResponse202 | Error
    """

    return (
        await asyncio_detailed(
            public_key=public_key,
            client=client,
            body=body,
        )
    ).parsed
