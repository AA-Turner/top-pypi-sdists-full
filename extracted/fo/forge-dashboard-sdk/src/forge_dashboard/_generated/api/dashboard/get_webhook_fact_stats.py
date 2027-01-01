from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.error import Error
from ...models.webhook_fact_stats import WebhookFactStats
from typing import cast



def _get_kwargs(
    
) -> dict[str, Any]:
    

    

    

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/v1/stats/webhook-facts",
    }


    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Error | WebhookFactStats | None:
    if response.status_code == 200:
        response_200 = WebhookFactStats.from_dict(response.json())



        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())



        return response_401

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[Error | WebhookFactStats]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,

) -> Response[Error | WebhookFactStats]:
    """ How often reads agreed and differed with webhook facts

     What a webhook delivery says is compared with a later read of the
    forge before anything is shown from it. This reports those
    comparisons for the connections in use, since `since`: for
    each forge and `kind` of fact, how many agreed, how many differed and
    which fields differed. A forge and kind never compared has no row,
    which is not agreement.

    A check fact is counted as agreeing once however many reads meet it,
    and counts as differing only against a read of the same run attempt,
    once for each such read. A comment on an issue is `issueComment`,
    apart from `comment` on a pull request. The counts are saved, so a
    restart keeps them. Another connection to a forge starts from zero, and
    so does a kind whose comparison a release changed. Reading them calls
    no forge.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WebhookFactStats]
     """


    kwargs = _get_kwargs(
        
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)

def sync(
    *,
    client: AuthenticatedClient,

) -> Error | WebhookFactStats | None:
    """ How often reads agreed and differed with webhook facts

     What a webhook delivery says is compared with a later read of the
    forge before anything is shown from it. This reports those
    comparisons for the connections in use, since `since`: for
    each forge and `kind` of fact, how many agreed, how many differed and
    which fields differed. A forge and kind never compared has no row,
    which is not agreement.

    A check fact is counted as agreeing once however many reads meet it,
    and counts as differing only against a read of the same run attempt,
    once for each such read. A comment on an issue is `issueComment`,
    apart from `comment` on a pull request. The counts are saved, so a
    restart keeps them. Another connection to a forge starts from zero, and
    so does a kind whose comparison a release changed. Reading them calls
    no forge.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WebhookFactStats
     """


    return sync_detailed(
        client=client,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,

) -> Response[Error | WebhookFactStats]:
    """ How often reads agreed and differed with webhook facts

     What a webhook delivery says is compared with a later read of the
    forge before anything is shown from it. This reports those
    comparisons for the connections in use, since `since`: for
    each forge and `kind` of fact, how many agreed, how many differed and
    which fields differed. A forge and kind never compared has no row,
    which is not agreement.

    A check fact is counted as agreeing once however many reads meet it,
    and counts as differing only against a read of the same run attempt,
    once for each such read. A comment on an issue is `issueComment`,
    apart from `comment` on a pull request. The counts are saved, so a
    restart keeps them. Another connection to a forge starts from zero, and
    so does a kind whose comparison a release changed. Reading them calls
    no forge.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WebhookFactStats]
     """


    kwargs = _get_kwargs(
        
    )

    response = await client.get_async_httpx_client().request(
        **kwargs
    )

    return _build_response(client=client, response=response)

async def asyncio(
    *,
    client: AuthenticatedClient,

) -> Error | WebhookFactStats | None:
    """ How often reads agreed and differed with webhook facts

     What a webhook delivery says is compared with a later read of the
    forge before anything is shown from it. This reports those
    comparisons for the connections in use, since `since`: for
    each forge and `kind` of fact, how many agreed, how many differed and
    which fields differed. A forge and kind never compared has no row,
    which is not agreement.

    A check fact is counted as agreeing once however many reads meet it,
    and counts as differing only against a read of the same run attempt,
    once for each such read. A comment on an issue is `issueComment`,
    apart from `comment` on a pull request. The counts are saved, so a
    restart keeps them. Another connection to a forge starts from zero, and
    so does a kind whose comparison a release changed. Reading them calls
    no forge.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WebhookFactStats
     """


    return (await asyncio_detailed(
        client=client,

    )).parsed
