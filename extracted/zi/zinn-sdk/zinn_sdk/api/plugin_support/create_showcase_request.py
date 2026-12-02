from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.plugin_support_discarded import PluginSupportDiscarded
from ...models.showcase_request_created import ShowcaseRequestCreated
from ...models.showcase_request_input import ShowcaseRequestInput
from ...types import Response


def _get_kwargs(
    *,
    body: ShowcaseRequestInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/plugin-support/showcase",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PluginSupportDiscarded | ShowcaseRequestCreated | None:
    if response.status_code == 201:
        response_201 = ShowcaseRequestCreated.from_dict(response.json())

        return response_201

    if response.status_code == 202:
        response_202 = PluginSupportDiscarded.from_dict(response.json())

        return response_202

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
) -> Response[Error | PluginSupportDiscarded | ShowcaseRequestCreated]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ShowcaseRequestInput,
) -> Response[Error | PluginSupportDiscarded | ShowcaseRequestCreated]:
    """Ask for a site to be shown on a product website's showcase page.

     The "Get featured" form on `pagebuildersandwich.com/showcase/` (owner, 2026-10-05: *"Yes, opt-in and
    reviewed"*). Anonymous, from the visitor's browser. `consent` must be literally `true`: the visitor
    ticked the box agreeing that the site, its name, the description and a screenshot may be shown
    publicly.

    Files a `showcase` ticket in the plugin-support inbox (the sender gets the standard confirmation
    e-mail in their language) and a `pending` entry. The filing (the ticket's language detection and
    translation take seconds) runs on the platform worker (`ShowcaseIntakeWorkflow`), so the `201`
    answers at once with the ticket handle the worker files under; when Temporal cannot take it the
    request files it itself. ⛔ Nothing is public until a member of staff approves it
    (`adminApproveShowcaseEntry`) and its screenshot has been taken.

    Spam controls, the same as the product websites' support form: a fail-closed per-IP budget (5/hour)
    charged before the body is parsed, the `website` honeypot (`202`, nothing stored), then the per-e-
    mail ticket budget (5/hour). CORS: the product-website origins listed on
    `createPluginSupportTicket`.

    Args:
        body (ShowcaseRequestInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginSupportDiscarded | ShowcaseRequestCreated]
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
    body: ShowcaseRequestInput,
) -> Error | PluginSupportDiscarded | ShowcaseRequestCreated | None:
    """Ask for a site to be shown on a product website's showcase page.

     The "Get featured" form on `pagebuildersandwich.com/showcase/` (owner, 2026-10-05: *"Yes, opt-in and
    reviewed"*). Anonymous, from the visitor's browser. `consent` must be literally `true`: the visitor
    ticked the box agreeing that the site, its name, the description and a screenshot may be shown
    publicly.

    Files a `showcase` ticket in the plugin-support inbox (the sender gets the standard confirmation
    e-mail in their language) and a `pending` entry. The filing (the ticket's language detection and
    translation take seconds) runs on the platform worker (`ShowcaseIntakeWorkflow`), so the `201`
    answers at once with the ticket handle the worker files under; when Temporal cannot take it the
    request files it itself. ⛔ Nothing is public until a member of staff approves it
    (`adminApproveShowcaseEntry`) and its screenshot has been taken.

    Spam controls, the same as the product websites' support form: a fail-closed per-IP budget (5/hour)
    charged before the body is parsed, the `website` honeypot (`202`, nothing stored), then the per-e-
    mail ticket budget (5/hour). CORS: the product-website origins listed on
    `createPluginSupportTicket`.

    Args:
        body (ShowcaseRequestInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginSupportDiscarded | ShowcaseRequestCreated
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ShowcaseRequestInput,
) -> Response[Error | PluginSupportDiscarded | ShowcaseRequestCreated]:
    """Ask for a site to be shown on a product website's showcase page.

     The "Get featured" form on `pagebuildersandwich.com/showcase/` (owner, 2026-10-05: *"Yes, opt-in and
    reviewed"*). Anonymous, from the visitor's browser. `consent` must be literally `true`: the visitor
    ticked the box agreeing that the site, its name, the description and a screenshot may be shown
    publicly.

    Files a `showcase` ticket in the plugin-support inbox (the sender gets the standard confirmation
    e-mail in their language) and a `pending` entry. The filing (the ticket's language detection and
    translation take seconds) runs on the platform worker (`ShowcaseIntakeWorkflow`), so the `201`
    answers at once with the ticket handle the worker files under; when Temporal cannot take it the
    request files it itself. ⛔ Nothing is public until a member of staff approves it
    (`adminApproveShowcaseEntry`) and its screenshot has been taken.

    Spam controls, the same as the product websites' support form: a fail-closed per-IP budget (5/hour)
    charged before the body is parsed, the `website` honeypot (`202`, nothing stored), then the per-e-
    mail ticket budget (5/hour). CORS: the product-website origins listed on
    `createPluginSupportTicket`.

    Args:
        body (ShowcaseRequestInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginSupportDiscarded | ShowcaseRequestCreated]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ShowcaseRequestInput,
) -> Error | PluginSupportDiscarded | ShowcaseRequestCreated | None:
    """Ask for a site to be shown on a product website's showcase page.

     The "Get featured" form on `pagebuildersandwich.com/showcase/` (owner, 2026-10-05: *"Yes, opt-in and
    reviewed"*). Anonymous, from the visitor's browser. `consent` must be literally `true`: the visitor
    ticked the box agreeing that the site, its name, the description and a screenshot may be shown
    publicly.

    Files a `showcase` ticket in the plugin-support inbox (the sender gets the standard confirmation
    e-mail in their language) and a `pending` entry. The filing (the ticket's language detection and
    translation take seconds) runs on the platform worker (`ShowcaseIntakeWorkflow`), so the `201`
    answers at once with the ticket handle the worker files under; when Temporal cannot take it the
    request files it itself. ⛔ Nothing is public until a member of staff approves it
    (`adminApproveShowcaseEntry`) and its screenshot has been taken.

    Spam controls, the same as the product websites' support form: a fail-closed per-IP budget (5/hour)
    charged before the body is parsed, the `website` honeypot (`202`, nothing stored), then the per-e-
    mail ticket budget (5/hour). CORS: the product-website origins listed on
    `createPluginSupportTicket`.

    Args:
        body (ShowcaseRequestInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginSupportDiscarded | ShowcaseRequestCreated
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
