from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.bulk_job_preview import BulkJobPreview
from ...models.bulk_job_request import BulkJobRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: BulkJobRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/bulk-jobs/preview",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> BulkJobPreview | Error | None:
    if response.status_code == 200:
        response_200 = BulkJobPreview.from_dict(response.json())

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
) -> Response[BulkJobPreview | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BulkJobRequest,
) -> Response[BulkJobPreview | Error]:
    """What a bulk job would do, per site, before you confirm it.

     Resolves a selection and answers **per site** whether the operation can run on it and, if not, why.

    ⭐⭐ The counts come from the *same query the job will run*, so the number you confirm cannot drift
    from the number that executes. A count computed a different way would be decoration.

    ⭐ A count alone would hide the thing that actually surprises people: six of your twelve sites may be
    on a platform with no shell and no `wp-cli`, so they physically cannot take an install. Learning
    that from the report afterwards is learning it too late, which is why `sites[]` carries a `reason`
    for every ineligible one.

    ⛔ `POST` for a **read**. Nothing is written and nothing is started. The verb is a transport
    decision: an explicit selection of several hundred site ids does not fit in a query string that
    proxies, browsers and access logs will truncate or record. Do not "correct" it to `GET`.

    Requires `sites.view`.

    Args:
        body (BulkJobRequest): A selection plus what to do with it. Shared by the preview and the
            create.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkJobPreview | Error]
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
    body: BulkJobRequest,
) -> BulkJobPreview | Error | None:
    """What a bulk job would do, per site, before you confirm it.

     Resolves a selection and answers **per site** whether the operation can run on it and, if not, why.

    ⭐⭐ The counts come from the *same query the job will run*, so the number you confirm cannot drift
    from the number that executes. A count computed a different way would be decoration.

    ⭐ A count alone would hide the thing that actually surprises people: six of your twelve sites may be
    on a platform with no shell and no `wp-cli`, so they physically cannot take an install. Learning
    that from the report afterwards is learning it too late, which is why `sites[]` carries a `reason`
    for every ineligible one.

    ⛔ `POST` for a **read**. Nothing is written and nothing is started. The verb is a transport
    decision: an explicit selection of several hundred site ids does not fit in a query string that
    proxies, browsers and access logs will truncate or record. Do not "correct" it to `GET`.

    Requires `sites.view`.

    Args:
        body (BulkJobRequest): A selection plus what to do with it. Shared by the preview and the
            create.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkJobPreview | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BulkJobRequest,
) -> Response[BulkJobPreview | Error]:
    """What a bulk job would do, per site, before you confirm it.

     Resolves a selection and answers **per site** whether the operation can run on it and, if not, why.

    ⭐⭐ The counts come from the *same query the job will run*, so the number you confirm cannot drift
    from the number that executes. A count computed a different way would be decoration.

    ⭐ A count alone would hide the thing that actually surprises people: six of your twelve sites may be
    on a platform with no shell and no `wp-cli`, so they physically cannot take an install. Learning
    that from the report afterwards is learning it too late, which is why `sites[]` carries a `reason`
    for every ineligible one.

    ⛔ `POST` for a **read**. Nothing is written and nothing is started. The verb is a transport
    decision: an explicit selection of several hundred site ids does not fit in a query string that
    proxies, browsers and access logs will truncate or record. Do not "correct" it to `GET`.

    Requires `sites.view`.

    Args:
        body (BulkJobRequest): A selection plus what to do with it. Shared by the preview and the
            create.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkJobPreview | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: BulkJobRequest,
) -> BulkJobPreview | Error | None:
    """What a bulk job would do, per site, before you confirm it.

     Resolves a selection and answers **per site** whether the operation can run on it and, if not, why.

    ⭐⭐ The counts come from the *same query the job will run*, so the number you confirm cannot drift
    from the number that executes. A count computed a different way would be decoration.

    ⭐ A count alone would hide the thing that actually surprises people: six of your twelve sites may be
    on a platform with no shell and no `wp-cli`, so they physically cannot take an install. Learning
    that from the report afterwards is learning it too late, which is why `sites[]` carries a `reason`
    for every ineligible one.

    ⛔ `POST` for a **read**. Nothing is written and nothing is started. The verb is a transport
    decision: an explicit selection of several hundred site ids does not fit in a query string that
    proxies, browsers and access logs will truncate or record. Do not "correct" it to `GET`.

    Requires `sites.view`.

    Args:
        body (BulkJobRequest): A selection plus what to do with it. Shared by the preview and the
            create.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkJobPreview | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
