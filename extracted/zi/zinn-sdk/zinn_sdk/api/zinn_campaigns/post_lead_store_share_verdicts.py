from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.post_lead_store_share_verdicts_body import PostLeadStoreShareVerdictsBody
from ...models.post_lead_store_share_verdicts_project import PostLeadStoreShareVerdictsProject
from ...models.post_lead_store_share_verdicts_response_200 import PostLeadStoreShareVerdictsResponse200
from ...types import UNSET, Response


def _get_kwargs(
    *,
    body: PostLeadStoreShareVerdictsBody,
    project: PostLeadStoreShareVerdictsProject,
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
        "url": "/v1/leadstore/share/verdicts",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | PostLeadStoreShareVerdictsResponse200 | None:
    if response.status_code == 200:
        response_200 = PostLeadStoreShareVerdictsResponse200.from_dict(response.json())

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

    if response.status_code == 413:
        response_413 = cast(Any, None)
        return response_413

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | PostLeadStoreShareVerdictsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PostLeadStoreShareVerdictsBody,
    project: PostLeadStoreShareVerdictsProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | PostLeadStoreShareVerdictsResponse200]:
    """A sister project reads and writes the shared ZeroBounce verdicts before and after checking.

     **Unauthenticated by design**, signed exactly like `/v1/leadstore/share/events` (the body hash is
    part of the signed material). One ZeroBounce verdict per address hash for all projects, so an
    address is checked once: `lookup` answers every FRESH verdict (checked in the last 90 days;
    ZeroBounce `unknown` only for 1 day), `report` writes new ones back (newest wins; a late batch never
    replaces a newer check). The report is applied BEFORE the lookup. A `bounced` contact event turns
    the verdict into `invalid`/`bounced`. Every address on the ONE suppression list is answered too
    (`suppressed: true`, never stale, beats any verdict): a bounce as `invalid`/`bounced`, any other
    reason (complaint, opt-out, reply, erasure) as `do_not_mail`/`<reason>`, so no project pays to check
    it again. Hashes are `sha256(lower(trim(address)))`; no address ever travels here. At most 5000 per
    list.

    Args:
        project (PostLeadStoreShareVerdictsProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareVerdictsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | PostLeadStoreShareVerdictsResponse200]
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
    body: PostLeadStoreShareVerdictsBody,
    project: PostLeadStoreShareVerdictsProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | PostLeadStoreShareVerdictsResponse200 | None:
    """A sister project reads and writes the shared ZeroBounce verdicts before and after checking.

     **Unauthenticated by design**, signed exactly like `/v1/leadstore/share/events` (the body hash is
    part of the signed material). One ZeroBounce verdict per address hash for all projects, so an
    address is checked once: `lookup` answers every FRESH verdict (checked in the last 90 days;
    ZeroBounce `unknown` only for 1 day), `report` writes new ones back (newest wins; a late batch never
    replaces a newer check). The report is applied BEFORE the lookup. A `bounced` contact event turns
    the verdict into `invalid`/`bounced`. Every address on the ONE suppression list is answered too
    (`suppressed: true`, never stale, beats any verdict): a bounce as `invalid`/`bounced`, any other
    reason (complaint, opt-out, reply, erasure) as `do_not_mail`/`<reason>`, so no project pays to check
    it again. Hashes are `sha256(lower(trim(address)))`; no address ever travels here. At most 5000 per
    list.

    Args:
        project (PostLeadStoreShareVerdictsProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareVerdictsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | PostLeadStoreShareVerdictsResponse200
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
    body: PostLeadStoreShareVerdictsBody,
    project: PostLeadStoreShareVerdictsProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | PostLeadStoreShareVerdictsResponse200]:
    """A sister project reads and writes the shared ZeroBounce verdicts before and after checking.

     **Unauthenticated by design**, signed exactly like `/v1/leadstore/share/events` (the body hash is
    part of the signed material). One ZeroBounce verdict per address hash for all projects, so an
    address is checked once: `lookup` answers every FRESH verdict (checked in the last 90 days;
    ZeroBounce `unknown` only for 1 day), `report` writes new ones back (newest wins; a late batch never
    replaces a newer check). The report is applied BEFORE the lookup. A `bounced` contact event turns
    the verdict into `invalid`/`bounced`. Every address on the ONE suppression list is answered too
    (`suppressed: true`, never stale, beats any verdict): a bounce as `invalid`/`bounced`, any other
    reason (complaint, opt-out, reply, erasure) as `do_not_mail`/`<reason>`, so no project pays to check
    it again. Hashes are `sha256(lower(trim(address)))`; no address ever travels here. At most 5000 per
    list.

    Args:
        project (PostLeadStoreShareVerdictsProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareVerdictsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | PostLeadStoreShareVerdictsResponse200]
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
    body: PostLeadStoreShareVerdictsBody,
    project: PostLeadStoreShareVerdictsProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | PostLeadStoreShareVerdictsResponse200 | None:
    """A sister project reads and writes the shared ZeroBounce verdicts before and after checking.

     **Unauthenticated by design**, signed exactly like `/v1/leadstore/share/events` (the body hash is
    part of the signed material). One ZeroBounce verdict per address hash for all projects, so an
    address is checked once: `lookup` answers every FRESH verdict (checked in the last 90 days;
    ZeroBounce `unknown` only for 1 day), `report` writes new ones back (newest wins; a late batch never
    replaces a newer check). The report is applied BEFORE the lookup. A `bounced` contact event turns
    the verdict into `invalid`/`bounced`. Every address on the ONE suppression list is answered too
    (`suppressed: true`, never stale, beats any verdict): a bounce as `invalid`/`bounced`, any other
    reason (complaint, opt-out, reply, erasure) as `do_not_mail`/`<reason>`, so no project pays to check
    it again. Hashes are `sha256(lower(trim(address)))`; no address ever travels here. At most 5000 per
    list.

    Args:
        project (PostLeadStoreShareVerdictsProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareVerdictsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | PostLeadStoreShareVerdictsResponse200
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
