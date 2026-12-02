from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_platform_capacity_response_200 import GetPlatformCapacityResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/platform/capacity",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetPlatformCapacityResponse200 | None:
    if response.status_code == 200:
        response_200 = GetPlatformCapacityResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetPlatformCapacityResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetPlatformCapacityResponse200]:
    """Disk and memory headroom for every volume and workload (staff).

     Every PersistentVolumeClaim's disk and every pod's memory against the limit it will be killed at,
    fullest first. Requires staff + `platform.observability.read`.

    **This is the LOOK, not a second alerting layer.** `ZinnVolumeFillingUp` already pages at 80% full
    and `ZinnWorkloadMemoryCritical` at 95% of a memory limit - what did not exist was any way to SEE a
    volume at 79%, so the first thing anyone ever learned about capacity was a page. The thresholds are
    returned in the payload rather than re-typed in the console, so this screen and the rule that wakes
    somebody up cannot disagree.

    **`available: false` is a real answer and is not "nothing is full".** A cluster always has mounted
    volumes and always has pods with memory limits, so zero series means the kubelet or kube-state-
    metrics is not being scraped - a monitoring failure wearing the costume of spare capacity. The field
    is separate from the lists precisely so an empty table can never render as a clean bill of health.

    **Read-only on purpose.** There is no resize action: a volume grown from a console is a snowflake
    change Terraform does not know about and reverts on the next apply. Looking at capacity and changing
    it are two different authorities.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetPlatformCapacityResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetPlatformCapacityResponse200 | None:
    """Disk and memory headroom for every volume and workload (staff).

     Every PersistentVolumeClaim's disk and every pod's memory against the limit it will be killed at,
    fullest first. Requires staff + `platform.observability.read`.

    **This is the LOOK, not a second alerting layer.** `ZinnVolumeFillingUp` already pages at 80% full
    and `ZinnWorkloadMemoryCritical` at 95% of a memory limit - what did not exist was any way to SEE a
    volume at 79%, so the first thing anyone ever learned about capacity was a page. The thresholds are
    returned in the payload rather than re-typed in the console, so this screen and the rule that wakes
    somebody up cannot disagree.

    **`available: false` is a real answer and is not "nothing is full".** A cluster always has mounted
    volumes and always has pods with memory limits, so zero series means the kubelet or kube-state-
    metrics is not being scraped - a monitoring failure wearing the costume of spare capacity. The field
    is separate from the lists precisely so an empty table can never render as a clean bill of health.

    **Read-only on purpose.** There is no resize action: a volume grown from a console is a snowflake
    change Terraform does not know about and reverts on the next apply. Looking at capacity and changing
    it are two different authorities.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetPlatformCapacityResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetPlatformCapacityResponse200]:
    """Disk and memory headroom for every volume and workload (staff).

     Every PersistentVolumeClaim's disk and every pod's memory against the limit it will be killed at,
    fullest first. Requires staff + `platform.observability.read`.

    **This is the LOOK, not a second alerting layer.** `ZinnVolumeFillingUp` already pages at 80% full
    and `ZinnWorkloadMemoryCritical` at 95% of a memory limit - what did not exist was any way to SEE a
    volume at 79%, so the first thing anyone ever learned about capacity was a page. The thresholds are
    returned in the payload rather than re-typed in the console, so this screen and the rule that wakes
    somebody up cannot disagree.

    **`available: false` is a real answer and is not "nothing is full".** A cluster always has mounted
    volumes and always has pods with memory limits, so zero series means the kubelet or kube-state-
    metrics is not being scraped - a monitoring failure wearing the costume of spare capacity. The field
    is separate from the lists precisely so an empty table can never render as a clean bill of health.

    **Read-only on purpose.** There is no resize action: a volume grown from a console is a snowflake
    change Terraform does not know about and reverts on the next apply. Looking at capacity and changing
    it are two different authorities.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetPlatformCapacityResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetPlatformCapacityResponse200 | None:
    """Disk and memory headroom for every volume and workload (staff).

     Every PersistentVolumeClaim's disk and every pod's memory against the limit it will be killed at,
    fullest first. Requires staff + `platform.observability.read`.

    **This is the LOOK, not a second alerting layer.** `ZinnVolumeFillingUp` already pages at 80% full
    and `ZinnWorkloadMemoryCritical` at 95% of a memory limit - what did not exist was any way to SEE a
    volume at 79%, so the first thing anyone ever learned about capacity was a page. The thresholds are
    returned in the payload rather than re-typed in the console, so this screen and the rule that wakes
    somebody up cannot disagree.

    **`available: false` is a real answer and is not "nothing is full".** A cluster always has mounted
    volumes and always has pods with memory limits, so zero series means the kubelet or kube-state-
    metrics is not being scraped - a monitoring failure wearing the costume of spare capacity. The field
    is separate from the lists precisely so an empty table can never render as a clean bill of health.

    **Read-only on purpose.** There is no resize action: a volume grown from a console is a snowflake
    change Terraform does not know about and reverts on the next apply. Looking at capacity and changing
    it are two different authorities.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetPlatformCapacityResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
