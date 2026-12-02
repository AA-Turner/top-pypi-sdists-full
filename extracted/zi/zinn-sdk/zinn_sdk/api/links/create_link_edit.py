from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.link_edit import LinkEdit
from ...models.link_edit_request import LinkEditRequest
from ...types import Response


def _get_kwargs(
    *,
    body: LinkEditRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/link-edits",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | LinkEdit | None:
    if response.status_code == 202:
        response_202 = LinkEdit.from_dict(response.json())

        return response_202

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | LinkEdit]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: LinkEditRequest,
) -> Response[Error | LinkEdit]:
    """Change or remove a target's links across the network.

     **The one write in this feature, and the most consequential single action in the customer surface**:
    it rewrites published content on every site that links to the target. It is therefore gated on its
    own permission, `links.edit`, which `links.view` does not imply and which the `read_only` role does
    not hold.

    **Returns `202`, never the result.** Two hundred sites is minutes of work on the boxes; holding the
    request open is the uncached hot-path work CLAUDE.md 2.16 forbids. Poll `getLinkEdit` and read each
    site's outcome from `items`.

    **How the change is made.** Each item is one exact `<a>` tag on one site, replaced by a whole-site
    string replacement. That is what makes the edit *idempotent* (the second run finds nothing),
    *reversible* (`undoLinkEdit` swaps the two strings) and cheap on a large site (no post content is
    ever read back). Only the `href` — and the text, if you supply one — changes: `rel="nofollow"`,
    `target` and the theme's classes are carried through byte for byte, because for a PBN operator
    dropping a `rel` across two hundred sites is a change to what the link *does*.

    **`unlink` keeps the words.** The tag is replaced by its inner HTML, so an image link leaves the
    image and a bold anchor leaves the bold.

    **A host with no managed command is `unsupported`, not failed.** this platform exposes no shell, so
    those sites report that per item and the rest of the network still changes.

    Args:
        body (LinkEditRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LinkEdit]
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
    body: LinkEditRequest,
) -> Error | LinkEdit | None:
    """Change or remove a target's links across the network.

     **The one write in this feature, and the most consequential single action in the customer surface**:
    it rewrites published content on every site that links to the target. It is therefore gated on its
    own permission, `links.edit`, which `links.view` does not imply and which the `read_only` role does
    not hold.

    **Returns `202`, never the result.** Two hundred sites is minutes of work on the boxes; holding the
    request open is the uncached hot-path work CLAUDE.md 2.16 forbids. Poll `getLinkEdit` and read each
    site's outcome from `items`.

    **How the change is made.** Each item is one exact `<a>` tag on one site, replaced by a whole-site
    string replacement. That is what makes the edit *idempotent* (the second run finds nothing),
    *reversible* (`undoLinkEdit` swaps the two strings) and cheap on a large site (no post content is
    ever read back). Only the `href` — and the text, if you supply one — changes: `rel="nofollow"`,
    `target` and the theme's classes are carried through byte for byte, because for a PBN operator
    dropping a `rel` across two hundred sites is a change to what the link *does*.

    **`unlink` keeps the words.** The tag is replaced by its inner HTML, so an image link leaves the
    image and a bold anchor leaves the bold.

    **A host with no managed command is `unsupported`, not failed.** this platform exposes no shell, so
    those sites report that per item and the rest of the network still changes.

    Args:
        body (LinkEditRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LinkEdit
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: LinkEditRequest,
) -> Response[Error | LinkEdit]:
    """Change or remove a target's links across the network.

     **The one write in this feature, and the most consequential single action in the customer surface**:
    it rewrites published content on every site that links to the target. It is therefore gated on its
    own permission, `links.edit`, which `links.view` does not imply and which the `read_only` role does
    not hold.

    **Returns `202`, never the result.** Two hundred sites is minutes of work on the boxes; holding the
    request open is the uncached hot-path work CLAUDE.md 2.16 forbids. Poll `getLinkEdit` and read each
    site's outcome from `items`.

    **How the change is made.** Each item is one exact `<a>` tag on one site, replaced by a whole-site
    string replacement. That is what makes the edit *idempotent* (the second run finds nothing),
    *reversible* (`undoLinkEdit` swaps the two strings) and cheap on a large site (no post content is
    ever read back). Only the `href` — and the text, if you supply one — changes: `rel="nofollow"`,
    `target` and the theme's classes are carried through byte for byte, because for a PBN operator
    dropping a `rel` across two hundred sites is a change to what the link *does*.

    **`unlink` keeps the words.** The tag is replaced by its inner HTML, so an image link leaves the
    image and a bold anchor leaves the bold.

    **A host with no managed command is `unsupported`, not failed.** this platform exposes no shell, so
    those sites report that per item and the rest of the network still changes.

    Args:
        body (LinkEditRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LinkEdit]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: LinkEditRequest,
) -> Error | LinkEdit | None:
    """Change or remove a target's links across the network.

     **The one write in this feature, and the most consequential single action in the customer surface**:
    it rewrites published content on every site that links to the target. It is therefore gated on its
    own permission, `links.edit`, which `links.view` does not imply and which the `read_only` role does
    not hold.

    **Returns `202`, never the result.** Two hundred sites is minutes of work on the boxes; holding the
    request open is the uncached hot-path work CLAUDE.md 2.16 forbids. Poll `getLinkEdit` and read each
    site's outcome from `items`.

    **How the change is made.** Each item is one exact `<a>` tag on one site, replaced by a whole-site
    string replacement. That is what makes the edit *idempotent* (the second run finds nothing),
    *reversible* (`undoLinkEdit` swaps the two strings) and cheap on a large site (no post content is
    ever read back). Only the `href` — and the text, if you supply one — changes: `rel="nofollow"`,
    `target` and the theme's classes are carried through byte for byte, because for a PBN operator
    dropping a `rel` across two hundred sites is a change to what the link *does*.

    **`unlink` keeps the words.** The tag is replaced by its inner HTML, so an image link leaves the
    image and a bold anchor leaves the bold.

    **A host with no managed command is `unsupported`, not failed.** this platform exposes no shell, so
    those sites report that per item and the rest of the network still changes.

    Args:
        body (LinkEditRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LinkEdit
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
