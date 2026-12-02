from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    state: str | Unset = UNSET,
    code: str | Unset = UNSET,
    error: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["state"] = state

    params["code"] = code

    params["error"] = error

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connect/google/callback",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | None:
    if response.status_code == 302:
        return None

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: str | Unset = UNSET,
    code: str | Unset = UNSET,
    error: str | Unset = UNSET,
) -> Response[Any]:
    """Google returns the browser here after consent.

     Unauthenticated by design: its authority is the signed `state`. Always answers with a redirect to
    the dashboard (`/ads?connect=pick&grant=<id>`, `cancelled`, `scope` or `failed`). Once the state
    verifies, the redirect also carries `&org=<id>` (the org the state names), so a person in several
    orgs lands on the org Connect was started from. ⛔ ALWAYS a redirect, never a JSON error (CBRETRY,
    2026-11-02): this is the browser coming back from consent. A failed code exchange (a vendor timeout,
    a refusal, anything unexpected) redirects with `connect=failed&why=<class>`, `why` being the §2.57
    class (`provider_outage`, `credential_problem` or `our_fault`) from the one classifier; the
    dashboard explains it (an outage links the network's `status_url` from `listAdsNetworks`) and offers
    a fresh Connect. The exchange retries a CONNECT failure (nothing reached the vendor) up to 5 times
    within the request; a read timeout or a vendor answer is never replayed, because the code is single-
    use. Every network's callback below behaves the same way.

    Args:
        state (str | Unset):
        code (str | Unset):
        error (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        state=state,
        code=code,
        error=error,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: str | Unset = UNSET,
    code: str | Unset = UNSET,
    error: str | Unset = UNSET,
) -> Response[Any]:
    """Google returns the browser here after consent.

     Unauthenticated by design: its authority is the signed `state`. Always answers with a redirect to
    the dashboard (`/ads?connect=pick&grant=<id>`, `cancelled`, `scope` or `failed`). Once the state
    verifies, the redirect also carries `&org=<id>` (the org the state names), so a person in several
    orgs lands on the org Connect was started from. ⛔ ALWAYS a redirect, never a JSON error (CBRETRY,
    2026-11-02): this is the browser coming back from consent. A failed code exchange (a vendor timeout,
    a refusal, anything unexpected) redirects with `connect=failed&why=<class>`, `why` being the §2.57
    class (`provider_outage`, `credential_problem` or `our_fault`) from the one classifier; the
    dashboard explains it (an outage links the network's `status_url` from `listAdsNetworks`) and offers
    a fresh Connect. The exchange retries a CONNECT failure (nothing reached the vendor) up to 5 times
    within the request; a read timeout or a vendor answer is never replayed, because the code is single-
    use. Every network's callback below behaves the same way.

    Args:
        state (str | Unset):
        code (str | Unset):
        error (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        state=state,
        code=code,
        error=error,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)
