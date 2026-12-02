import datetime
from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_ai_model_catalogue_change_list import AdminAiModelCatalogueChangeList
from ...models.error import Error
from ...models.list_admin_ai_model_catalogue_changes_simulation import ListAdminAiModelCatalogueChangesSimulation
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    before: datetime.datetime | Unset = UNSET,
    simulation: ListAdminAiModelCatalogueChangesSimulation | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_before: str | Unset = UNSET
    if not isinstance(before, Unset):
        json_before = before.isoformat()
    params["before"] = json_before

    json_simulation: str | Unset = UNSET
    if not isinstance(simulation, Unset):
        json_simulation = simulation.value

    params["simulation"] = json_simulation

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/ai/model-catalogue/changes",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminAiModelCatalogueChangeList | Error | None:
    if response.status_code == 200:
        response_200 = AdminAiModelCatalogueChangeList.from_dict(response.json())

        return response_200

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
) -> Response[AdminAiModelCatalogueChangeList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    before: datetime.datetime | Unset = UNSET,
    simulation: ListAdminAiModelCatalogueChangesSimulation | Unset = UNSET,
) -> Response[AdminAiModelCatalogueChangeList | Error]:
    """The AI model catalogue's change log, newest first (staff).

     One line per transition: a model added, retiring (and why), removed, listed again, a price change, a
    model held back because nothing can price it, saved choices moved, a provider whose list could not
    be read (with its failure class), and each signed release. Pages of 100; pass `next_before` back as
    `before`. Requires staff + `plans.view`.

    Args:
        before (datetime.datetime | Unset):
        simulation (ListAdminAiModelCatalogueChangesSimulation | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminAiModelCatalogueChangeList | Error]
    """

    kwargs = _get_kwargs(
        before=before,
        simulation=simulation,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    before: datetime.datetime | Unset = UNSET,
    simulation: ListAdminAiModelCatalogueChangesSimulation | Unset = UNSET,
) -> AdminAiModelCatalogueChangeList | Error | None:
    """The AI model catalogue's change log, newest first (staff).

     One line per transition: a model added, retiring (and why), removed, listed again, a price change, a
    model held back because nothing can price it, saved choices moved, a provider whose list could not
    be read (with its failure class), and each signed release. Pages of 100; pass `next_before` back as
    `before`. Requires staff + `plans.view`.

    Args:
        before (datetime.datetime | Unset):
        simulation (ListAdminAiModelCatalogueChangesSimulation | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminAiModelCatalogueChangeList | Error
    """

    return sync_detailed(
        client=client,
        before=before,
        simulation=simulation,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    before: datetime.datetime | Unset = UNSET,
    simulation: ListAdminAiModelCatalogueChangesSimulation | Unset = UNSET,
) -> Response[AdminAiModelCatalogueChangeList | Error]:
    """The AI model catalogue's change log, newest first (staff).

     One line per transition: a model added, retiring (and why), removed, listed again, a price change, a
    model held back because nothing can price it, saved choices moved, a provider whose list could not
    be read (with its failure class), and each signed release. Pages of 100; pass `next_before` back as
    `before`. Requires staff + `plans.view`.

    Args:
        before (datetime.datetime | Unset):
        simulation (ListAdminAiModelCatalogueChangesSimulation | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminAiModelCatalogueChangeList | Error]
    """

    kwargs = _get_kwargs(
        before=before,
        simulation=simulation,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    before: datetime.datetime | Unset = UNSET,
    simulation: ListAdminAiModelCatalogueChangesSimulation | Unset = UNSET,
) -> AdminAiModelCatalogueChangeList | Error | None:
    """The AI model catalogue's change log, newest first (staff).

     One line per transition: a model added, retiring (and why), removed, listed again, a price change, a
    model held back because nothing can price it, saved choices moved, a provider whose list could not
    be read (with its failure class), and each signed release. Pages of 100; pass `next_before` back as
    `before`. Requires staff + `plans.view`.

    Args:
        before (datetime.datetime | Unset):
        simulation (ListAdminAiModelCatalogueChangesSimulation | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminAiModelCatalogueChangeList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            before=before,
            simulation=simulation,
        )
    ).parsed
