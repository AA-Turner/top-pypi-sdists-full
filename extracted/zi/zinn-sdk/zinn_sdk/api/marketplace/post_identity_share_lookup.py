from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.post_identity_share_lookup_body import PostIdentityShareLookupBody
from ...models.post_identity_share_lookup_project import PostIdentityShareLookupProject
from ...models.post_identity_share_lookup_response_200 import PostIdentityShareLookupResponse200
from ...types import UNSET, Response


def _get_kwargs(
    *,
    body: PostIdentityShareLookupBody,
    project: PostIdentityShareLookupProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Share-Timestamp"] = str(x_share_timestamp)

    headers["X-Share-Signature"] = str(x_share_signature)

    params: dict[str, Any] = {}

    json_project = project.value
    params["project"] = json_project

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/identity-share/lookup",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | PostIdentityShareLookupResponse200 | None:
    if response.status_code == 200:
        response_200 = PostIdentityShareLookupResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = cast(Any, None)
        return response_400

    if response.status_code == 401:
        response_401 = cast(Any, None)
        return response_401

    if response.status_code == 404:
        response_404 = cast(Any, None)
        return response_404

    if response.status_code == 409:
        response_409 = cast(Any, None)
        return response_409

    if response.status_code == 413:
        response_413 = cast(Any, None)
        return response_413

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | PostIdentityShareLookupResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PostIdentityShareLookupBody,
    project: PostIdentityShareLookupProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | PostIdentityShareLookupResponse200]:
    """Zinn Hub® asks whether a V2 account with this confirmed e-mail has a verified Stripe Identity check.

     **Unauthenticated by design**, signed like `/v1/leadstore/share/verdicts` with the identity-share
    secret (timestamp, path, raw query and the hex SHA-256 of the body). A seller who verified their
    identity on V2 can carry it to Zinn Hub® (Carry-over). The body names the account only by
    `sha256(lower(trim(email)))`, never the address; the answer is the latest own, verified Stripe
    Identity check of an active, non-staff account whose CONFIRMED e-mail matches, or `{"found":
    false}`. Each `nonce` is accepted once (replay = 409). Body at most 4 KiB.

    Args:
        project (PostIdentityShareLookupProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostIdentityShareLookupBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | PostIdentityShareLookupResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        project=project,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: PostIdentityShareLookupBody,
    project: PostIdentityShareLookupProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | PostIdentityShareLookupResponse200 | None:
    """Zinn Hub® asks whether a V2 account with this confirmed e-mail has a verified Stripe Identity check.

     **Unauthenticated by design**, signed like `/v1/leadstore/share/verdicts` with the identity-share
    secret (timestamp, path, raw query and the hex SHA-256 of the body). A seller who verified their
    identity on V2 can carry it to Zinn Hub® (Carry-over). The body names the account only by
    `sha256(lower(trim(email)))`, never the address; the answer is the latest own, verified Stripe
    Identity check of an active, non-staff account whose CONFIRMED e-mail matches, or `{"found":
    false}`. Each `nonce` is accepted once (replay = 409). Body at most 4 KiB.

    Args:
        project (PostIdentityShareLookupProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostIdentityShareLookupBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | PostIdentityShareLookupResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
        project=project,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PostIdentityShareLookupBody,
    project: PostIdentityShareLookupProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | PostIdentityShareLookupResponse200]:
    """Zinn Hub® asks whether a V2 account with this confirmed e-mail has a verified Stripe Identity check.

     **Unauthenticated by design**, signed like `/v1/leadstore/share/verdicts` with the identity-share
    secret (timestamp, path, raw query and the hex SHA-256 of the body). A seller who verified their
    identity on V2 can carry it to Zinn Hub® (Carry-over). The body names the account only by
    `sha256(lower(trim(email)))`, never the address; the answer is the latest own, verified Stripe
    Identity check of an active, non-staff account whose CONFIRMED e-mail matches, or `{"found":
    false}`. Each `nonce` is accepted once (replay = 409). Body at most 4 KiB.

    Args:
        project (PostIdentityShareLookupProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostIdentityShareLookupBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | PostIdentityShareLookupResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        project=project,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PostIdentityShareLookupBody,
    project: PostIdentityShareLookupProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | PostIdentityShareLookupResponse200 | None:
    """Zinn Hub® asks whether a V2 account with this confirmed e-mail has a verified Stripe Identity check.

     **Unauthenticated by design**, signed like `/v1/leadstore/share/verdicts` with the identity-share
    secret (timestamp, path, raw query and the hex SHA-256 of the body). A seller who verified their
    identity on V2 can carry it to Zinn Hub® (Carry-over). The body names the account only by
    `sha256(lower(trim(email)))`, never the address; the answer is the latest own, verified Stripe
    Identity check of an active, non-staff account whose CONFIRMED e-mail matches, or `{"found":
    false}`. Each `nonce` is accepted once (replay = 409). Body at most 4 KiB.

    Args:
        project (PostIdentityShareLookupProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostIdentityShareLookupBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | PostIdentityShareLookupResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            project=project,
            x_share_timestamp=x_share_timestamp,
            x_share_signature=x_share_signature,
        )
    ).parsed
