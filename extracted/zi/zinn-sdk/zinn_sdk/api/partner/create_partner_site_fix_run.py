from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_site_fix_run import PartnerSiteFixRun
from ...models.partner_site_fix_run_request import PartnerSiteFixRunRequest
from ...types import Response


def _get_kwargs(
    *,
    body: PartnerSiteFixRunRequest,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Zinn-Timestamp"] = str(x_zinn_timestamp)

    headers["X-Zinn-Signature"] = str(x_zinn_signature)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/site-fix/runs",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerSiteFixRun | None:
    if response.status_code == 200:
        response_200 = PartnerSiteFixRun.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = PartnerSiteFixRun.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PartnerSiteFixRun]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSiteFixRunRequest,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
) -> Response[Error | PartnerSiteFixRun]:
    """Open the AI fix pack / AI site speed-up run of one V1 order.

     For the V1 platform only (a partner on the engine's V1 partner list; any other partner gets `403`).
    V1 sold the run in its own billing and sends the bought site's URL plus the current contents of its
    probe files (`wp-includes/version.php`, `index.php`, `index.html`, `index.htm`, `.htaccess`). V2
    crawls the site (the before audit) and builds the vetted plan in the background; read it with
    `getPartnerSiteFixRun` once `status` is `planned`. Idempotent per `order_ref`: a re-sent order
    returns the existing run (`200`) and never plans or crawls twice. Signed like the marketplace
    withdrawals, with the context `v1-site-fix.` (HMAC-SHA256 over `v1-site-fix.` + timestamp + `.` +
    the raw body). Requires `partner.domains`.

    Args:
        x_zinn_timestamp (str):
        x_zinn_signature (str):
        body (PartnerSiteFixRunRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSiteFixRun]
    """

    kwargs = _get_kwargs(
        body=body,
        x_zinn_timestamp=x_zinn_timestamp,
        x_zinn_signature=x_zinn_signature,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSiteFixRunRequest,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
) -> Error | PartnerSiteFixRun | None:
    """Open the AI fix pack / AI site speed-up run of one V1 order.

     For the V1 platform only (a partner on the engine's V1 partner list; any other partner gets `403`).
    V1 sold the run in its own billing and sends the bought site's URL plus the current contents of its
    probe files (`wp-includes/version.php`, `index.php`, `index.html`, `index.htm`, `.htaccess`). V2
    crawls the site (the before audit) and builds the vetted plan in the background; read it with
    `getPartnerSiteFixRun` once `status` is `planned`. Idempotent per `order_ref`: a re-sent order
    returns the existing run (`200`) and never plans or crawls twice. Signed like the marketplace
    withdrawals, with the context `v1-site-fix.` (HMAC-SHA256 over `v1-site-fix.` + timestamp + `.` +
    the raw body). Requires `partner.domains`.

    Args:
        x_zinn_timestamp (str):
        x_zinn_signature (str):
        body (PartnerSiteFixRunRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSiteFixRun
    """

    return sync_detailed(
        client=client,
        body=body,
        x_zinn_timestamp=x_zinn_timestamp,
        x_zinn_signature=x_zinn_signature,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSiteFixRunRequest,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
) -> Response[Error | PartnerSiteFixRun]:
    """Open the AI fix pack / AI site speed-up run of one V1 order.

     For the V1 platform only (a partner on the engine's V1 partner list; any other partner gets `403`).
    V1 sold the run in its own billing and sends the bought site's URL plus the current contents of its
    probe files (`wp-includes/version.php`, `index.php`, `index.html`, `index.htm`, `.htaccess`). V2
    crawls the site (the before audit) and builds the vetted plan in the background; read it with
    `getPartnerSiteFixRun` once `status` is `planned`. Idempotent per `order_ref`: a re-sent order
    returns the existing run (`200`) and never plans or crawls twice. Signed like the marketplace
    withdrawals, with the context `v1-site-fix.` (HMAC-SHA256 over `v1-site-fix.` + timestamp + `.` +
    the raw body). Requires `partner.domains`.

    Args:
        x_zinn_timestamp (str):
        x_zinn_signature (str):
        body (PartnerSiteFixRunRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSiteFixRun]
    """

    kwargs = _get_kwargs(
        body=body,
        x_zinn_timestamp=x_zinn_timestamp,
        x_zinn_signature=x_zinn_signature,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSiteFixRunRequest,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
) -> Error | PartnerSiteFixRun | None:
    """Open the AI fix pack / AI site speed-up run of one V1 order.

     For the V1 platform only (a partner on the engine's V1 partner list; any other partner gets `403`).
    V1 sold the run in its own billing and sends the bought site's URL plus the current contents of its
    probe files (`wp-includes/version.php`, `index.php`, `index.html`, `index.htm`, `.htaccess`). V2
    crawls the site (the before audit) and builds the vetted plan in the background; read it with
    `getPartnerSiteFixRun` once `status` is `planned`. Idempotent per `order_ref`: a re-sent order
    returns the existing run (`200`) and never plans or crawls twice. Signed like the marketplace
    withdrawals, with the context `v1-site-fix.` (HMAC-SHA256 over `v1-site-fix.` + timestamp + `.` +
    the raw body). Requires `partner.domains`.

    Args:
        x_zinn_timestamp (str):
        x_zinn_signature (str):
        body (PartnerSiteFixRunRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSiteFixRun
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            x_zinn_timestamp=x_zinn_timestamp,
            x_zinn_signature=x_zinn_signature,
        )
    ).parsed
