from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_feature_flag import AdminFeatureFlag
from ...models.error import Error
from ...models.feature_flag_write import FeatureFlagWrite
from ...types import Response


def _get_kwargs(
    key: str,
    *,
    body: FeatureFlagWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/feature-flags/{key}".format(
            key=quote(str(key), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminFeatureFlag | Error | None:
    if response.status_code == 200:
        response_200 = AdminFeatureFlag.from_dict(response.json())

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
) -> Response[AdminFeatureFlag | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    key: str,
    *,
    client: AuthenticatedClient | Client,
    body: FeatureFlagWrite,
) -> Response[AdminFeatureFlag | Error]:
    """Switch a flag on or off, for everyone or for one organisation.

     ⛔⛔ Variant percentages must add up to 100 and the vendor does NOT enforce it. A 50/40 split silently
    assigns the missing 10% to nobody, so a tenth of the estate is in the experiment and in no arm — and
    the report still renders, with a denominator that is quietly wrong.

    ⛔ `disabled_orgs` wins over everything, including `enabled_orgs` and the rollout. Requires staff +
    `analytics.manage`.

    Args:
        key (str):
        body (FeatureFlagWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminFeatureFlag | Error]
    """

    kwargs = _get_kwargs(
        key=key,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    key: str,
    *,
    client: AuthenticatedClient | Client,
    body: FeatureFlagWrite,
) -> AdminFeatureFlag | Error | None:
    """Switch a flag on or off, for everyone or for one organisation.

     ⛔⛔ Variant percentages must add up to 100 and the vendor does NOT enforce it. A 50/40 split silently
    assigns the missing 10% to nobody, so a tenth of the estate is in the experiment and in no arm — and
    the report still renders, with a denominator that is quietly wrong.

    ⛔ `disabled_orgs` wins over everything, including `enabled_orgs` and the rollout. Requires staff +
    `analytics.manage`.

    Args:
        key (str):
        body (FeatureFlagWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminFeatureFlag | Error
    """

    return sync_detailed(
        key=key,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    key: str,
    *,
    client: AuthenticatedClient | Client,
    body: FeatureFlagWrite,
) -> Response[AdminFeatureFlag | Error]:
    """Switch a flag on or off, for everyone or for one organisation.

     ⛔⛔ Variant percentages must add up to 100 and the vendor does NOT enforce it. A 50/40 split silently
    assigns the missing 10% to nobody, so a tenth of the estate is in the experiment and in no arm — and
    the report still renders, with a denominator that is quietly wrong.

    ⛔ `disabled_orgs` wins over everything, including `enabled_orgs` and the rollout. Requires staff +
    `analytics.manage`.

    Args:
        key (str):
        body (FeatureFlagWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminFeatureFlag | Error]
    """

    kwargs = _get_kwargs(
        key=key,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    key: str,
    *,
    client: AuthenticatedClient | Client,
    body: FeatureFlagWrite,
) -> AdminFeatureFlag | Error | None:
    """Switch a flag on or off, for everyone or for one organisation.

     ⛔⛔ Variant percentages must add up to 100 and the vendor does NOT enforce it. A 50/40 split silently
    assigns the missing 10% to nobody, so a tenth of the estate is in the experiment and in no arm — and
    the report still renders, with a denominator that is quietly wrong.

    ⛔ `disabled_orgs` wins over everything, including `enabled_orgs` and the rollout. Requires staff +
    `analytics.manage`.

    Args:
        key (str):
        body (FeatureFlagWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminFeatureFlag | Error
    """

    return (
        await asyncio_detailed(
            key=key,
            client=client,
            body=body,
        )
    ).parsed
