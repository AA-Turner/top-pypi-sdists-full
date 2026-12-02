from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.vendor_licence_list import VendorLicenceList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/vendor-licences",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | VendorLicenceList | None:
    if response.status_code == 200:
        response_200 = VendorLicenceList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | VendorLicenceList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | VendorLicenceList]:
    """Vendor IP licences we are billed for, with an orphan verdict each (staff).

     Every IP licence held at a vendor, as the **vendor** reports it, joined to the worker it belongs to
    and classified: `matched`, `orphaned` (we pay and no worker has that address), `stale` (a worker has
    it but the vendor has not heard from the box), `double_paid` (an unused account-level key seat
    already covers this box) or `unknown`.

    ⛔ Three fields are deliberately nullable and must not be rendered as zero or false. `last_seen_at`
    is null when the vendor's enrichment surface does not report it — that is *unknown*, never "never
    checked in", and no licence is judged `stale` from a null. `billable` is null when the surface did
    not say, which is not `false`. `summary.last_reconciled_at` is null when reconciliation has **never
    completed**, which is the opposite of "we hold nothing" and renders differently.

    ⚠️ `summary.workers_without_address` is the honest uncertainty in `orphaned`: a worker whose address
    we never recorded cannot be matched to its licence, so it is the upper bound on how many orphan
    verdicts could be wrong. `summary.enriched` false means no licence could be assessed for staleness
    at all on the last pass.

    Unpaginated on purpose — this is the list of everything we are billed for, and a page-one view of a
    bill is how an unrecognised charge stays unrecognised. Requires staff + `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VendorLicenceList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | VendorLicenceList | None:
    """Vendor IP licences we are billed for, with an orphan verdict each (staff).

     Every IP licence held at a vendor, as the **vendor** reports it, joined to the worker it belongs to
    and classified: `matched`, `orphaned` (we pay and no worker has that address), `stale` (a worker has
    it but the vendor has not heard from the box), `double_paid` (an unused account-level key seat
    already covers this box) or `unknown`.

    ⛔ Three fields are deliberately nullable and must not be rendered as zero or false. `last_seen_at`
    is null when the vendor's enrichment surface does not report it — that is *unknown*, never "never
    checked in", and no licence is judged `stale` from a null. `billable` is null when the surface did
    not say, which is not `false`. `summary.last_reconciled_at` is null when reconciliation has **never
    completed**, which is the opposite of "we hold nothing" and renders differently.

    ⚠️ `summary.workers_without_address` is the honest uncertainty in `orphaned`: a worker whose address
    we never recorded cannot be matched to its licence, so it is the upper bound on how many orphan
    verdicts could be wrong. `summary.enriched` false means no licence could be assessed for staleness
    at all on the last pass.

    Unpaginated on purpose — this is the list of everything we are billed for, and a page-one view of a
    bill is how an unrecognised charge stays unrecognised. Requires staff + `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VendorLicenceList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | VendorLicenceList]:
    """Vendor IP licences we are billed for, with an orphan verdict each (staff).

     Every IP licence held at a vendor, as the **vendor** reports it, joined to the worker it belongs to
    and classified: `matched`, `orphaned` (we pay and no worker has that address), `stale` (a worker has
    it but the vendor has not heard from the box), `double_paid` (an unused account-level key seat
    already covers this box) or `unknown`.

    ⛔ Three fields are deliberately nullable and must not be rendered as zero or false. `last_seen_at`
    is null when the vendor's enrichment surface does not report it — that is *unknown*, never "never
    checked in", and no licence is judged `stale` from a null. `billable` is null when the surface did
    not say, which is not `false`. `summary.last_reconciled_at` is null when reconciliation has **never
    completed**, which is the opposite of "we hold nothing" and renders differently.

    ⚠️ `summary.workers_without_address` is the honest uncertainty in `orphaned`: a worker whose address
    we never recorded cannot be matched to its licence, so it is the upper bound on how many orphan
    verdicts could be wrong. `summary.enriched` false means no licence could be assessed for staleness
    at all on the last pass.

    Unpaginated on purpose — this is the list of everything we are billed for, and a page-one view of a
    bill is how an unrecognised charge stays unrecognised. Requires staff + `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VendorLicenceList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | VendorLicenceList | None:
    """Vendor IP licences we are billed for, with an orphan verdict each (staff).

     Every IP licence held at a vendor, as the **vendor** reports it, joined to the worker it belongs to
    and classified: `matched`, `orphaned` (we pay and no worker has that address), `stale` (a worker has
    it but the vendor has not heard from the box), `double_paid` (an unused account-level key seat
    already covers this box) or `unknown`.

    ⛔ Three fields are deliberately nullable and must not be rendered as zero or false. `last_seen_at`
    is null when the vendor's enrichment surface does not report it — that is *unknown*, never "never
    checked in", and no licence is judged `stale` from a null. `billable` is null when the surface did
    not say, which is not `false`. `summary.last_reconciled_at` is null when reconciliation has **never
    completed**, which is the opposite of "we hold nothing" and renders differently.

    ⚠️ `summary.workers_without_address` is the honest uncertainty in `orphaned`: a worker whose address
    we never recorded cannot be matched to its licence, so it is the upper bound on how many orphan
    verdicts could be wrong. `summary.enriched` false means no licence could be assessed for staleness
    at all on the last pass.

    Unpaginated on purpose — this is the list of everything we are billed for, and a page-one view of a
    bill is how an unrecognised charge stays unrecognised. Requires staff + `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VendorLicenceList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
