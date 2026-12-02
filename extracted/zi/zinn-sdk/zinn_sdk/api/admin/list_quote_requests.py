from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_quote_requests_kind import ListQuoteRequestsKind
from ...models.list_quote_requests_spam import ListQuoteRequestsSpam
from ...models.list_quote_requests_status import ListQuoteRequestsStatus
from ...models.quote_request_list import QuoteRequestList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    status: ListQuoteRequestsStatus | Unset = UNSET,
    kind: ListQuoteRequestsKind | Unset = UNSET,
    spam: ListQuoteRequestsSpam | Unset = UNSET,
    q: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    json_kind: str | Unset = UNSET
    if not isinstance(kind, Unset):
        json_kind = kind.value

    params["kind"] = json_kind

    json_spam: str | Unset = UNSET
    if not isinstance(spam, Unset):
        json_spam = spam.value

    params["spam"] = json_spam

    params["q"] = q

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/quotes",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | QuoteRequestList | None:
    if response.status_code == 200:
        response_200 = QuoteRequestList.from_dict(response.json())

        return response_200

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | QuoteRequestList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: ListQuoteRequestsStatus | Unset = UNSET,
    kind: ListQuoteRequestsKind | Unset = UNSET,
    spam: ListQuoteRequestsSpam | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Response[Error | QuoteRequestList]:
    """The enquiry log — every quote request and contact message, searchable.

     Staff only, `quotes.manage`. Oldest-first among the open ones, because an enquiry that has been
    waiting three days is the one to work; newest-first for `all` and for any search, because a search
    is a question about history.

    ⛔ Not cursor-paginated, deliberately: keyset pagination replaces the ordering with `-id`, and here
    the ordering is the product. One window with an explicit cap and the **true** total beside it, so a
    backlog longer than the cap says so instead of looking finished.

    Args:
        status (ListQuoteRequestsStatus | Unset):
        kind (ListQuoteRequestsKind | Unset):
        spam (ListQuoteRequestsSpam | Unset):
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | QuoteRequestList]
    """

    kwargs = _get_kwargs(
        status=status,
        kind=kind,
        spam=spam,
        q=q,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    status: ListQuoteRequestsStatus | Unset = UNSET,
    kind: ListQuoteRequestsKind | Unset = UNSET,
    spam: ListQuoteRequestsSpam | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Error | QuoteRequestList | None:
    """The enquiry log — every quote request and contact message, searchable.

     Staff only, `quotes.manage`. Oldest-first among the open ones, because an enquiry that has been
    waiting three days is the one to work; newest-first for `all` and for any search, because a search
    is a question about history.

    ⛔ Not cursor-paginated, deliberately: keyset pagination replaces the ordering with `-id`, and here
    the ordering is the product. One window with an explicit cap and the **true** total beside it, so a
    backlog longer than the cap says so instead of looking finished.

    Args:
        status (ListQuoteRequestsStatus | Unset):
        kind (ListQuoteRequestsKind | Unset):
        spam (ListQuoteRequestsSpam | Unset):
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | QuoteRequestList
    """

    return sync_detailed(
        client=client,
        status=status,
        kind=kind,
        spam=spam,
        q=q,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: ListQuoteRequestsStatus | Unset = UNSET,
    kind: ListQuoteRequestsKind | Unset = UNSET,
    spam: ListQuoteRequestsSpam | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Response[Error | QuoteRequestList]:
    """The enquiry log — every quote request and contact message, searchable.

     Staff only, `quotes.manage`. Oldest-first among the open ones, because an enquiry that has been
    waiting three days is the one to work; newest-first for `all` and for any search, because a search
    is a question about history.

    ⛔ Not cursor-paginated, deliberately: keyset pagination replaces the ordering with `-id`, and here
    the ordering is the product. One window with an explicit cap and the **true** total beside it, so a
    backlog longer than the cap says so instead of looking finished.

    Args:
        status (ListQuoteRequestsStatus | Unset):
        kind (ListQuoteRequestsKind | Unset):
        spam (ListQuoteRequestsSpam | Unset):
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | QuoteRequestList]
    """

    kwargs = _get_kwargs(
        status=status,
        kind=kind,
        spam=spam,
        q=q,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    status: ListQuoteRequestsStatus | Unset = UNSET,
    kind: ListQuoteRequestsKind | Unset = UNSET,
    spam: ListQuoteRequestsSpam | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Error | QuoteRequestList | None:
    """The enquiry log — every quote request and contact message, searchable.

     Staff only, `quotes.manage`. Oldest-first among the open ones, because an enquiry that has been
    waiting three days is the one to work; newest-first for `all` and for any search, because a search
    is a question about history.

    ⛔ Not cursor-paginated, deliberately: keyset pagination replaces the ordering with `-id`, and here
    the ordering is the product. One window with an explicit cap and the **true** total beside it, so a
    backlog longer than the cap says so instead of looking finished.

    Args:
        status (ListQuoteRequestsStatus | Unset):
        kind (ListQuoteRequestsKind | Unset):
        spam (ListQuoteRequestsSpam | Unset):
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | QuoteRequestList
    """

    return (
        await asyncio_detailed(
            client=client,
            status=status,
            kind=kind,
            spam=spam,
            q=q,
        )
    ).parsed
