from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.first_run_list import FirstRunList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    product: str | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["product"] = product

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/first-run",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | FirstRunList | None:
    if response.status_code == 200:
        response_200 = FirstRunList.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | FirstRunList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    product: str | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Response[Error | FirstRunList]:
    """Every product this organization holds, with its one next step and whether it is done.

     ⚖️ Owner 2026-10-18: *"Nothing worse than someone taking a trial for x and then ending up lost in
    the app dashboard"*. One row per held product — each live free trial, live plan subscription and
    add-on purchase — with what "set up" means for it (`kind`), the screen that does it (`next_path`,
    with the plan and line already chosen), an equal "Build it with AI" alternative where one exists,
    the guide, and whether the first success moment has happened, decided from account state on every
    call (`engine.billing.first_run`). Undone rows first, trials first. `product` (an app sign-up
    `?product=` key) adds the product the person signed up for when they hold nothing yet. `reminders`
    says whether the Overview home card and the trial banner may show for this organization (BRIEF 28:
    internal organizations only until switched on). A site or server collaborator of this organization
    (lent one site or one server) gets an empty answer (`data` empty, `all_done` true, `reminders`
    false, no conversion id): they never buy for the organization, so they are never shown its trial or
    plans.

    Args:
        org_id (UUID | Unset):
        product (str | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FirstRunList]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        product=product,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    product: str | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Error | FirstRunList | None:
    """Every product this organization holds, with its one next step and whether it is done.

     ⚖️ Owner 2026-10-18: *"Nothing worse than someone taking a trial for x and then ending up lost in
    the app dashboard"*. One row per held product — each live free trial, live plan subscription and
    add-on purchase — with what "set up" means for it (`kind`), the screen that does it (`next_path`,
    with the plan and line already chosen), an equal "Build it with AI" alternative where one exists,
    the guide, and whether the first success moment has happened, decided from account state on every
    call (`engine.billing.first_run`). Undone rows first, trials first. `product` (an app sign-up
    `?product=` key) adds the product the person signed up for when they hold nothing yet. `reminders`
    says whether the Overview home card and the trial banner may show for this organization (BRIEF 28:
    internal organizations only until switched on). A site or server collaborator of this organization
    (lent one site or one server) gets an empty answer (`data` empty, `all_done` true, `reminders`
    false, no conversion id): they never buy for the organization, so they are never shown its trial or
    plans.

    Args:
        org_id (UUID | Unset):
        product (str | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FirstRunList
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        product=product,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    product: str | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Response[Error | FirstRunList]:
    """Every product this organization holds, with its one next step and whether it is done.

     ⚖️ Owner 2026-10-18: *"Nothing worse than someone taking a trial for x and then ending up lost in
    the app dashboard"*. One row per held product — each live free trial, live plan subscription and
    add-on purchase — with what "set up" means for it (`kind`), the screen that does it (`next_path`,
    with the plan and line already chosen), an equal "Build it with AI" alternative where one exists,
    the guide, and whether the first success moment has happened, decided from account state on every
    call (`engine.billing.first_run`). Undone rows first, trials first. `product` (an app sign-up
    `?product=` key) adds the product the person signed up for when they hold nothing yet. `reminders`
    says whether the Overview home card and the trial banner may show for this organization (BRIEF 28:
    internal organizations only until switched on). A site or server collaborator of this organization
    (lent one site or one server) gets an empty answer (`data` empty, `all_done` true, `reminders`
    false, no conversion id): they never buy for the organization, so they are never shown its trial or
    plans.

    Args:
        org_id (UUID | Unset):
        product (str | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FirstRunList]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        product=product,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    product: str | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Error | FirstRunList | None:
    """Every product this organization holds, with its one next step and whether it is done.

     ⚖️ Owner 2026-10-18: *"Nothing worse than someone taking a trial for x and then ending up lost in
    the app dashboard"*. One row per held product — each live free trial, live plan subscription and
    add-on purchase — with what "set up" means for it (`kind`), the screen that does it (`next_path`,
    with the plan and line already chosen), an equal "Build it with AI" alternative where one exists,
    the guide, and whether the first success moment has happened, decided from account state on every
    call (`engine.billing.first_run`). Undone rows first, trials first. `product` (an app sign-up
    `?product=` key) adds the product the person signed up for when they hold nothing yet. `reminders`
    says whether the Overview home card and the trial banner may show for this organization (BRIEF 28:
    internal organizations only until switched on). A site or server collaborator of this organization
    (lent one site or one server) gets an empty answer (`data` empty, `all_done` true, `reminders`
    false, no conversion id): they never buy for the organization, so they are never shown its trial or
    plans.

    Args:
        org_id (UUID | Unset):
        product (str | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FirstRunList
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            product=product,
            locale=locale,
        )
    ).parsed
