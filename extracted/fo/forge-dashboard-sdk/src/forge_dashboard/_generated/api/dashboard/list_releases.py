from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.error import Error
from ...models.forge import Forge
from ...models.list_releases_sort import ListReleasesSort
from ...models.list_releases_status import ListReleasesStatus
from ...models.releases import Releases
from ...types import UNSET, Unset
from typing import cast
import datetime



def _get_kwargs(
    *,
    status: ListReleasesStatus | Unset = UNSET,
    forge: Forge | Unset = UNSET,
    repository: str | Unset = UNSET,
    latest: bool | Unset = UNSET,
    published_after: datetime.datetime | Unset = UNSET,
    published_before: datetime.datetime | Unset = UNSET,
    q: str | Unset = UNSET,
    sort: ListReleasesSort | Unset = ListReleasesSort.NEWEST,
    page: int | Unset = 1,
    per_page: int | Unset = 25,

) -> dict[str, Any]:
    

    

    params: dict[str, Any] = {}

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    json_forge: str | Unset = UNSET
    if not isinstance(forge, Unset):
        json_forge = forge.value

    params["forge"] = json_forge

    params["repository"] = repository

    params["latest"] = latest

    json_published_after: str | Unset = UNSET
    if not isinstance(published_after, Unset):
        json_published_after = published_after.isoformat()
    params["publishedAfter"] = json_published_after

    json_published_before: str | Unset = UNSET
    if not isinstance(published_before, Unset):
        json_published_before = published_before.isoformat()
    params["publishedBefore"] = json_published_before

    params["q"] = q

    json_sort: str | Unset = UNSET
    if not isinstance(sort, Unset):
        json_sort = sort.value

    params["sort"] = json_sort

    params["page"] = page

    params["perPage"] = per_page


    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}


    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/v1/releases",
        "params": params,
    }


    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Error | Releases | None:
    if response.status_code == 200:
        response_200 = Releases.from_dict(response.json())



        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())



        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())



        return response_401

    if response.status_code == 500:
        response_500 = Error.from_dict(response.json())



        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[Error | Releases]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    status: ListReleasesStatus | Unset = UNSET,
    forge: Forge | Unset = UNSET,
    repository: str | Unset = UNSET,
    latest: bool | Unset = UNSET,
    published_after: datetime.datetime | Unset = UNSET,
    published_before: datetime.datetime | Unset = UNSET,
    q: str | Unset = UNSET,
    sort: ListReleasesSort | Unset = ListReleasesSort.NEWEST,
    page: int | Unset = 1,
    per_page: int | Unset = 25,

) -> Response[Error | Releases]:
    """ List the published releases of every repository

     Every published release and pre-release of the connected repositories,
    filtered, sorted and paged by the server. Drafts are never listed. A
    repository ignored for pull requests, or no longer tracked, is left out.

    The server keeps the list. It reads each repository's releases from the
    forge once, then follows the forge's webhooks, so this request never
    reads a forge. A delivery can be lost, so a GitHub repository is also
    read again every six hours, and a Forgejo one after each full
    catch-up. `summary` is the first line of text in the notes, without
    Markdown marks; the notes themselves come from
    GET /api/v1/releases/details.

    `latest` marks each repository's newest published release that isn't a
    pre-release, by publish date.

    Each figure in `counts` is over the releases the other filters leave,
    so it says how many choosing that option would list. `total` is how
    many match every filter, `all` how many there are with none.

    Args:
        status (ListReleasesStatus | Unset):
        forge (Forge | Unset):
        repository (str | Unset):
        latest (bool | Unset):
        published_after (datetime.datetime | Unset):
        published_before (datetime.datetime | Unset):
        q (str | Unset):
        sort (ListReleasesSort | Unset):  Default: ListReleasesSort.NEWEST.
        page (int | Unset):  Default: 1.
        per_page (int | Unset):  Default: 25.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Releases]
     """


    kwargs = _get_kwargs(
        status=status,
forge=forge,
repository=repository,
latest=latest,
published_after=published_after,
published_before=published_before,
q=q,
sort=sort,
page=page,
per_page=per_page,

    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)

def sync(
    *,
    client: AuthenticatedClient,
    status: ListReleasesStatus | Unset = UNSET,
    forge: Forge | Unset = UNSET,
    repository: str | Unset = UNSET,
    latest: bool | Unset = UNSET,
    published_after: datetime.datetime | Unset = UNSET,
    published_before: datetime.datetime | Unset = UNSET,
    q: str | Unset = UNSET,
    sort: ListReleasesSort | Unset = ListReleasesSort.NEWEST,
    page: int | Unset = 1,
    per_page: int | Unset = 25,

) -> Error | Releases | None:
    """ List the published releases of every repository

     Every published release and pre-release of the connected repositories,
    filtered, sorted and paged by the server. Drafts are never listed. A
    repository ignored for pull requests, or no longer tracked, is left out.

    The server keeps the list. It reads each repository's releases from the
    forge once, then follows the forge's webhooks, so this request never
    reads a forge. A delivery can be lost, so a GitHub repository is also
    read again every six hours, and a Forgejo one after each full
    catch-up. `summary` is the first line of text in the notes, without
    Markdown marks; the notes themselves come from
    GET /api/v1/releases/details.

    `latest` marks each repository's newest published release that isn't a
    pre-release, by publish date.

    Each figure in `counts` is over the releases the other filters leave,
    so it says how many choosing that option would list. `total` is how
    many match every filter, `all` how many there are with none.

    Args:
        status (ListReleasesStatus | Unset):
        forge (Forge | Unset):
        repository (str | Unset):
        latest (bool | Unset):
        published_after (datetime.datetime | Unset):
        published_before (datetime.datetime | Unset):
        q (str | Unset):
        sort (ListReleasesSort | Unset):  Default: ListReleasesSort.NEWEST.
        page (int | Unset):  Default: 1.
        per_page (int | Unset):  Default: 25.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Releases
     """


    return sync_detailed(
        client=client,
status=status,
forge=forge,
repository=repository,
latest=latest,
published_after=published_after,
published_before=published_before,
q=q,
sort=sort,
page=page,
per_page=per_page,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    status: ListReleasesStatus | Unset = UNSET,
    forge: Forge | Unset = UNSET,
    repository: str | Unset = UNSET,
    latest: bool | Unset = UNSET,
    published_after: datetime.datetime | Unset = UNSET,
    published_before: datetime.datetime | Unset = UNSET,
    q: str | Unset = UNSET,
    sort: ListReleasesSort | Unset = ListReleasesSort.NEWEST,
    page: int | Unset = 1,
    per_page: int | Unset = 25,

) -> Response[Error | Releases]:
    """ List the published releases of every repository

     Every published release and pre-release of the connected repositories,
    filtered, sorted and paged by the server. Drafts are never listed. A
    repository ignored for pull requests, or no longer tracked, is left out.

    The server keeps the list. It reads each repository's releases from the
    forge once, then follows the forge's webhooks, so this request never
    reads a forge. A delivery can be lost, so a GitHub repository is also
    read again every six hours, and a Forgejo one after each full
    catch-up. `summary` is the first line of text in the notes, without
    Markdown marks; the notes themselves come from
    GET /api/v1/releases/details.

    `latest` marks each repository's newest published release that isn't a
    pre-release, by publish date.

    Each figure in `counts` is over the releases the other filters leave,
    so it says how many choosing that option would list. `total` is how
    many match every filter, `all` how many there are with none.

    Args:
        status (ListReleasesStatus | Unset):
        forge (Forge | Unset):
        repository (str | Unset):
        latest (bool | Unset):
        published_after (datetime.datetime | Unset):
        published_before (datetime.datetime | Unset):
        q (str | Unset):
        sort (ListReleasesSort | Unset):  Default: ListReleasesSort.NEWEST.
        page (int | Unset):  Default: 1.
        per_page (int | Unset):  Default: 25.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Releases]
     """


    kwargs = _get_kwargs(
        status=status,
forge=forge,
repository=repository,
latest=latest,
published_after=published_after,
published_before=published_before,
q=q,
sort=sort,
page=page,
per_page=per_page,

    )

    response = await client.get_async_httpx_client().request(
        **kwargs
    )

    return _build_response(client=client, response=response)

async def asyncio(
    *,
    client: AuthenticatedClient,
    status: ListReleasesStatus | Unset = UNSET,
    forge: Forge | Unset = UNSET,
    repository: str | Unset = UNSET,
    latest: bool | Unset = UNSET,
    published_after: datetime.datetime | Unset = UNSET,
    published_before: datetime.datetime | Unset = UNSET,
    q: str | Unset = UNSET,
    sort: ListReleasesSort | Unset = ListReleasesSort.NEWEST,
    page: int | Unset = 1,
    per_page: int | Unset = 25,

) -> Error | Releases | None:
    """ List the published releases of every repository

     Every published release and pre-release of the connected repositories,
    filtered, sorted and paged by the server. Drafts are never listed. A
    repository ignored for pull requests, or no longer tracked, is left out.

    The server keeps the list. It reads each repository's releases from the
    forge once, then follows the forge's webhooks, so this request never
    reads a forge. A delivery can be lost, so a GitHub repository is also
    read again every six hours, and a Forgejo one after each full
    catch-up. `summary` is the first line of text in the notes, without
    Markdown marks; the notes themselves come from
    GET /api/v1/releases/details.

    `latest` marks each repository's newest published release that isn't a
    pre-release, by publish date.

    Each figure in `counts` is over the releases the other filters leave,
    so it says how many choosing that option would list. `total` is how
    many match every filter, `all` how many there are with none.

    Args:
        status (ListReleasesStatus | Unset):
        forge (Forge | Unset):
        repository (str | Unset):
        latest (bool | Unset):
        published_after (datetime.datetime | Unset):
        published_before (datetime.datetime | Unset):
        q (str | Unset):
        sort (ListReleasesSort | Unset):  Default: ListReleasesSort.NEWEST.
        page (int | Unset):  Default: 1.
        per_page (int | Unset):  Default: 25.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Releases
     """


    return (await asyncio_detailed(
        client=client,
status=status,
forge=forge,
repository=repository,
latest=latest,
published_after=published_after,
published_before=published_before,
q=q,
sort=sort,
page=page,
per_page=per_page,

    )).parsed
