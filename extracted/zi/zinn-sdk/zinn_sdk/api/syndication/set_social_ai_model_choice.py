from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.set_social_ai_model_choice_job import SetSocialAiModelChoiceJob
from ...models.social_ai_model_choice_write import SocialAiModelChoiceWrite
from ...models.social_ai_model_job import SocialAiModelJob
from ...types import UNSET, Response, Unset


def _get_kwargs(
    job: SetSocialAiModelChoiceJob,
    *,
    body: SocialAiModelChoiceWrite,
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
        "method": "put",
        "url": "/v1/syndication/ai-models/{job}".format(
            job=quote(str(job), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SocialAiModelJob | None:
    if response.status_code == 200:
        response_200 = SocialAiModelJob.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SocialAiModelJob]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    job: SetSocialAiModelChoiceJob,
    *,
    client: AuthenticatedClient | Client,
    body: SocialAiModelChoiceWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SocialAiModelJob]:
    """Save the org's model for one Social job (`auto` or a named model).

     ⛔ A named model that is not offered for the job is refused with 422 `NOT_OFFERED`, never saved.
    `use_credits_when_key_fails` is the customer's yes to run on Zinn® credits when their own key fails;
    without it a broken own key pauses. Gated on `syndication.manage`.

    Args:
        job (SetSocialAiModelChoiceJob):
        org_id (UUID | Unset):
        body (SocialAiModelChoiceWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialAiModelJob]
    """

    kwargs = _get_kwargs(
        job=job,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    job: SetSocialAiModelChoiceJob,
    *,
    client: AuthenticatedClient | Client,
    body: SocialAiModelChoiceWrite,
    org_id: UUID | Unset = UNSET,
) -> Error | SocialAiModelJob | None:
    """Save the org's model for one Social job (`auto` or a named model).

     ⛔ A named model that is not offered for the job is refused with 422 `NOT_OFFERED`, never saved.
    `use_credits_when_key_fails` is the customer's yes to run on Zinn® credits when their own key fails;
    without it a broken own key pauses. Gated on `syndication.manage`.

    Args:
        job (SetSocialAiModelChoiceJob):
        org_id (UUID | Unset):
        body (SocialAiModelChoiceWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialAiModelJob
    """

    return sync_detailed(
        job=job,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    job: SetSocialAiModelChoiceJob,
    *,
    client: AuthenticatedClient | Client,
    body: SocialAiModelChoiceWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SocialAiModelJob]:
    """Save the org's model for one Social job (`auto` or a named model).

     ⛔ A named model that is not offered for the job is refused with 422 `NOT_OFFERED`, never saved.
    `use_credits_when_key_fails` is the customer's yes to run on Zinn® credits when their own key fails;
    without it a broken own key pauses. Gated on `syndication.manage`.

    Args:
        job (SetSocialAiModelChoiceJob):
        org_id (UUID | Unset):
        body (SocialAiModelChoiceWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialAiModelJob]
    """

    kwargs = _get_kwargs(
        job=job,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    job: SetSocialAiModelChoiceJob,
    *,
    client: AuthenticatedClient | Client,
    body: SocialAiModelChoiceWrite,
    org_id: UUID | Unset = UNSET,
) -> Error | SocialAiModelJob | None:
    """Save the org's model for one Social job (`auto` or a named model).

     ⛔ A named model that is not offered for the job is refused with 422 `NOT_OFFERED`, never saved.
    `use_credits_when_key_fails` is the customer's yes to run on Zinn® credits when their own key fails;
    without it a broken own key pauses. Gated on `syndication.manage`.

    Args:
        job (SetSocialAiModelChoiceJob):
        org_id (UUID | Unset):
        body (SocialAiModelChoiceWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialAiModelJob
    """

    return (
        await asyncio_detailed(
            job=job,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
