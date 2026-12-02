from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.dunning_policy_version import DunningPolicyVersion
from ...models.error import Error
from ...models.publish_dunning_policy_version_body import PublishDunningPolicyVersionBody
from ...types import Response


def _get_kwargs(
    code: str,
    *,
    body: PublishDunningPolicyVersionBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/dunning/policies/{code}/versions".format(
            code=quote(str(code), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DunningPolicyVersion | Error | None:
    if response.status_code == 201:
        response_201 = DunningPolicyVersion.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[DunningPolicyVersion | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: PublishDunningPolicyVersionBody,
) -> Response[DunningPolicyVersion | Error]:
    """Publish a new ladder version (staff).

     Publishes `steps` as the next version and makes it the one **new** runs start on. Requires staff +
    `billing.entitlement.manage`.

    ⛔ There is no endpoint that EDITS a ladder, and that is deliberate. A run pins the version it
    started on, so every customer already climbing keeps the rules they were told about; changing a live
    version would retroactively decide that someone three days into a fourteen-day process should
    already have been suspended.

    `published_by` is taken from the authenticated principal and is never read from the body. `reason`
    is required: a version nobody can explain a year later defeats the point of keeping the history.

    **422** carries the validator's own message verbatim — it names the offending step and says what is
    wrong with it ("grace_days is 7 but the next step runs after 3 days — the customer would be told a
    deadline that is not the deadline").

    Args:
        code (str):
        body (PublishDunningPolicyVersionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DunningPolicyVersion | Error]
    """

    kwargs = _get_kwargs(
        code=code,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: PublishDunningPolicyVersionBody,
) -> DunningPolicyVersion | Error | None:
    """Publish a new ladder version (staff).

     Publishes `steps` as the next version and makes it the one **new** runs start on. Requires staff +
    `billing.entitlement.manage`.

    ⛔ There is no endpoint that EDITS a ladder, and that is deliberate. A run pins the version it
    started on, so every customer already climbing keeps the rules they were told about; changing a live
    version would retroactively decide that someone three days into a fourteen-day process should
    already have been suspended.

    `published_by` is taken from the authenticated principal and is never read from the body. `reason`
    is required: a version nobody can explain a year later defeats the point of keeping the history.

    **422** carries the validator's own message verbatim — it names the offending step and says what is
    wrong with it ("grace_days is 7 but the next step runs after 3 days — the customer would be told a
    deadline that is not the deadline").

    Args:
        code (str):
        body (PublishDunningPolicyVersionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DunningPolicyVersion | Error
    """

    return sync_detailed(
        code=code,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: PublishDunningPolicyVersionBody,
) -> Response[DunningPolicyVersion | Error]:
    """Publish a new ladder version (staff).

     Publishes `steps` as the next version and makes it the one **new** runs start on. Requires staff +
    `billing.entitlement.manage`.

    ⛔ There is no endpoint that EDITS a ladder, and that is deliberate. A run pins the version it
    started on, so every customer already climbing keeps the rules they were told about; changing a live
    version would retroactively decide that someone three days into a fourteen-day process should
    already have been suspended.

    `published_by` is taken from the authenticated principal and is never read from the body. `reason`
    is required: a version nobody can explain a year later defeats the point of keeping the history.

    **422** carries the validator's own message verbatim — it names the offending step and says what is
    wrong with it ("grace_days is 7 but the next step runs after 3 days — the customer would be told a
    deadline that is not the deadline").

    Args:
        code (str):
        body (PublishDunningPolicyVersionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DunningPolicyVersion | Error]
    """

    kwargs = _get_kwargs(
        code=code,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: PublishDunningPolicyVersionBody,
) -> DunningPolicyVersion | Error | None:
    """Publish a new ladder version (staff).

     Publishes `steps` as the next version and makes it the one **new** runs start on. Requires staff +
    `billing.entitlement.manage`.

    ⛔ There is no endpoint that EDITS a ladder, and that is deliberate. A run pins the version it
    started on, so every customer already climbing keeps the rules they were told about; changing a live
    version would retroactively decide that someone three days into a fourteen-day process should
    already have been suspended.

    `published_by` is taken from the authenticated principal and is never read from the body. `reason`
    is required: a version nobody can explain a year later defeats the point of keeping the history.

    **422** carries the validator's own message verbatim — it names the offending step and says what is
    wrong with it ("grace_days is 7 but the next step runs after 3 days — the customer would be told a
    deadline that is not the deadline").

    Args:
        code (str):
        body (PublishDunningPolicyVersionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DunningPolicyVersion | Error
    """

    return (
        await asyncio_detailed(
            code=code,
            client=client,
            body=body,
        )
    ).parsed
