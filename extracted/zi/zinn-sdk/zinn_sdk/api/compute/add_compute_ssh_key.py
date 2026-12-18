from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_ssh_key import ComputeSshKey
from ...models.compute_ssh_key_create_request import ComputeSshKeyCreateRequest
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ComputeSshKeyCreateRequest,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/ssh-keys",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ComputeSshKey | Error | None:
    if response.status_code == 201:
        response_201 = ComputeSshKey.from_dict(response.json())

        return response_201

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeSshKey | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ComputeSshKeyCreateRequest,
    org_id: UUID | Unset = UNSET,
) -> Response[ComputeSshKey | Error]:
    """Register a public key so a future order can install it.

     The provider is asked **first** and our row is written from its answer. A row written optimistically
    and then refused by the provider is a key the customer can select in the order form and that no
    machine can be built with — the refusal arriving after payment.

    ⛔ The **public** half only. A private key is refused `422` with a sentence telling the customer to
    treat it as compromised and rotate it, rather than quietly stripped: somebody who has just pasted a
    private key needs to know they exposed it. A whole PuTTY `.ppk` (it carries `Private-Lines`) counts
    as a private key.

    ⭐ Accepted formats: the OpenSSH one-line key, an RFC 4716 `---- BEGIN SSH2 PUBLIC KEY ----` block
    (PuTTYgen "Save public key", `ssh-keygen -e`), the public part of a `.ppk`, a bare base64 body, and
    a type a phone keyboard capitalised. Each is converted to the OpenSSH line server-side and that line
    is what is stored and installed; the algorithm is read from inside the key.

    ⛔ A key already registered on the account is `422`. Key names and fingerprints are unique account-
    wide at the provider, which our tenancy cannot change, so this is a collision the screen has to
    explain rather than hide. Requires `billing.payment.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeSshKeyCreateRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeSshKey | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ComputeSshKeyCreateRequest,
    org_id: UUID | Unset = UNSET,
) -> ComputeSshKey | Error | None:
    """Register a public key so a future order can install it.

     The provider is asked **first** and our row is written from its answer. A row written optimistically
    and then refused by the provider is a key the customer can select in the order form and that no
    machine can be built with — the refusal arriving after payment.

    ⛔ The **public** half only. A private key is refused `422` with a sentence telling the customer to
    treat it as compromised and rotate it, rather than quietly stripped: somebody who has just pasted a
    private key needs to know they exposed it. A whole PuTTY `.ppk` (it carries `Private-Lines`) counts
    as a private key.

    ⭐ Accepted formats: the OpenSSH one-line key, an RFC 4716 `---- BEGIN SSH2 PUBLIC KEY ----` block
    (PuTTYgen "Save public key", `ssh-keygen -e`), the public part of a `.ppk`, a bare base64 body, and
    a type a phone keyboard capitalised. Each is converted to the OpenSSH line server-side and that line
    is what is stored and installed; the algorithm is read from inside the key.

    ⛔ A key already registered on the account is `422`. Key names and fingerprints are unique account-
    wide at the provider, which our tenancy cannot change, so this is a collision the screen has to
    explain rather than hide. Requires `billing.payment.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeSshKeyCreateRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeSshKey | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ComputeSshKeyCreateRequest,
    org_id: UUID | Unset = UNSET,
) -> Response[ComputeSshKey | Error]:
    """Register a public key so a future order can install it.

     The provider is asked **first** and our row is written from its answer. A row written optimistically
    and then refused by the provider is a key the customer can select in the order form and that no
    machine can be built with — the refusal arriving after payment.

    ⛔ The **public** half only. A private key is refused `422` with a sentence telling the customer to
    treat it as compromised and rotate it, rather than quietly stripped: somebody who has just pasted a
    private key needs to know they exposed it. A whole PuTTY `.ppk` (it carries `Private-Lines`) counts
    as a private key.

    ⭐ Accepted formats: the OpenSSH one-line key, an RFC 4716 `---- BEGIN SSH2 PUBLIC KEY ----` block
    (PuTTYgen "Save public key", `ssh-keygen -e`), the public part of a `.ppk`, a bare base64 body, and
    a type a phone keyboard capitalised. Each is converted to the OpenSSH line server-side and that line
    is what is stored and installed; the algorithm is read from inside the key.

    ⛔ A key already registered on the account is `422`. Key names and fingerprints are unique account-
    wide at the provider, which our tenancy cannot change, so this is a collision the screen has to
    explain rather than hide. Requires `billing.payment.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeSshKeyCreateRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeSshKey | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ComputeSshKeyCreateRequest,
    org_id: UUID | Unset = UNSET,
) -> ComputeSshKey | Error | None:
    """Register a public key so a future order can install it.

     The provider is asked **first** and our row is written from its answer. A row written optimistically
    and then refused by the provider is a key the customer can select in the order form and that no
    machine can be built with — the refusal arriving after payment.

    ⛔ The **public** half only. A private key is refused `422` with a sentence telling the customer to
    treat it as compromised and rotate it, rather than quietly stripped: somebody who has just pasted a
    private key needs to know they exposed it. A whole PuTTY `.ppk` (it carries `Private-Lines`) counts
    as a private key.

    ⭐ Accepted formats: the OpenSSH one-line key, an RFC 4716 `---- BEGIN SSH2 PUBLIC KEY ----` block
    (PuTTYgen "Save public key", `ssh-keygen -e`), the public part of a `.ppk`, a bare base64 body, and
    a type a phone keyboard capitalised. Each is converted to the OpenSSH line server-side and that line
    is what is stored and installed; the algorithm is read from inside the key.

    ⛔ A key already registered on the account is `422`. Key names and fingerprints are unique account-
    wide at the provider, which our tenancy cannot change, so this is a collision the screen has to
    explain rather than hide. Requires `billing.payment.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeSshKeyCreateRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeSshKey | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
