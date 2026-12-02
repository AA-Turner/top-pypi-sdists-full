from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_catalogue import ComputeCatalogue
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    target: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["target"] = target

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["currency"] = currency

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/catalogue",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeCatalogue | Error | None:
    if response.status_code == 200:
        response_200 = ComputeCatalogue.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeCatalogue | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    target: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Response[ComputeCatalogue | Error]:
    """Get everything the server order screen is built from.

     The live provider / data-centre / machine-size matrix, merged with the tiers we actually sell.
    Nothing about a provider, a zone, a size or a stack optimisation is authored in a client: a
    combination a client invented is one the provider refuses *inside provisioning*, minutes after the
    customer chose it, where all they see is a machine that failed.

    ⛔ **Sizes carry no price, ever.** Retail price is catalogue data the customer sees on the plan; the
    provider's own figure is cost, and a cost rendered beside a size is a margin leak. Every numeric on
    a size is nullable and a null stays null — a size rendered as "0 GB RAM" reads as a broken product
    where a blank reads as "not stated", which is what it is. `spec_source` says whether the sizes came
    from the provider or, when it published none, from our own sold tiers — in which case a size id
    **is** a plan code and the two collapse at order time. `can_order` is what lets a screen say *"this
    cannot be ordered yet"* instead of rendering a button that `422`s.

    `?target=` selects the range (Zinn® Cloud by default); a target that is not a compute product is
    `404`, never a `403`. `?org_id=` is required only of a caller who belongs to more than one
    organisation, and is `422` when omitted by one who does — picking "the first org in scope" would
    configure against an arbitrary tenant. Requires `sites.view`.

    Args:
        target (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeCatalogue | Error]
    """

    kwargs = _get_kwargs(
        target=target,
        org_id=org_id,
        currency=currency,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    target: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> ComputeCatalogue | Error | None:
    """Get everything the server order screen is built from.

     The live provider / data-centre / machine-size matrix, merged with the tiers we actually sell.
    Nothing about a provider, a zone, a size or a stack optimisation is authored in a client: a
    combination a client invented is one the provider refuses *inside provisioning*, minutes after the
    customer chose it, where all they see is a machine that failed.

    ⛔ **Sizes carry no price, ever.** Retail price is catalogue data the customer sees on the plan; the
    provider's own figure is cost, and a cost rendered beside a size is a margin leak. Every numeric on
    a size is nullable and a null stays null — a size rendered as "0 GB RAM" reads as a broken product
    where a blank reads as "not stated", which is what it is. `spec_source` says whether the sizes came
    from the provider or, when it published none, from our own sold tiers — in which case a size id
    **is** a plan code and the two collapse at order time. `can_order` is what lets a screen say *"this
    cannot be ordered yet"* instead of rendering a button that `422`s.

    `?target=` selects the range (Zinn® Cloud by default); a target that is not a compute product is
    `404`, never a `403`. `?org_id=` is required only of a caller who belongs to more than one
    organisation, and is `422` when omitted by one who does — picking "the first org in scope" would
    configure against an arbitrary tenant. Requires `sites.view`.

    Args:
        target (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeCatalogue | Error
    """

    return sync_detailed(
        client=client,
        target=target,
        org_id=org_id,
        currency=currency,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    target: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Response[ComputeCatalogue | Error]:
    """Get everything the server order screen is built from.

     The live provider / data-centre / machine-size matrix, merged with the tiers we actually sell.
    Nothing about a provider, a zone, a size or a stack optimisation is authored in a client: a
    combination a client invented is one the provider refuses *inside provisioning*, minutes after the
    customer chose it, where all they see is a machine that failed.

    ⛔ **Sizes carry no price, ever.** Retail price is catalogue data the customer sees on the plan; the
    provider's own figure is cost, and a cost rendered beside a size is a margin leak. Every numeric on
    a size is nullable and a null stays null — a size rendered as "0 GB RAM" reads as a broken product
    where a blank reads as "not stated", which is what it is. `spec_source` says whether the sizes came
    from the provider or, when it published none, from our own sold tiers — in which case a size id
    **is** a plan code and the two collapse at order time. `can_order` is what lets a screen say *"this
    cannot be ordered yet"* instead of rendering a button that `422`s.

    `?target=` selects the range (Zinn® Cloud by default); a target that is not a compute product is
    `404`, never a `403`. `?org_id=` is required only of a caller who belongs to more than one
    organisation, and is `422` when omitted by one who does — picking "the first org in scope" would
    configure against an arbitrary tenant. Requires `sites.view`.

    Args:
        target (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeCatalogue | Error]
    """

    kwargs = _get_kwargs(
        target=target,
        org_id=org_id,
        currency=currency,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    target: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> ComputeCatalogue | Error | None:
    """Get everything the server order screen is built from.

     The live provider / data-centre / machine-size matrix, merged with the tiers we actually sell.
    Nothing about a provider, a zone, a size or a stack optimisation is authored in a client: a
    combination a client invented is one the provider refuses *inside provisioning*, minutes after the
    customer chose it, where all they see is a machine that failed.

    ⛔ **Sizes carry no price, ever.** Retail price is catalogue data the customer sees on the plan; the
    provider's own figure is cost, and a cost rendered beside a size is a margin leak. Every numeric on
    a size is nullable and a null stays null — a size rendered as "0 GB RAM" reads as a broken product
    where a blank reads as "not stated", which is what it is. `spec_source` says whether the sizes came
    from the provider or, when it published none, from our own sold tiers — in which case a size id
    **is** a plan code and the two collapse at order time. `can_order` is what lets a screen say *"this
    cannot be ordered yet"* instead of rendering a button that `422`s.

    `?target=` selects the range (Zinn® Cloud by default); a target that is not a compute product is
    `404`, never a `403`. `?org_id=` is required only of a caller who belongs to more than one
    organisation, and is `422` when omitted by one who does — picking "the first org in scope" would
    configure against an arbitrary tenant. Requires `sites.view`.

    Args:
        target (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeCatalogue | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            target=target,
            org_id=org_id,
            currency=currency,
        )
    ).parsed
