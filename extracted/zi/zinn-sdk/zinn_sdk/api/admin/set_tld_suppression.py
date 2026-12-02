from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.tld_suppression_result import TldSuppressionResult
from ...models.tld_suppression_update import TldSuppressionUpdate
from ...types import Response


def _get_kwargs(
    tld: str,
    *,
    body: TldSuppressionUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/domains/tld-offers/{tld}/suppression".format(
            tld=quote(str(tld), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TldSuppressionResult | None:
    if response.status_code == 200:
        response_200 = TldSuppressionResult.from_dict(response.json())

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
) -> Response[Error | TldSuppressionResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    tld: str,
    *,
    client: AuthenticatedClient | Client,
    body: TldSuppressionUpdate,
) -> Response[Error | TldSuppressionResult]:
    """Stop (or resume) selling one TLD (staff kill-switch).

     The catalogue sync **derives** `active` — an extension is sellable iff the registrar still lists it
    and register/renew/transfer are all priced — which is the right default and left staff with no way
    to stop selling something that is listed and priced. Setting `active` by hand lasted until that
    night's sync put it straight back. At fifteen extensions that never came up; at the ~1,500 a
    registrar feed imports, *"we do not want to sell `.zip`"* or *"this registry just had an abuse
    incident"* is a routine decision, and the only other lever was deleting the offer — which the sync
    deliberately never does, because a customer may hold a domain in it.

    So this writes a **third input** to the derivation and never `active` itself. The response returns
    the recomputed `active`, which is not simply `!suppressed`: un-suppressing an extension that is
    still unpriced leaves it inactive, because the other two terms have to hold as well.

    **A suppressed TLD stops being sold and keeps being serviced.** It disappears from domain search and
    both price tables, and renewals for customers who already hold one keep pricing and keep running.

    Requires `plans.edit` through a staff org — the same key as the price knobs on the same screen — and
    is audit-logged in the same transaction as the change (§2.4).

    Args:
        tld (str):
        body (TldSuppressionUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TldSuppressionResult]
    """

    kwargs = _get_kwargs(
        tld=tld,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    tld: str,
    *,
    client: AuthenticatedClient | Client,
    body: TldSuppressionUpdate,
) -> Error | TldSuppressionResult | None:
    """Stop (or resume) selling one TLD (staff kill-switch).

     The catalogue sync **derives** `active` — an extension is sellable iff the registrar still lists it
    and register/renew/transfer are all priced — which is the right default and left staff with no way
    to stop selling something that is listed and priced. Setting `active` by hand lasted until that
    night's sync put it straight back. At fifteen extensions that never came up; at the ~1,500 a
    registrar feed imports, *"we do not want to sell `.zip`"* or *"this registry just had an abuse
    incident"* is a routine decision, and the only other lever was deleting the offer — which the sync
    deliberately never does, because a customer may hold a domain in it.

    So this writes a **third input** to the derivation and never `active` itself. The response returns
    the recomputed `active`, which is not simply `!suppressed`: un-suppressing an extension that is
    still unpriced leaves it inactive, because the other two terms have to hold as well.

    **A suppressed TLD stops being sold and keeps being serviced.** It disappears from domain search and
    both price tables, and renewals for customers who already hold one keep pricing and keep running.

    Requires `plans.edit` through a staff org — the same key as the price knobs on the same screen — and
    is audit-logged in the same transaction as the change (§2.4).

    Args:
        tld (str):
        body (TldSuppressionUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TldSuppressionResult
    """

    return sync_detailed(
        tld=tld,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    tld: str,
    *,
    client: AuthenticatedClient | Client,
    body: TldSuppressionUpdate,
) -> Response[Error | TldSuppressionResult]:
    """Stop (or resume) selling one TLD (staff kill-switch).

     The catalogue sync **derives** `active` — an extension is sellable iff the registrar still lists it
    and register/renew/transfer are all priced — which is the right default and left staff with no way
    to stop selling something that is listed and priced. Setting `active` by hand lasted until that
    night's sync put it straight back. At fifteen extensions that never came up; at the ~1,500 a
    registrar feed imports, *"we do not want to sell `.zip`"* or *"this registry just had an abuse
    incident"* is a routine decision, and the only other lever was deleting the offer — which the sync
    deliberately never does, because a customer may hold a domain in it.

    So this writes a **third input** to the derivation and never `active` itself. The response returns
    the recomputed `active`, which is not simply `!suppressed`: un-suppressing an extension that is
    still unpriced leaves it inactive, because the other two terms have to hold as well.

    **A suppressed TLD stops being sold and keeps being serviced.** It disappears from domain search and
    both price tables, and renewals for customers who already hold one keep pricing and keep running.

    Requires `plans.edit` through a staff org — the same key as the price knobs on the same screen — and
    is audit-logged in the same transaction as the change (§2.4).

    Args:
        tld (str):
        body (TldSuppressionUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TldSuppressionResult]
    """

    kwargs = _get_kwargs(
        tld=tld,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    tld: str,
    *,
    client: AuthenticatedClient | Client,
    body: TldSuppressionUpdate,
) -> Error | TldSuppressionResult | None:
    """Stop (or resume) selling one TLD (staff kill-switch).

     The catalogue sync **derives** `active` — an extension is sellable iff the registrar still lists it
    and register/renew/transfer are all priced — which is the right default and left staff with no way
    to stop selling something that is listed and priced. Setting `active` by hand lasted until that
    night's sync put it straight back. At fifteen extensions that never came up; at the ~1,500 a
    registrar feed imports, *"we do not want to sell `.zip`"* or *"this registry just had an abuse
    incident"* is a routine decision, and the only other lever was deleting the offer — which the sync
    deliberately never does, because a customer may hold a domain in it.

    So this writes a **third input** to the derivation and never `active` itself. The response returns
    the recomputed `active`, which is not simply `!suppressed`: un-suppressing an extension that is
    still unpriced leaves it inactive, because the other two terms have to hold as well.

    **A suppressed TLD stops being sold and keeps being serviced.** It disappears from domain search and
    both price tables, and renewals for customers who already hold one keep pricing and keep running.

    Requires `plans.edit` through a staff org — the same key as the price knobs on the same screen — and
    is audit-logged in the same transaction as the change (§2.4).

    Args:
        tld (str):
        body (TldSuppressionUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TldSuppressionResult
    """

    return (
        await asyncio_detailed(
            tld=tld,
            client=client,
            body=body,
        )
    ).parsed
