from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.public_footprint_check import PublicFootprintCheck
from ...models.public_footprint_check_create import PublicFootprintCheckCreate
from ...types import Response


def _get_kwargs(
    *,
    body: PublicFootprintCheckCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/footprint-checks",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PublicFootprintCheck | None:
    if response.status_code == 200:
        response_200 = PublicFootprintCheck.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = PublicFootprintCheck.from_dict(response.json())

        return response_202

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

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
) -> Response[Error | PublicFootprintCheck]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PublicFootprintCheckCreate,
) -> Response[Error | PublicFootprintCheck]:
    """Check up to five sites for the public traces that tie them together — no account.

     **Anonymous.** Starts a free check of one to five public sites and returns a `token` to read it back
    with. The answer is the verdict — a score, a grade and how many things there are to look at — and
    nothing else: what each of them is, and how to fix it, is the signed-in product, for the customer's
    own sites.

    The same set of sites asked again within a day is answered by the check that already exists (`200`,
    same `token`) and starts nothing. A new check is `202`; poll `GET /v1/public/footprint-
    checks/{token}` until `state` is `done`.

    An address, a single-label name or more than five sites is refused with `422`. Charged against a
    per-visitor and a global budget before the body is parsed, and against a platform-wide daily ceiling
    on new checks (`429`).

    **Off by default.** While the free check is switched off this answers `404` with the refusal
    `refusal.footprint.publicDisabled`, charges no budget and starts nothing; see `GET
    /v1/public/footprint-checks`.

    Args:
        body (PublicFootprintCheckCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicFootprintCheck]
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
    body: PublicFootprintCheckCreate,
) -> Error | PublicFootprintCheck | None:
    """Check up to five sites for the public traces that tie them together — no account.

     **Anonymous.** Starts a free check of one to five public sites and returns a `token` to read it back
    with. The answer is the verdict — a score, a grade and how many things there are to look at — and
    nothing else: what each of them is, and how to fix it, is the signed-in product, for the customer's
    own sites.

    The same set of sites asked again within a day is answered by the check that already exists (`200`,
    same `token`) and starts nothing. A new check is `202`; poll `GET /v1/public/footprint-
    checks/{token}` until `state` is `done`.

    An address, a single-label name or more than five sites is refused with `422`. Charged against a
    per-visitor and a global budget before the body is parsed, and against a platform-wide daily ceiling
    on new checks (`429`).

    **Off by default.** While the free check is switched off this answers `404` with the refusal
    `refusal.footprint.publicDisabled`, charges no budget and starts nothing; see `GET
    /v1/public/footprint-checks`.

    Args:
        body (PublicFootprintCheckCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicFootprintCheck
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PublicFootprintCheckCreate,
) -> Response[Error | PublicFootprintCheck]:
    """Check up to five sites for the public traces that tie them together — no account.

     **Anonymous.** Starts a free check of one to five public sites and returns a `token` to read it back
    with. The answer is the verdict — a score, a grade and how many things there are to look at — and
    nothing else: what each of them is, and how to fix it, is the signed-in product, for the customer's
    own sites.

    The same set of sites asked again within a day is answered by the check that already exists (`200`,
    same `token`) and starts nothing. A new check is `202`; poll `GET /v1/public/footprint-
    checks/{token}` until `state` is `done`.

    An address, a single-label name or more than five sites is refused with `422`. Charged against a
    per-visitor and a global budget before the body is parsed, and against a platform-wide daily ceiling
    on new checks (`429`).

    **Off by default.** While the free check is switched off this answers `404` with the refusal
    `refusal.footprint.publicDisabled`, charges no budget and starts nothing; see `GET
    /v1/public/footprint-checks`.

    Args:
        body (PublicFootprintCheckCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicFootprintCheck]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PublicFootprintCheckCreate,
) -> Error | PublicFootprintCheck | None:
    """Check up to five sites for the public traces that tie them together — no account.

     **Anonymous.** Starts a free check of one to five public sites and returns a `token` to read it back
    with. The answer is the verdict — a score, a grade and how many things there are to look at — and
    nothing else: what each of them is, and how to fix it, is the signed-in product, for the customer's
    own sites.

    The same set of sites asked again within a day is answered by the check that already exists (`200`,
    same `token`) and starts nothing. A new check is `202`; poll `GET /v1/public/footprint-
    checks/{token}` until `state` is `done`.

    An address, a single-label name or more than five sites is refused with `422`. Charged against a
    per-visitor and a global budget before the body is parsed, and against a platform-wide daily ceiling
    on new checks (`429`).

    **Off by default.** While the free check is switched off this answers `404` with the refusal
    `refusal.footprint.publicDisabled`, charges no budget and starts nothing; see `GET
    /v1/public/footprint-checks`.

    Args:
        body (PublicFootprintCheckCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicFootprintCheck
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
