from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import AsyncIterator

from flyte._initialize import ensure_client, get_client
from flyte.remote._common import ToJSONMixin
from flyte.syncify import syncify
from flyteidl2.auth.identity_pb2 import UserInfoRequest

from flyteplugins.union.internal.common import list_pb2

# These proto definitions live in cloud idl and have just been copied over.
from flyteplugins.union.internal.identity.app_definition_pb2 import App
from flyteplugins.union.internal.identity.app_payload_pb2 import (
    CreateAppRequest,
    DeleteAppRequest,
    GetAppRequest,
    ListAppsRequest,
    UpdateAppRequest,
)
from flyteplugins.union.internal.identity.app_service_connect import AppsServiceClient
from flyteplugins.union.internal.identity.enums_pb2 import (
    AUTHORIZATION_CODE,
    CLIENT_CREDENTIALS,
    CLIENT_SECRET_BASIC,
    CODE,
    CONSENT_METHOD_REQUIRED,
)
from flyteplugins.union.utils.auth import AppClientCredentials, encode_app_client_credentials, is_serverless_endpoint


def _bare_endpoint(endpoint: str | None) -> str:
    """Strip the scheme from the configured endpoint; API keys encode the bare hostname."""
    if not endpoint:
        raise ValueError("No endpoint configured")
    for scheme in ("https://", "http://", "dns:///"):
        if endpoint.startswith(scheme):
            return endpoint[len(scheme) :]
    return endpoint


# Zitadel issues numeric client IDs (the identity service's looksLikeZitadelUserID);
# Okta (0oa..., or the key's name) and Entra ID (GUIDs) don't.
_ZITADEL_CLIENT_ID = re.compile(r"^\d+$")


def _is_zitadel_client_id(client_id: str) -> bool:
    return bool(_ZITADEL_CLIENT_ID.match(client_id.strip()))


async def _serverless_org(client, endpoint: str) -> str | None:
    """On serverless, API keys belong to the user's own org (their user handle). None elsewhere."""
    if not is_serverless_endpoint(endpoint):
        return None
    user_info = await client.identity_service.user_info(UserInfoRequest())
    return user_info.additional_claims.fields["userhandle"].string_value


@dataclass
class ApiKey(ToJSONMixin):
    """Represents a Union API Key (OAuth Application).

    API Keys in Union are OAuth 2.0 applications that can be used for
    headless authentication. They support client credentials flow for
    machine-to-machine authentication.

    Attributes:
        pb2: The underlying protobuf App message
        organization: The organization this API key belongs to (for serverless)
        encoded_credentials: Base64-encoded credentials for UNION_API_KEY env var

    Example:
        # Create a new API key
        api_key = ApiKey.create(name="ci-pipeline")
        print(f"export FLYTE_API_KEY=\"{api_key.encoded_credentials}\"")

        # List all API keys
        for key in ApiKey.listall():
            print(f"{key.client_id}: {key.client_name}")

        # Get a specific API key
        key = ApiKey.get(client_id="my-client-id")

        # Issue a new secret for an existing API key
        key = ApiKey.rotate(client_id="ci-pipeline")

        # Delete an API key
        ApiKey.delete(client_id="my-client-id")
    """

    pb2: App
    organization: str | None = field(default=None)
    encoded_credentials: str | None = field(default=None)

    @property
    def client_id(self) -> str:
        """The OAuth client ID."""
        return self.pb2.client_id

    @property
    def client_name(self) -> str:
        """The human-readable name of the API key."""
        return self.pb2.client_name

    @property
    def client_secret(self) -> str:
        """The OAuth client secret (only available on creation or rotation)."""
        return self.pb2.client_secret

    @property
    def display_name(self) -> str:
        """The name to show for the key: its human-readable name, or the client ID if it has none.

        With the Zitadel identity provider the client ID is a generated numeric ID, so the name is
        the only way to tell keys apart.
        """
        return self.client_name or self.client_id

    def __rich_repr__(self):
        """Rich representation for table formatting."""
        yield "name", self.display_name
        yield "client_id", self.client_id
        if self.organization:
            yield "organization", self.organization

    @syncify
    @classmethod
    async def create(
        cls,
        name: str,
        *,
        redirect_uris: list[str] | None = None,
        skip_default_policy_assignments: bool = False,
    ) -> ApiKey:
        """Create a new API key.

        Args:
            name: Human-readable name for the API key
            redirect_uris: OAuth redirect URIs (defaults to localhost callback)
            skip_default_policy_assignments: If True, the server will not attach
                its default policies to the new app. The caller is responsible
                for granting access via ``flyte create assignment``.

        Returns:
            ApiKey instance with client_secret populated

        Raises:
            Exception: If API key creation fails

        Example:
            api_key = ApiKey.create(name="ci-pipeline")
            print(f"Client ID: {api_key.client_id}")
            print(f"Client Secret: {api_key.client_secret}")
            print(f"Encoded: {api_key.encoded_credentials}")
        """
        ensure_client()
        client = get_client()
        endpoint = _bare_endpoint(client.endpoint)

        svc = AppsServiceClient(**client.session_config.connect_kwargs())

        # Normalize the client name
        normalized_client_name = re.sub("[^0-9a-zA-Z]+", "-", name.lower())

        # Determine client_id and organization based on endpoint type
        org = await _serverless_org(client, endpoint)
        if org:
            tenant = endpoint.split(".")[0]
            client_id = f"{tenant}-{org}-{normalized_client_name}"
        else:
            client_id = normalized_client_name

        # Create the request
        request = CreateAppRequest(
            organization=org or "",
            client_id=client_id,
            client_name=client_id,
            grant_types=[CLIENT_CREDENTIALS, AUTHORIZATION_CODE],
            redirect_uris=redirect_uris or ["http://localhost:8080/authorization-code/callback"],
            response_types=[CODE],
            token_endpoint_auth_method=CLIENT_SECRET_BASIC,
            consent_method=CONSENT_METHOD_REQUIRED,
            skip_default_policy_assignments=skip_default_policy_assignments,
        )

        response = await svc.create(request)

        # Encode credentials for UNION_API_KEY environment variable
        encoded = encode_app_client_credentials(
            AppClientCredentials(
                endpoint=endpoint,
                client_id=response.app.client_id,
                client_secret=response.app.client_secret,
                org=org or "None",
            )
        )

        return cls(pb2=response.app, organization=org, encoded_credentials=encoded)

    @syncify
    @classmethod
    async def get(cls, client_id: str) -> ApiKey:
        """Get an API key by client ID.

        Args:
            client_id: The OAuth client ID

        Returns:
            ApiKey instance

        Raises:
            Exception: If API key not found

        Example:
            key = ApiKey.get(client_id="my-client-id")
            print(key.client_name)
        """
        ensure_client()
        client = get_client()
        svc = AppsServiceClient(**client.session_config.connect_kwargs())

        request = GetAppRequest(client_id=client_id)
        response = await svc.get(request)

        return cls(pb2=response.app)

    @syncify
    @classmethod
    async def listall(
        cls,
        *,
        limit: int = 100,
    ) -> AsyncIterator[ApiKey]:
        """List all API keys.

        Args:
            limit: Maximum number of keys to return

        Yields:
            ApiKey instances

        Example:
            for key in ApiKey.listall(limit=10):
                print(f"{key.client_id}: {key.client_name}")
        """
        ensure_client()
        client = get_client()
        svc = AppsServiceClient(**client.session_config.connect_kwargs())

        token = None
        i = 0
        while True:
            # todo: need to handle serverless
            request = ListAppsRequest(
                organization="",
                request=list_pb2.ListRequest(
                    limit=min(100, limit),
                    token=token,
                ),
            )
            response = await svc.list(request)
            token = response.token

            for app in response.apps:
                i += 1
                if i > limit:
                    return
                yield cls(pb2=app)

            if not token:
                break

    @syncify
    @classmethod
    async def delete(cls, client_id: str) -> None:
        """Delete an API key.

        Args:
            client_id: The OAuth client ID to delete

        Raises:
            Exception: If deletion fails

        Example:
            ApiKey.delete(client_id="old-ci-key")
        """
        ensure_client()
        client = get_client()
        svc = AppsServiceClient(**client.session_config.connect_kwargs())

        request = DeleteAppRequest(client_id=client_id)
        await svc.delete(request)

    @syncify
    @classmethod
    async def update(
        cls,
        client_id: str,
        *,
        client_name: str | None = None,
        redirect_uris: list[str] | None = None,
    ) -> ApiKey:
        """Update an API key.

        Args:
            client_id: The OAuth client ID to update
            client_name: New name for the API key
            redirect_uris: New redirect URIs

        Returns:
            Updated ApiKey instance

        Raises:
            Exception: If update fails

        Example:
            key = ApiKey.update(
                client_id="my-key",
                client_name="renamed-key"
            )
        """
        ensure_client()
        client = get_client()
        svc = AppsServiceClient(**client.session_config.connect_kwargs())

        # Get current app first to preserve fields not being updated
        current = await cls.get.aio(client_id)

        request = UpdateAppRequest(
            client_id=client_id,
            client_name=client_name or current.client_name,
            redirect_uris=redirect_uris or list(current.pb2.redirect_uris),
            # Preserve other fields from current app
            grant_types=list(current.pb2.grant_types),
            response_types=list(current.pb2.response_types),
            token_endpoint_auth_method=current.pb2.token_endpoint_auth_method,
        )

        response = await svc.update(request)

        return cls(pb2=response.app)

    @syncify
    @classmethod
    async def rotate(cls, client_id: str) -> ApiKey:
        """Issue a new secret for an existing API key. Only keys on Zitadel can be rotated.

        Anything that uses the old secret (CI secrets, ``FLYTE_API_KEY`` in a
        deployment) has to be updated with the new one. An old secret used in
        the last 10 minutes can keep working for up to 10 minutes after
        rotation, so rotation is not an instant revocation. The client ID, name
        and policy assignments stay the same.

        Args:
            client_id: The key's client ID or its name

        Returns:
            ApiKey instance with client_secret and encoded_credentials populated

        Raises:
            RuntimeError: If the key isn't on Zitadel (checked before anything is
                changed), or if Update returns no secret. In that case the outcome
                is unknown: the old secret may already have been replaced.

        Example:
            key = ApiKey.rotate(client_id="ci-pipeline")
            print(f"export FLYTE_API_KEY=\"{key.encoded_credentials}\"")
        """
        ensure_client()
        client = get_client()
        endpoint = _bare_endpoint(client.endpoint)
        org = await _serverless_org(client, endpoint)
        svc = AppsServiceClient(**client.session_config.connect_kwargs())

        # The identity service rotates the secret on Update. Send the key's current
        # configuration back unchanged so only the secret changes.
        current = (await svc.get(GetAppRequest(organization=org or "", client_id=client_id))).app
        if not _is_zitadel_client_id(current.client_id or client_id):
            raise RuntimeError(
                f"API key {current.client_id or client_id} isn't on Zitadel, and only Zitadel keys can be rotated. "
                "Create a new API key and delete the old one instead."
            )
        request = UpdateAppRequest(
            organization=org or "",
            client_id=current.client_id or client_id,
            client_name=current.client_name,
            redirect_uris=list(current.redirect_uris),
            grant_types=list(current.grant_types),
            response_types=list(current.response_types),
            application_type=current.application_type,
            token_endpoint_auth_method=current.token_endpoint_auth_method,
        )
        response = await svc.update(request)
        if not response.app.client_secret:
            raise RuntimeError(
                "The rotation request returned no secret, so the outcome is unknown: the old secret "
                "may already have been replaced. Rotate again to get a new secret, or create a new API key."
            )

        encoded = encode_app_client_credentials(
            AppClientCredentials(
                endpoint=endpoint,
                client_id=response.app.client_id,
                client_secret=response.app.client_secret,
                org=org or "None",
            )
        )
        return cls(pb2=response.app, organization=org, encoded_credentials=encoded)
