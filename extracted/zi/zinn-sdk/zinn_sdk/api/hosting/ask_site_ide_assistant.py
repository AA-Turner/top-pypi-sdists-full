from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.ide_assist_answer import IdeAssistAnswer
from ...models.ide_assist_ask import IdeAssistAsk
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: IdeAssistAsk,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/ide-assist".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | IdeAssistAnswer | None:
    if response.status_code == 200:
        response_200 = IdeAssistAnswer.from_dict(response.json())

        return response_200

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
) -> Response[Error | IdeAssistAnswer]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: IdeAssistAsk,
) -> Response[Error | IdeAssistAnswer]:
    """Ask the AI assistant about one file in the site's web editor.

     Answers one request about one file, from inside the site's browser editor, and bills the model call
    to that site's organisation on the same AI meter as every other surface (their own provider key if
    they have added one, their Zinn® credit if not).

    **This is the one site endpoint family with no user session behind it, and that is deliberate.** Its
    caller is a VS Code extension running inside the customer's own CageFS jail on a hosting box, which
    cannot hold a Keycloak session. It authenticates with a **signed, site-bound, expiring grant**
    minted when the editor is opened and presented as `Authorization: Bearer <grant>`. The grant names
    the site, the organisation and the person who opened the editor; the site in it must match the site
    in the path, and the organisation is read from the grant and never from the request body, so a grant
    for one site can neither ask about another nor bill another tenant.

    The grant never reaches the customer's browser: it is held in a root-owned file on the hosting box
    and attached by the editor gate, which runs outside every jail. A missing or unreadable grant is a
    `404`, never a `401`, so this cannot be used to discover that a site exists.

    An **editing** action (`fix`, `refactor`, `complete`, `generate`) returns a `proposal`: the complete
    replacement for the region that was sent. It is a suggestion and nothing on this side applies it —
    the editor shows it as a diff and writes it only after the customer approves. A **read-only** action
    (`ask`, `explain`) never returns one, however code-shaped its answer.

    A refusal the customer should read — an exhausted allowance, a revoked provider key, a question that
    is too long, a file too large to rewrite safely — is a `422` carrying the sentence to show them and
    a code in `details[].code`, because "you are out of credit" and "we could not reach the model" are
    different facts and only one of them is theirs to fix.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (IdeAssistAsk): One request about one file, made from inside the site's web editor.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | IdeAssistAnswer]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: IdeAssistAsk,
) -> Error | IdeAssistAnswer | None:
    """Ask the AI assistant about one file in the site's web editor.

     Answers one request about one file, from inside the site's browser editor, and bills the model call
    to that site's organisation on the same AI meter as every other surface (their own provider key if
    they have added one, their Zinn® credit if not).

    **This is the one site endpoint family with no user session behind it, and that is deliberate.** Its
    caller is a VS Code extension running inside the customer's own CageFS jail on a hosting box, which
    cannot hold a Keycloak session. It authenticates with a **signed, site-bound, expiring grant**
    minted when the editor is opened and presented as `Authorization: Bearer <grant>`. The grant names
    the site, the organisation and the person who opened the editor; the site in it must match the site
    in the path, and the organisation is read from the grant and never from the request body, so a grant
    for one site can neither ask about another nor bill another tenant.

    The grant never reaches the customer's browser: it is held in a root-owned file on the hosting box
    and attached by the editor gate, which runs outside every jail. A missing or unreadable grant is a
    `404`, never a `401`, so this cannot be used to discover that a site exists.

    An **editing** action (`fix`, `refactor`, `complete`, `generate`) returns a `proposal`: the complete
    replacement for the region that was sent. It is a suggestion and nothing on this side applies it —
    the editor shows it as a diff and writes it only after the customer approves. A **read-only** action
    (`ask`, `explain`) never returns one, however code-shaped its answer.

    A refusal the customer should read — an exhausted allowance, a revoked provider key, a question that
    is too long, a file too large to rewrite safely — is a `422` carrying the sentence to show them and
    a code in `details[].code`, because "you are out of credit" and "we could not reach the model" are
    different facts and only one of them is theirs to fix.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (IdeAssistAsk): One request about one file, made from inside the site's web editor.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | IdeAssistAnswer
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: IdeAssistAsk,
) -> Response[Error | IdeAssistAnswer]:
    """Ask the AI assistant about one file in the site's web editor.

     Answers one request about one file, from inside the site's browser editor, and bills the model call
    to that site's organisation on the same AI meter as every other surface (their own provider key if
    they have added one, their Zinn® credit if not).

    **This is the one site endpoint family with no user session behind it, and that is deliberate.** Its
    caller is a VS Code extension running inside the customer's own CageFS jail on a hosting box, which
    cannot hold a Keycloak session. It authenticates with a **signed, site-bound, expiring grant**
    minted when the editor is opened and presented as `Authorization: Bearer <grant>`. The grant names
    the site, the organisation and the person who opened the editor; the site in it must match the site
    in the path, and the organisation is read from the grant and never from the request body, so a grant
    for one site can neither ask about another nor bill another tenant.

    The grant never reaches the customer's browser: it is held in a root-owned file on the hosting box
    and attached by the editor gate, which runs outside every jail. A missing or unreadable grant is a
    `404`, never a `401`, so this cannot be used to discover that a site exists.

    An **editing** action (`fix`, `refactor`, `complete`, `generate`) returns a `proposal`: the complete
    replacement for the region that was sent. It is a suggestion and nothing on this side applies it —
    the editor shows it as a diff and writes it only after the customer approves. A **read-only** action
    (`ask`, `explain`) never returns one, however code-shaped its answer.

    A refusal the customer should read — an exhausted allowance, a revoked provider key, a question that
    is too long, a file too large to rewrite safely — is a `422` carrying the sentence to show them and
    a code in `details[].code`, because "you are out of credit" and "we could not reach the model" are
    different facts and only one of them is theirs to fix.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (IdeAssistAsk): One request about one file, made from inside the site's web editor.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | IdeAssistAnswer]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: IdeAssistAsk,
) -> Error | IdeAssistAnswer | None:
    """Ask the AI assistant about one file in the site's web editor.

     Answers one request about one file, from inside the site's browser editor, and bills the model call
    to that site's organisation on the same AI meter as every other surface (their own provider key if
    they have added one, their Zinn® credit if not).

    **This is the one site endpoint family with no user session behind it, and that is deliberate.** Its
    caller is a VS Code extension running inside the customer's own CageFS jail on a hosting box, which
    cannot hold a Keycloak session. It authenticates with a **signed, site-bound, expiring grant**
    minted when the editor is opened and presented as `Authorization: Bearer <grant>`. The grant names
    the site, the organisation and the person who opened the editor; the site in it must match the site
    in the path, and the organisation is read from the grant and never from the request body, so a grant
    for one site can neither ask about another nor bill another tenant.

    The grant never reaches the customer's browser: it is held in a root-owned file on the hosting box
    and attached by the editor gate, which runs outside every jail. A missing or unreadable grant is a
    `404`, never a `401`, so this cannot be used to discover that a site exists.

    An **editing** action (`fix`, `refactor`, `complete`, `generate`) returns a `proposal`: the complete
    replacement for the region that was sent. It is a suggestion and nothing on this side applies it —
    the editor shows it as a diff and writes it only after the customer approves. A **read-only** action
    (`ask`, `explain`) never returns one, however code-shaped its answer.

    A refusal the customer should read — an exhausted allowance, a revoked provider key, a question that
    is too long, a file too large to rewrite safely — is a `422` carrying the sentence to show them and
    a code in `details[].code`, because "you are out of credit" and "we could not reach the model" are
    different facts and only one of them is theirs to fix.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (IdeAssistAsk): One request about one file, made from inside the site's web editor.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | IdeAssistAnswer
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
