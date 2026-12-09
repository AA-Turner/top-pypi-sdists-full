from http import HTTPStatus
from typing import Any, Dict, Optional, Union

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.get_app_embed_token_by_path_response_200 import GetAppEmbedTokenByPathResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    workspace: str,
    path: str,
    *,
    sdk_consent: Union[Unset, None, bool] = UNSET,
    isolate: Union[Unset, None, bool] = UNSET,
) -> Dict[str, Any]:
    pass

    params: Dict[str, Any] = {}
    params["sdk_consent"] = sdk_consent

    params["isolate"] = isolate

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    return {
        "method": "get",
        "url": "/w/{workspace}/apps/embed_token/p/{path}".format(
            workspace=workspace,
            path=path,
        ),
        "params": params,
    }


def _parse_response(
    *, client: Union[AuthenticatedClient, Client], response: httpx.Response
) -> Optional[GetAppEmbedTokenByPathResponse200]:
    if response.status_code == HTTPStatus.OK:
        response_200 = GetAppEmbedTokenByPathResponse200.from_dict(response.json())

        return response_200
    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: Union[AuthenticatedClient, Client], response: httpx.Response
) -> Response[GetAppEmbedTokenByPathResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    workspace: str,
    path: str,
    *,
    client: Union[AuthenticatedClient, Client],
    sdk_consent: Union[Unset, None, bool] = UNSET,
    isolate: Union[Unset, None, bool] = UNSET,
) -> Response[GetAppEmbedTokenByPathResponse200]:
    """get app embed token by path

    Args:
        workspace (str):
        path (str):
        sdk_consent (Union[Unset, None, bool]):
        isolate (Union[Unset, None, bool]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[GetAppEmbedTokenByPathResponse200]
    """

    kwargs = _get_kwargs(
        workspace=workspace,
        path=path,
        sdk_consent=sdk_consent,
        isolate=isolate,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    workspace: str,
    path: str,
    *,
    client: Union[AuthenticatedClient, Client],
    sdk_consent: Union[Unset, None, bool] = UNSET,
    isolate: Union[Unset, None, bool] = UNSET,
) -> Optional[GetAppEmbedTokenByPathResponse200]:
    """get app embed token by path

    Args:
        workspace (str):
        path (str):
        sdk_consent (Union[Unset, None, bool]):
        isolate (Union[Unset, None, bool]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        GetAppEmbedTokenByPathResponse200
    """

    return sync_detailed(
        workspace=workspace,
        path=path,
        client=client,
        sdk_consent=sdk_consent,
        isolate=isolate,
    ).parsed


async def asyncio_detailed(
    workspace: str,
    path: str,
    *,
    client: Union[AuthenticatedClient, Client],
    sdk_consent: Union[Unset, None, bool] = UNSET,
    isolate: Union[Unset, None, bool] = UNSET,
) -> Response[GetAppEmbedTokenByPathResponse200]:
    """get app embed token by path

    Args:
        workspace (str):
        path (str):
        sdk_consent (Union[Unset, None, bool]):
        isolate (Union[Unset, None, bool]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[GetAppEmbedTokenByPathResponse200]
    """

    kwargs = _get_kwargs(
        workspace=workspace,
        path=path,
        sdk_consent=sdk_consent,
        isolate=isolate,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    workspace: str,
    path: str,
    *,
    client: Union[AuthenticatedClient, Client],
    sdk_consent: Union[Unset, None, bool] = UNSET,
    isolate: Union[Unset, None, bool] = UNSET,
) -> Optional[GetAppEmbedTokenByPathResponse200]:
    """get app embed token by path

    Args:
        workspace (str):
        path (str):
        sdk_consent (Union[Unset, None, bool]):
        isolate (Union[Unset, None, bool]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        GetAppEmbedTokenByPathResponse200
    """

    return (
        await asyncio_detailed(
            workspace=workspace,
            path=path,
            client=client,
            sdk_consent=sdk_consent,
            isolate=isolate,
        )
    ).parsed
