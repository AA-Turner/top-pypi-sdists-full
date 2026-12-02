from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_word_press_sites_health import ListWordPressSitesHealth
from ...models.list_word_press_sites_response_200 import ListWordPressSitesResponse200
from ...models.word_press_update_state import WordPressUpdateState
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    product_line: str | Unset = UNSET,
    deploy_target: str | Unset = UNSET,
    update_state: WordPressUpdateState | Unset = UNSET,
    group: UUID | Unset = UNSET,
    needs_attention: bool | Unset = UNSET,
    health: ListWordPressSitesHealth | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["q"] = q

    params["product_line"] = product_line

    params["deploy_target"] = deploy_target

    json_update_state: str | Unset = UNSET
    if not isinstance(update_state, Unset):
        json_update_state = update_state.value

    params["update_state"] = json_update_state

    json_group: str | Unset = UNSET
    if not isinstance(group, Unset):
        json_group = str(group)
    params["group"] = json_group

    params["needs_attention"] = needs_attention

    json_health: str | Unset = UNSET
    if not isinstance(health, Unset):
        json_health = health.value

    params["health"] = json_health

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/wordpress/sites",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListWordPressSitesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListWordPressSitesResponse200.from_dict(response.json())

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
) -> Response[Error | ListWordPressSitesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    product_line: str | Unset = UNSET,
    deploy_target: str | Unset = UNSET,
    update_state: WordPressUpdateState | Unset = UNSET,
    group: UUID | Unset = UNSET,
    needs_attention: bool | Unset = UNSET,
    health: ListWordPressSitesHealth | Unset = UNSET,
) -> Response[Error | ListWordPressSitesResponse200]:
    """List every WordPress site the caller owns, across all product lines.

     The fleet manager's list: every `wordpress` or `woocommerce` site in the caller's tenancy subtree,
    on every product line and every deploy target (own fleet, managed shared, managed cloud,
    CloudLinux), with each one's stored WordPress posture.

    ⛔ **This endpoint never calls a vendor**, however stale a row is. Collecting is
    `refreshWordPressSite`, an explicit act; a row that has never been collected reports `update_state:
    unknown` with a null `snapshot`, and the client renders that as *"not checked yet"* — **never** as
    "up to date". Those are different sentences and a customer acts differently on each.

    `update_state` and `needs_attention` are applied **after** pagination, because the state is derived
    from four snapshot columns with an explicit precedence and re-expressing that precedence in SQL
    would give this list and `getWordPressFleetOverview` two implementations of one rule. A filtered
    page can therefore be short; the totals come from the overview, which counts everything.

    Requires `sites.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset):
        q (str | Unset):
        product_line (str | Unset):
        deploy_target (str | Unset):
        update_state (WordPressUpdateState | Unset): ⛔⛔ **`unknown` is a real member and must
            never be rendered as `current`.** *"We have not looked"* and *"you are up to date"* are
            different statements, and a manager that collapses them tells somebody their unpatched
            estate is fine. It covers two cases: nothing has ever been collected for the site, and the
            platform declined to say whether core is latest.

            `core` outranks `components` when both are waiting — core carries the security fixes.
            `not_installed` is a WordPress site with no WordPress on it: a half-finished provision or
            a wiped document root, which is actionable and is not "no updates".
        group (UUID | Unset):
        needs_attention (bool | Unset):
        health (ListWordPressSitesHealth | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListWordPressSitesResponse200]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        q=q,
        product_line=product_line,
        deploy_target=deploy_target,
        update_state=update_state,
        group=group,
        needs_attention=needs_attention,
        health=health,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    product_line: str | Unset = UNSET,
    deploy_target: str | Unset = UNSET,
    update_state: WordPressUpdateState | Unset = UNSET,
    group: UUID | Unset = UNSET,
    needs_attention: bool | Unset = UNSET,
    health: ListWordPressSitesHealth | Unset = UNSET,
) -> Error | ListWordPressSitesResponse200 | None:
    """List every WordPress site the caller owns, across all product lines.

     The fleet manager's list: every `wordpress` or `woocommerce` site in the caller's tenancy subtree,
    on every product line and every deploy target (own fleet, managed shared, managed cloud,
    CloudLinux), with each one's stored WordPress posture.

    ⛔ **This endpoint never calls a vendor**, however stale a row is. Collecting is
    `refreshWordPressSite`, an explicit act; a row that has never been collected reports `update_state:
    unknown` with a null `snapshot`, and the client renders that as *"not checked yet"* — **never** as
    "up to date". Those are different sentences and a customer acts differently on each.

    `update_state` and `needs_attention` are applied **after** pagination, because the state is derived
    from four snapshot columns with an explicit precedence and re-expressing that precedence in SQL
    would give this list and `getWordPressFleetOverview` two implementations of one rule. A filtered
    page can therefore be short; the totals come from the overview, which counts everything.

    Requires `sites.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset):
        q (str | Unset):
        product_line (str | Unset):
        deploy_target (str | Unset):
        update_state (WordPressUpdateState | Unset): ⛔⛔ **`unknown` is a real member and must
            never be rendered as `current`.** *"We have not looked"* and *"you are up to date"* are
            different statements, and a manager that collapses them tells somebody their unpatched
            estate is fine. It covers two cases: nothing has ever been collected for the site, and the
            platform declined to say whether core is latest.

            `core` outranks `components` when both are waiting — core carries the security fixes.
            `not_installed` is a WordPress site with no WordPress on it: a half-finished provision or
            a wiped document root, which is actionable and is not "no updates".
        group (UUID | Unset):
        needs_attention (bool | Unset):
        health (ListWordPressSitesHealth | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListWordPressSitesResponse200
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        q=q,
        product_line=product_line,
        deploy_target=deploy_target,
        update_state=update_state,
        group=group,
        needs_attention=needs_attention,
        health=health,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    product_line: str | Unset = UNSET,
    deploy_target: str | Unset = UNSET,
    update_state: WordPressUpdateState | Unset = UNSET,
    group: UUID | Unset = UNSET,
    needs_attention: bool | Unset = UNSET,
    health: ListWordPressSitesHealth | Unset = UNSET,
) -> Response[Error | ListWordPressSitesResponse200]:
    """List every WordPress site the caller owns, across all product lines.

     The fleet manager's list: every `wordpress` or `woocommerce` site in the caller's tenancy subtree,
    on every product line and every deploy target (own fleet, managed shared, managed cloud,
    CloudLinux), with each one's stored WordPress posture.

    ⛔ **This endpoint never calls a vendor**, however stale a row is. Collecting is
    `refreshWordPressSite`, an explicit act; a row that has never been collected reports `update_state:
    unknown` with a null `snapshot`, and the client renders that as *"not checked yet"* — **never** as
    "up to date". Those are different sentences and a customer acts differently on each.

    `update_state` and `needs_attention` are applied **after** pagination, because the state is derived
    from four snapshot columns with an explicit precedence and re-expressing that precedence in SQL
    would give this list and `getWordPressFleetOverview` two implementations of one rule. A filtered
    page can therefore be short; the totals come from the overview, which counts everything.

    Requires `sites.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset):
        q (str | Unset):
        product_line (str | Unset):
        deploy_target (str | Unset):
        update_state (WordPressUpdateState | Unset): ⛔⛔ **`unknown` is a real member and must
            never be rendered as `current`.** *"We have not looked"* and *"you are up to date"* are
            different statements, and a manager that collapses them tells somebody their unpatched
            estate is fine. It covers two cases: nothing has ever been collected for the site, and the
            platform declined to say whether core is latest.

            `core` outranks `components` when both are waiting — core carries the security fixes.
            `not_installed` is a WordPress site with no WordPress on it: a half-finished provision or
            a wiped document root, which is actionable and is not "no updates".
        group (UUID | Unset):
        needs_attention (bool | Unset):
        health (ListWordPressSitesHealth | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListWordPressSitesResponse200]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        q=q,
        product_line=product_line,
        deploy_target=deploy_target,
        update_state=update_state,
        group=group,
        needs_attention=needs_attention,
        health=health,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    product_line: str | Unset = UNSET,
    deploy_target: str | Unset = UNSET,
    update_state: WordPressUpdateState | Unset = UNSET,
    group: UUID | Unset = UNSET,
    needs_attention: bool | Unset = UNSET,
    health: ListWordPressSitesHealth | Unset = UNSET,
) -> Error | ListWordPressSitesResponse200 | None:
    """List every WordPress site the caller owns, across all product lines.

     The fleet manager's list: every `wordpress` or `woocommerce` site in the caller's tenancy subtree,
    on every product line and every deploy target (own fleet, managed shared, managed cloud,
    CloudLinux), with each one's stored WordPress posture.

    ⛔ **This endpoint never calls a vendor**, however stale a row is. Collecting is
    `refreshWordPressSite`, an explicit act; a row that has never been collected reports `update_state:
    unknown` with a null `snapshot`, and the client renders that as *"not checked yet"* — **never** as
    "up to date". Those are different sentences and a customer acts differently on each.

    `update_state` and `needs_attention` are applied **after** pagination, because the state is derived
    from four snapshot columns with an explicit precedence and re-expressing that precedence in SQL
    would give this list and `getWordPressFleetOverview` two implementations of one rule. A filtered
    page can therefore be short; the totals come from the overview, which counts everything.

    Requires `sites.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset):
        q (str | Unset):
        product_line (str | Unset):
        deploy_target (str | Unset):
        update_state (WordPressUpdateState | Unset): ⛔⛔ **`unknown` is a real member and must
            never be rendered as `current`.** *"We have not looked"* and *"you are up to date"* are
            different statements, and a manager that collapses them tells somebody their unpatched
            estate is fine. It covers two cases: nothing has ever been collected for the site, and the
            platform declined to say whether core is latest.

            `core` outranks `components` when both are waiting — core carries the security fixes.
            `not_installed` is a WordPress site with no WordPress on it: a half-finished provision or
            a wiped document root, which is actionable and is not "no updates".
        group (UUID | Unset):
        needs_attention (bool | Unset):
        health (ListWordPressSitesHealth | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListWordPressSitesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            org_id=org_id,
            q=q,
            product_line=product_line,
            deploy_target=deploy_target,
            update_state=update_state,
            group=group,
            needs_attention=needs_attention,
            health=health,
        )
    ).parsed
