from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.start_container_domain_one_step_body import StartContainerDomainOneStepBody
from ...models.start_container_domain_one_step_response_200 import StartContainerDomainOneStepResponse200
from ...types import Response


def _get_kwargs(
    app_id: UUID,
    *,
    body: StartContainerDomainOneStepBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/containers/{app_id}/domains/one-step".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StartContainerDomainOneStepResponse200 | None:
    if response.status_code == 200:
        response_200 = StartContainerDomainOneStepResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = Error.from_dict(response.json())

        return response_402

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | StartContainerDomainOneStepResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: StartContainerDomainOneStepBody,
) -> Response[Error | StartContainerDomainOneStepResponse200]:
    """Add a hostname to this app and find out how its DNS record gets made.

     ZDQ-06b-DC. Gated on `hosting.deploy.manage`. Adds the hostname to the app's domains, then asks the
    domain's DNS host whether it supports Domain Connect with our template. `one_step` true = send the
    person to `apply_url`: they sign in at their own DNS host and approve the record. `one_step` false =
    the person adds `record` by hand; `provider` and `control_panel_url` name the DNS host when it is
    known. Neither answer says the record exists: the domain's own status does. The free plan answers
    402. A repeat call is safe.

    Args:
        app_id (UUID):
        body (StartContainerDomainOneStepBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartContainerDomainOneStepResponse200]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: StartContainerDomainOneStepBody,
) -> Error | StartContainerDomainOneStepResponse200 | None:
    """Add a hostname to this app and find out how its DNS record gets made.

     ZDQ-06b-DC. Gated on `hosting.deploy.manage`. Adds the hostname to the app's domains, then asks the
    domain's DNS host whether it supports Domain Connect with our template. `one_step` true = send the
    person to `apply_url`: they sign in at their own DNS host and approve the record. `one_step` false =
    the person adds `record` by hand; `provider` and `control_panel_url` name the DNS host when it is
    known. Neither answer says the record exists: the domain's own status does. The free plan answers
    402. A repeat call is safe.

    Args:
        app_id (UUID):
        body (StartContainerDomainOneStepBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartContainerDomainOneStepResponse200
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: StartContainerDomainOneStepBody,
) -> Response[Error | StartContainerDomainOneStepResponse200]:
    """Add a hostname to this app and find out how its DNS record gets made.

     ZDQ-06b-DC. Gated on `hosting.deploy.manage`. Adds the hostname to the app's domains, then asks the
    domain's DNS host whether it supports Domain Connect with our template. `one_step` true = send the
    person to `apply_url`: they sign in at their own DNS host and approve the record. `one_step` false =
    the person adds `record` by hand; `provider` and `control_panel_url` name the DNS host when it is
    known. Neither answer says the record exists: the domain's own status does. The free plan answers
    402. A repeat call is safe.

    Args:
        app_id (UUID):
        body (StartContainerDomainOneStepBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartContainerDomainOneStepResponse200]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: StartContainerDomainOneStepBody,
) -> Error | StartContainerDomainOneStepResponse200 | None:
    """Add a hostname to this app and find out how its DNS record gets made.

     ZDQ-06b-DC. Gated on `hosting.deploy.manage`. Adds the hostname to the app's domains, then asks the
    domain's DNS host whether it supports Domain Connect with our template. `one_step` true = send the
    person to `apply_url`: they sign in at their own DNS host and approve the record. `one_step` false =
    the person adds `record` by hand; `provider` and `control_panel_url` name the DNS host when it is
    known. Neither answer says the record exists: the domain's own status does. The free plan answers
    402. A repeat call is safe.

    Args:
        app_id (UUID):
        body (StartContainerDomainOneStepBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartContainerDomainOneStepResponse200
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            body=body,
        )
    ).parsed
