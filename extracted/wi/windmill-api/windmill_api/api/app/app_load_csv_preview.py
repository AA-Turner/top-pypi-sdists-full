from http import HTTPStatus
from typing import Any, Dict, Optional, Union

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...types import UNSET, Response, Unset


def _get_kwargs(
    workspace: str,
    path: str,
    *,
    file_key: str,
    offset: Union[Unset, None, float] = UNSET,
    limit: Union[Unset, None, float] = UNSET,
    sort_col: Union[Unset, None, str] = UNSET,
    sort_desc: Union[Unset, None, bool] = UNSET,
    search_col: Union[Unset, None, str] = UNSET,
    search_term: Union[Unset, None, str] = UNSET,
    storage: Union[Unset, None, str] = UNSET,
    csv_separator: Union[Unset, None, str] = UNSET,
    csv_has_header: Union[Unset, None, bool] = UNSET,
    filters: Union[Unset, None, str] = UNSET,
    sig: Union[Unset, None, str] = UNSET,
    exp: Union[Unset, None, str] = UNSET,
) -> Dict[str, Any]:
    pass

    params: Dict[str, Any] = {}
    params["file_key"] = file_key

    params["offset"] = offset

    params["limit"] = limit

    params["sort_col"] = sort_col

    params["sort_desc"] = sort_desc

    params["search_col"] = search_col

    params["search_term"] = search_term

    params["storage"] = storage

    params["csv_separator"] = csv_separator

    params["csv_has_header"] = csv_has_header

    params["filters"] = filters

    params["sig"] = sig

    params["exp"] = exp

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    return {
        "method": "get",
        "url": "/w/{workspace}/apps_u/load_csv_preview/{path}".format(
            workspace=workspace,
            path=path,
        ),
        "params": params,
    }


def _parse_response(*, client: Union[AuthenticatedClient, Client], response: httpx.Response) -> Optional[Any]:
    if response.status_code == HTTPStatus.OK:
        return None
    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: Union[AuthenticatedClient, Client], response: httpx.Response) -> Response[Any]:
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
    file_key: str,
    offset: Union[Unset, None, float] = UNSET,
    limit: Union[Unset, None, float] = UNSET,
    sort_col: Union[Unset, None, str] = UNSET,
    sort_desc: Union[Unset, None, bool] = UNSET,
    search_col: Union[Unset, None, str] = UNSET,
    search_term: Union[Unset, None, str] = UNSET,
    storage: Union[Unset, None, str] = UNSET,
    csv_separator: Union[Unset, None, str] = UNSET,
    csv_has_header: Union[Unset, None, bool] = UNSET,
    filters: Union[Unset, None, str] = UNSET,
    sig: Union[Unset, None, str] = UNSET,
    exp: Union[Unset, None, str] = UNSET,
) -> Response[Any]:
    """Load a preview of a csv file on-behalf of the app author (deployed app)

    Args:
        workspace (str):
        path (str):
        file_key (str):
        offset (Union[Unset, None, float]):
        limit (Union[Unset, None, float]):
        sort_col (Union[Unset, None, str]):
        sort_desc (Union[Unset, None, bool]):
        search_col (Union[Unset, None, str]):
        search_term (Union[Unset, None, str]):
        storage (Union[Unset, None, str]):
        csv_separator (Union[Unset, None, str]):
        csv_has_header (Union[Unset, None, bool]):
        filters (Union[Unset, None, str]):
        sig (Union[Unset, None, str]):
        exp (Union[Unset, None, str]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        workspace=workspace,
        path=path,
        file_key=file_key,
        offset=offset,
        limit=limit,
        sort_col=sort_col,
        sort_desc=sort_desc,
        search_col=search_col,
        search_term=search_term,
        storage=storage,
        csv_separator=csv_separator,
        csv_has_header=csv_has_header,
        filters=filters,
        sig=sig,
        exp=exp,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


async def asyncio_detailed(
    workspace: str,
    path: str,
    *,
    client: Union[AuthenticatedClient, Client],
    file_key: str,
    offset: Union[Unset, None, float] = UNSET,
    limit: Union[Unset, None, float] = UNSET,
    sort_col: Union[Unset, None, str] = UNSET,
    sort_desc: Union[Unset, None, bool] = UNSET,
    search_col: Union[Unset, None, str] = UNSET,
    search_term: Union[Unset, None, str] = UNSET,
    storage: Union[Unset, None, str] = UNSET,
    csv_separator: Union[Unset, None, str] = UNSET,
    csv_has_header: Union[Unset, None, bool] = UNSET,
    filters: Union[Unset, None, str] = UNSET,
    sig: Union[Unset, None, str] = UNSET,
    exp: Union[Unset, None, str] = UNSET,
) -> Response[Any]:
    """Load a preview of a csv file on-behalf of the app author (deployed app)

    Args:
        workspace (str):
        path (str):
        file_key (str):
        offset (Union[Unset, None, float]):
        limit (Union[Unset, None, float]):
        sort_col (Union[Unset, None, str]):
        sort_desc (Union[Unset, None, bool]):
        search_col (Union[Unset, None, str]):
        search_term (Union[Unset, None, str]):
        storage (Union[Unset, None, str]):
        csv_separator (Union[Unset, None, str]):
        csv_has_header (Union[Unset, None, bool]):
        filters (Union[Unset, None, str]):
        sig (Union[Unset, None, str]):
        exp (Union[Unset, None, str]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        workspace=workspace,
        path=path,
        file_key=file_key,
        offset=offset,
        limit=limit,
        sort_col=sort_col,
        sort_desc=sort_desc,
        search_col=search_col,
        search_term=search_term,
        storage=storage,
        csv_separator=csv_separator,
        csv_has_header=csv_has_header,
        filters=filters,
        sig=sig,
        exp=exp,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)
