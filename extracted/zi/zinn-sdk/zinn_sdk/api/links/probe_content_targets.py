from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.probe_content_targets_body import ProbeContentTargetsBody
from ...models.probe_content_targets_response_200 import ProbeContentTargetsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ProbeContentTargetsBody,
    requires: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["requires"] = requires

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/content/targets/probe",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ProbeContentTargetsResponse200 | None:
    if response.status_code == 200:
        response_200 = ProbeContentTargetsResponse200.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ProbeContentTargetsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ProbeContentTargetsBody,
    requires: str | Unset = UNSET,
) -> Response[Error | ProbeContentTargetsResponse200]:
    """Re-check, for real, whether these sites can receive a post.

     Contacts each named site's CMS and stores what came back. Gated on `links.edit`, because it makes
    outbound calls to the customer's own infrastructure.

    ⛔ Bounded at 100 sites per call and run 10 at a time. A refresh over a whole estate would be a self-
    inflicted outage; the picker refreshes what is on screen.

    ⛔ A site that could not be reached comes back `unknown`, never `unsuitable`, and a credential the
    CMS refused comes back with reason `no_credential` — the site is perfectly capable and we are the
    ones who cannot get in.

    Args:
        requires (str | Unset):
        body (ProbeContentTargetsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProbeContentTargetsResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        requires=requires,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ProbeContentTargetsBody,
    requires: str | Unset = UNSET,
) -> Error | ProbeContentTargetsResponse200 | None:
    """Re-check, for real, whether these sites can receive a post.

     Contacts each named site's CMS and stores what came back. Gated on `links.edit`, because it makes
    outbound calls to the customer's own infrastructure.

    ⛔ Bounded at 100 sites per call and run 10 at a time. A refresh over a whole estate would be a self-
    inflicted outage; the picker refreshes what is on screen.

    ⛔ A site that could not be reached comes back `unknown`, never `unsuitable`, and a credential the
    CMS refused comes back with reason `no_credential` — the site is perfectly capable and we are the
    ones who cannot get in.

    Args:
        requires (str | Unset):
        body (ProbeContentTargetsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProbeContentTargetsResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
        requires=requires,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ProbeContentTargetsBody,
    requires: str | Unset = UNSET,
) -> Response[Error | ProbeContentTargetsResponse200]:
    """Re-check, for real, whether these sites can receive a post.

     Contacts each named site's CMS and stores what came back. Gated on `links.edit`, because it makes
    outbound calls to the customer's own infrastructure.

    ⛔ Bounded at 100 sites per call and run 10 at a time. A refresh over a whole estate would be a self-
    inflicted outage; the picker refreshes what is on screen.

    ⛔ A site that could not be reached comes back `unknown`, never `unsuitable`, and a credential the
    CMS refused comes back with reason `no_credential` — the site is perfectly capable and we are the
    ones who cannot get in.

    Args:
        requires (str | Unset):
        body (ProbeContentTargetsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProbeContentTargetsResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        requires=requires,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ProbeContentTargetsBody,
    requires: str | Unset = UNSET,
) -> Error | ProbeContentTargetsResponse200 | None:
    """Re-check, for real, whether these sites can receive a post.

     Contacts each named site's CMS and stores what came back. Gated on `links.edit`, because it makes
    outbound calls to the customer's own infrastructure.

    ⛔ Bounded at 100 sites per call and run 10 at a time. A refresh over a whole estate would be a self-
    inflicted outage; the picker refreshes what is on screen.

    ⛔ A site that could not be reached comes back `unknown`, never `unsuitable`, and a credential the
    CMS refused comes back with reason `no_credential` — the site is perfectly capable and we are the
    ones who cannot get in.

    Args:
        requires (str | Unset):
        body (ProbeContentTargetsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProbeContentTargetsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            requires=requires,
        )
    ).parsed
