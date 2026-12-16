"""
The Client module contains the main classes used to interact with the Arraylake service.
For asyncio interaction, use the #AsyncClient. For regular, non-async interaction, use the #Client.

**Example usage:**

```python
from arraylake import Client
client = Client()
repo = client.get_repo("my-org/my-repo")

# an org's iceberg catalog holds its namespaces: "<namespace>.<table>"
catalog = client.get_iceberg("my-org")
table = catalog.load_table("my-tables.measurements")
```
"""

# mypy: disable-error-code="name-defined"
from __future__ import annotations

import asyncio
import warnings
from collections.abc import AsyncGenerator, Awaitable, Callable, Generator, Iterable, Mapping
from datetime import UTC
from functools import partial
from typing import TYPE_CHECKING, Literal
from urllib.parse import urlparse
from uuid import UUID

import icechunk
from icechunk import IcechunkError, RepositoryConfig
from icechunk import Repository as IcechunkRepository

from arraylake._credential_cache import CredentialCacheKey, get_or_refresh, populate
from arraylake.asyn import async_gather_tasks, asyncio_run, sync
from arraylake.compute.services import AsyncComputeClient, ComputeClient
from arraylake.compute.types import ServiceType
from arraylake.config import config as arraylake_config
from arraylake.config import default_service_uri, default_token
from arraylake.credentials import (
    _check_auth_method_is_supported,
    _get_hmac_credentials,
    _is_r2_bucket,
    _is_web_identity_bucket,
    _use_anonymous_credentials,
    _use_delegated_credentials,
    _use_hmac_credentials,
)
from arraylake.display.repolist import RepoList
from arraylake.exceptions import BucketNotFoundError
from arraylake.log_util import get_logger
from arraylake.metastore import HttpMetastore, HttpMetastoreConfig
from arraylake.obstore import maybe_get_credential_provider
from arraylake.repos.icechunk.storage import (
    _get_credential_type,
    _get_icechunk_storage_obj,
    apply_bucket_repo_config,
)
from arraylake.repos.icechunk.virtual import (
    create_virtual_chunk_container,
    forbid_unsafe_virtual_bucket_configs,
    forbid_unsafe_virtual_chunk_containers,
    get_icechunk_container_credentials,
    reject_unresolvable_vccs,
    warn_authorize_virtual_chunk_access_method_deprecated,
    warn_if_authorize_virtual_chunk_access_passed,
)
from arraylake.token import get_auth_handler, get_fresh_id_token, has_token_file
from arraylake.types import (
    ICECHUNK_ANY_CREDENTIAL,
    URI,
    ApiClientResponse,
    Author,
    AzureCredentials,
    BucketNickname,
    BucketPrefix,
    BucketResponse,
    DatasetFilter,
    ExplicitVirtualChunkAccessPolicyResponse,
    GSCredentials,
    IcebergNamespaceResponse,
    IcebergNamespaceSort,
    IcebergTableSort,
    IcebergTableSummaryResponse,
    NewBucket,
    OpenRepoResponse,
    OptimizationConfig,
    OrgActions,
    OrgAndRepoName,
    OrgName,
    OrgResponse,
    Platform,
    RepoActions,
    RepoClaimBody,
    RepoKind,
    RepoMetadataT,
    RepoName,
    RepoOperationMode,
    RepoOperationStatusResponse,
    RepoSubscribeBody,
    RepoVisibility,
    S3Credentials,
    StorageOptions,
    SubscriptionType,
    TempCredentials,
    VirtualChunkCredentials,
    validate_name,
    validate_org_and_repo_name,
)
from arraylake.types import Repo as RepoModel

if TYPE_CHECKING:
    import obstore as obs
    import openeo
    import zax_client
    from pyiceberg.catalog.rest import RestCatalog

logger = get_logger(__name__)

# The compute NLB listener that doorman routes zax on, shared with Flight SQL.
ZAX_PORT = 32010

_VALID_NAME = r"(\w[\w\.\-_]+)"


def _parse_org_and_repo(org_and_repo: OrgAndRepoName) -> tuple[OrgName, RepoName]:
    validate_org_and_repo_name(org_and_repo)
    parts = org_and_repo.split("/")
    return (parts[0], parts[1])


def _repo_status_text(headline: str, status: RepoOperationStatusResponse) -> str:
    until = f" until {status.estimated_end_time}" if status.estimated_end_time else ""
    reason = f" {status.message}" if status.message else ""
    return f"{headline}{until}.{reason}"


def _validate_service_uri(service_uri: str) -> None:
    if not service_uri.startswith("http"):
        raise ValueError("service uri must start with http")


def _vcap_visibility(visibility: RepoVisibility | None, public: bool | None) -> RepoVisibility | None:
    if public is None:
        return visibility
    if visibility is not None:
        raise ValueError("Pass visibility or public, not both.")
    # stacklevel 3 points at the caller of the public client method.
    warnings.warn("`public` is deprecated. Pass `visibility` instead.", DeprecationWarning, stacklevel=3)
    return RepoVisibility.AUTHENTICATED_PUBLIC if public else RepoVisibility.PRIVATE


class AsyncClient:
    """Asyncio Client for interacting with ArrayLake

    Args:
        service_uri:
            [Optional] The service URI to target.
        token:
            [Optional] API token for service account authentication.
        cache_credentials:
            [Optional] When True (default), delegated bucket credentials are
            served from a process-wide cache so all consumers in a worker
            share one in-flight refresh per ``(auth, target, access)``. Set
            to False for server-side contexts that should not retain
            credentials in memory — every call hits the server.
    """

    _service_uri: str | None
    token: str | None
    _cache_credentials: bool

    def __init__(self, service_uri: str | None = None, token: str | None = None, cache_credentials: bool = True) -> None:
        if service_uri is not None:
            _validate_service_uri(service_uri)

        self._service_uri = service_uri

        # A blank token (e.g. ARRAYLAKE_TOKEN="") means "not set": fall back to the configured token or cached login.
        token = (token or "").strip() or default_token()

        if token is not None and (not token.startswith("ema_") and not token.startswith("ey")):
            # Ignore telling the user they can use JWT tokens, shhhh
            raise ValueError("Invalid token provided. Tokens must start with ema_ or be a JWT token.")

        self.token = token
        self._cache_credentials = cache_credentials
        self._refresh_urls: dict[CredentialCacheKey, str] = {}

    @property
    def service_uri(self) -> str:
        """
        The service URI to target.

        If a URI was explicitly set in the client constructor it uses that, else it uses the global config,
        and if not set there it defaults to ``https://api.earthmover.io``.
        """
        if self._service_uri is not None:
            api_endpoint = self._service_uri
        else:
            api_endpoint = default_service_uri()

        _validate_service_uri(api_endpoint)

        return api_endpoint

    def __repr__(self):
        return f"arraylake.AsyncClient(service_uri='{self.service_uri}')"

    def _metastore_config(self, org: OrgName, *, anonymous: bool) -> HttpMetastoreConfig:
        validate_name(org, entity="org")
        return HttpMetastoreConfig(self.service_uri, org, self.token, anonymous=anonymous)

    def _metastore_for_org(self, org: OrgName) -> HttpMetastore:
        return HttpMetastore(self._metastore_config(org, anonymous=False))

    def _metastore(self, config: HttpMetastoreConfig) -> HttpMetastore:
        return HttpMetastore(config) if config.anonymous else self._metastore_for_org(config.org)

    def _is_anonymous(self) -> bool:
        """No token and no token file. A malformed token file is not anonymous: it raises on use."""
        return self.token is None and not has_token_file(self.service_uri)

    def _read_metastore_config(self, org: OrgName) -> HttpMetastoreConfig:
        """The auth mode for reading one repo, decided once when it is opened and kept by its refresh functions."""
        return self._metastore_config(org, anonymous=self._is_anonymous())

    async def list_repos(self, org: OrgName, filter_metadata: RepoMetadataT | None = None, include_ghosts: bool = False) -> RepoList:
        """List all repositories for the specified org

        Args:
            org: Name of the org
            filter_metadata: Optional metadata to filter the repos by.
                If provided, only repos with the specified metadata will be returned.
                Filtering is inclusive and will return repos that match all of the provided metadata.
            include_ghosts: Also return soft-deleted repos still within their
                recovery grace period (deleted_at set, cleanup not yet started).
        """

        mstore = self._metastore_for_org(org)
        repo_models = await mstore.list_databases(filter_metadata, include_ghosts=include_ghosts)
        return RepoList(repo_models, org=org)

    async def list_repos_paginated(
        self,
        org: OrgName,
        filter_metadata: RepoMetadataT | None = None,
        page_size: int = 50,
        include_ghosts: bool = False,
    ) -> AsyncGenerator[RepoModel, None]:
        """List repositories for the specified org, yielding results page by page.

        This is a generator that lazily fetches pages from the server.

        Args:
            org: Name of the org
            filter_metadata: Optional metadata to filter the repos by.
            page_size: Number of repos per page.
            include_ghosts: Also return soft-deleted repos still within their
                recovery grace period.

        Yields:
            Repo objects one at a time, fetching pages as needed.
        """
        mstore = self._metastore_for_org(org)
        page = 1
        while True:
            result = await mstore.list_databases_page(
                filter_metadata=filter_metadata,
                page=page,
                size=page_size,
                include_ghosts=include_ghosts,
            )
            for repo in result.items:
                yield repo
            if result.page >= result.pages:
                break
            page += 1

    async def get_orgs(self) -> list[OrgResponse]:
        """List all organizations for the authenticated user.

        Returns:
            List of OrgResponse objects for all orgs the user belongs to
        """
        mstore = HttpMetastore(HttpMetastoreConfig(self.service_uri, "", self.token))
        return await mstore.get_orgs()

    async def list_orgs(self) -> list[OrgResponse]:
        """List all organizations for the authenticated user. Alias of #get_orgs.

        Returns:
            List of OrgResponse objects for all orgs the user belongs to
        """
        return await self.get_orgs()

    def _credential_cache_key(
        self,
        *,
        scope: Literal["repo", "bucket", "vcc"],
        org: OrgName,
        identifier: str,
        platform: str,
        access: Literal["read", "write"] = "read",
        anonymous: bool,
    ) -> CredentialCacheKey:
        return CredentialCacheKey(
            api_url=self.service_uri,
            auth_key=hash((self.token, anonymous)),
            scope=scope,
            org=org,
            identifier=identifier,
            platform=platform,
            access=access,
        )

    async def _fetch_credentials(
        self, key: CredentialCacheKey, mstore: HttpMetastore, fetch_default: Callable[[], Awaitable[TempCredentials]]
    ) -> TempCredentials:
        """Prefer the refresh url the server returned with the last credentials for ``key``; servers without one use ``fetch_default``."""
        url = self._refresh_urls.get(key)
        creds = await (mstore.get_credentials_from_refresh_url(url) if url is not None else fetch_default())
        if creds.refresh is not None:
            self._refresh_urls[key] = creds.refresh.url
        return creds

    async def _get_s3_delegated_credentials_from_repo(self, org: OrgName, repo_name: RepoName) -> S3Credentials:
        """Get delegated credentials for a repo's S3 bucket.

        Args:
            org: Name of the organization.
            repo_name: Name of the repository.

        Returns:
            S3Credentials: Temporary credentials for the S3 bucket.
        """
        key = self._credential_cache_key(scope="repo", org=org, identifier=repo_name, platform="s3", anonymous=False)

        async def fetch() -> TempCredentials:
            mstore = self._metastore_for_org(org)
            return await self._fetch_credentials(key, mstore, lambda: mstore.get_bucket_credentials_from_repo(repo_name))

        creds = await get_or_refresh(key, fetch, use_cache=self._cache_credentials)
        assert isinstance(creds, S3Credentials)
        return creds

    async def _get_gcs_delegated_credentials_from_repo(self, org: OrgName, repo_name: RepoName) -> GSCredentials:
        """Get delegated credentials for a repo's GCS bucket.

        Args:
            org: Name of the organization.
            repo_name: Name of the repository.

        Returns:
            GSCredentials: Temporary credentials for the GCS bucket.
        """
        key = self._credential_cache_key(scope="repo", org=org, identifier=repo_name, platform="gs", anonymous=False)

        async def fetch() -> TempCredentials:
            mstore = self._metastore_for_org(org)
            return await self._fetch_credentials(key, mstore, lambda: mstore.get_bucket_credentials_from_repo(repo_name))

        creds = await get_or_refresh(key, fetch, use_cache=self._cache_credentials)
        assert isinstance(creds, GSCredentials)
        return creds

    async def _get_azure_delegated_credentials_from_repo(self, org: OrgName, repo_name: RepoName) -> AzureCredentials:
        """Get delegated credentials for a repo's Azure Blob Storage container.

        Args:
            org: Name of the organization.
            repo_name: Name of the repository.

        Returns:
            AzureCredentials: Temporary credentials for the Azure Blob Storage container.
        """
        key = self._credential_cache_key(scope="repo", org=org, identifier=repo_name, platform="azure", anonymous=False)

        async def fetch() -> TempCredentials:
            mstore = self._metastore_for_org(org)
            return await self._fetch_credentials(key, mstore, lambda: mstore.get_bucket_credentials_from_repo(repo_name))

        creds = await get_or_refresh(key, fetch, use_cache=self._cache_credentials)
        assert isinstance(creds, AzureCredentials)
        return creds

    async def _get_s3_delegated_credentials_from_bucket(
        self, org: OrgName, nickname: BucketNickname, access: Literal["read", "write"] = "read"
    ) -> S3Credentials:
        """Get delegated credentials for an S3 bucket.

        Defaults to read-only credentials. Pass ``access="write"`` to request read+write
        credentials; the caller must have ``CAN_WRITE_REPOS`` on the org.

        Args:
            org: Name of the organization that the bucket belongs to.
            nickname: Nickname of the bucket.
            access: ``"read"`` (default) or ``"write"``.

        Returns:
            S3Credentials: Temporary credentials for the S3 bucket.
        """
        key = self._credential_cache_key(scope="bucket", org=org, identifier=nickname, platform="s3", access=access, anonymous=False)

        async def fetch() -> TempCredentials:
            mstore = self._metastore_for_org(org)
            bucket_id = await self._bucket_id_for_nickname(mstore, nickname)
            return await self._fetch_credentials(key, mstore, lambda: mstore.get_bucket_credentials_from_bucket(bucket_id, access=access))

        creds = await get_or_refresh(key, fetch, use_cache=self._cache_credentials)
        assert isinstance(creds, S3Credentials)
        return creds

    async def _get_gcs_delegated_credentials_from_bucket(
        self, org: RepoName, nickname: BucketNickname, access: Literal["read", "write"] = "read"
    ) -> GSCredentials:
        """Get delegated credentials for a GCS bucket.

        Defaults to read-only credentials. Pass ``access="write"`` to request read+write
        credentials; the caller must have ``CAN_WRITE_REPOS`` on the org.

        Args:
            org: Name of the organization that the bucket belongs to.
            nickname: Nickname of the bucket.
            access: ``"read"`` (default) or ``"write"``.

        Returns:
            GSCredentials: Temporary credentials for the GCS bucket.
        """
        key = self._credential_cache_key(scope="bucket", org=org, identifier=nickname, platform="gs", access=access, anonymous=False)

        async def fetch() -> TempCredentials:
            mstore = self._metastore_for_org(org)
            bucket_id = await self._bucket_id_for_nickname(mstore, nickname)
            return await self._fetch_credentials(key, mstore, lambda: mstore.get_bucket_credentials_from_bucket(bucket_id, access=access))

        creds = await get_or_refresh(key, fetch, use_cache=self._cache_credentials)
        assert isinstance(creds, GSCredentials)
        return creds

    async def _get_azure_delegated_credentials_from_bucket(
        self, org: RepoName, nickname: BucketNickname, access: Literal["read", "write"] = "read"
    ) -> AzureCredentials:
        """Get delegated credentials for an Azure Blob Storage container.

        Defaults to read-only credentials. Pass ``access="write"`` to request read+write
        credentials; the caller must have ``CAN_WRITE_REPOS`` on the org.

        Args:
            org: Name of the organization that the bucket belongs to.
            nickname: Nickname of the bucket.
            access: ``"read"`` (default) or ``"write"``.

        Returns:
            AzureCredentials: Temporary credentials for the Azure Blob Storage container.
        """
        key = self._credential_cache_key(scope="bucket", org=org, identifier=nickname, platform="azure", access=access, anonymous=False)

        async def fetch() -> TempCredentials:
            mstore = self._metastore_for_org(org)
            bucket_id = await self._bucket_id_for_nickname(mstore, nickname)
            return await self._fetch_credentials(key, mstore, lambda: mstore.get_bucket_credentials_from_bucket(bucket_id, access=access))

        creds = await get_or_refresh(key, fetch, use_cache=self._cache_credentials)
        assert isinstance(creds, AzureCredentials)
        return creds

    def _get_icechunk_s3_credentials_refresh_function_for_repo(
        self, mstore_config: HttpMetastoreConfig, repo_name: RepoName
    ) -> icechunk.S3StaticCredentials:
        """Get a function that returns S3 credentials for the given org and repo
        for credential refreshes in Icechunk.

        The returned Callable may not have any args, must return a new
        S3StaticCredentials object, and must be synchronous.

        Args:
            mstore_config: Metastore config the repo was opened with, which fixes its org and auth mode
            repo_name: Name of the repo

        Returns:
            Callable: Function that returns a S3StaticCredentials object.
        """
        credentials = asyncio_run(self._refresh_repo_bucket_credentials(mstore_config, repo_name, "s3"), timeout=None)
        assert isinstance(credentials, S3Credentials)
        return icechunk.S3StaticCredentials(
            access_key_id=credentials.aws_access_key_id,
            secret_access_key=credentials.aws_secret_access_key,
            session_token=credentials.aws_session_token,
            expires_after=credentials.expiration,
        )

    def _get_icechunk_gcs_credentials_refresh_function_for_repo(
        self, mstore_config: HttpMetastoreConfig, repo_name: RepoName
    ) -> icechunk.GcsBearerCredential:
        """Get a function that returns GCS credentials for the given org and repo
        for credential refreshes in Icechunk.

        The returned Callable may not have any args, must return a new
        GcsBearerCredential object, and must be synchronous.

        Args:
            mstore_config: Metastore config the repo was opened with, which fixes its org and auth mode
            repo_name: Name of the repo

        Returns:
            Callable: Function that returns a GcsBearerCredential object.
        """
        credentials = asyncio_run(self._refresh_repo_bucket_credentials(mstore_config, repo_name, "gs"), timeout=None)
        assert isinstance(credentials, GSCredentials)
        return icechunk.GcsBearerCredential(
            bearer=credentials.access_token,
            expires_after=credentials.expiration.replace(tzinfo=UTC) if credentials.expiration else None,
        )

    def _get_icechunk_azure_credentials_refresh_function_for_repo(
        self, org: OrgName, repo_name: RepoName
    ) -> icechunk.AzureStaticCredentials:
        raise NotImplementedError("Azure credential refreshes not implemented in Icechunk.")

    def _get_icechunk_s3_credentials_refresh_function_for_bucket(
        self, org: OrgName, nickname: BucketNickname
    ) -> icechunk.S3StaticCredentials:
        """Get a function that returns S3 credentials for the given org and bucket
        for credential refreshes in Icechunk.

        The returned Callable may not have any args, must return a new
        S3StaticCredentials object, and must be synchronous.

        Args:
            org: Name of the org
            nickname: Nickname of the bucket

        Returns:
            Callable: Function that returns a S3StaticCredentials object.
        """
        s3_credentials = asyncio_run(self._get_s3_delegated_credentials_from_bucket(org, nickname), timeout=None)
        return icechunk.S3StaticCredentials(
            access_key_id=s3_credentials.aws_access_key_id,
            secret_access_key=s3_credentials.aws_secret_access_key,
            session_token=s3_credentials.aws_session_token,
            expires_after=s3_credentials.expiration,
        )

    def _get_icechunk_gcs_credentials_refresh_function_for_bucket(
        self, org: OrgName, nickname: BucketNickname
    ) -> icechunk.GcsBearerCredential:
        """Get a function that returns GCS credentials for the given org and bucket
        for credential refreshes in Icechunk.

        The returned Callable may not have any args, must return a new
        GcsBearerCredential object, and must be synchronous.

        Args:
            org: Name of the org
            nickname: Nickname of the bucket

        Returns:
            Callable: Function that returns a GcsBearerCredential object.
        """
        gcs_credentials = asyncio_run(self._get_gcs_delegated_credentials_from_bucket(org, nickname), timeout=None)
        return icechunk.GcsBearerCredential(
            bearer=gcs_credentials.access_token,
            expires_after=gcs_credentials.expiration.replace(tzinfo=UTC) if gcs_credentials.expiration else None,
        )

    def _get_icechunk_azure_credentials_refresh_function_for_bucket(
        self, org: OrgName, nickname: BucketNickname
    ) -> icechunk.AzureStaticCredentials:
        raise NotImplementedError("Azure credential refreshes not implemented in Icechunk.")

    def _populate_credential_cache(self, mstore_config: HttpMetastoreConfig, repo_name: RepoName, response: OpenRepoResponse) -> None:
        """Seed the credential cache with every delegated credential from an open-repo response.

        A single ``/open`` returns fresh credentials for the repo's own bucket and for all of
        its virtual chunk containers, so we cache them all (each keyed independently and honoring
        its own expiry). The next refresh of any one of them is then served from the cache until
        it individually expires, rather than each triggering its own ``/open``.
        """
        if not self._cache_credentials:
            return
        org, anonymous = mstore_config.org, mstore_config.anonymous
        if response.repo_credentials is not None:
            platform = self._delegated_credential_platform(response.repo_bucket)
            if platform is not None:
                populate(
                    self._credential_cache_key(scope="repo", org=org, identifier=repo_name, platform=platform, anonymous=anonymous),
                    response.repo_credentials,
                )
        for vcc_prefix, vcc_creds in response.virtual_chunk_credentials.items():
            if vcc_creds.credentials is not None and vcc_creds.credentials.expiration is not None:
                populate(
                    self._credential_cache_key(
                        scope="vcc", org=org, identifier=vcc_prefix, platform=vcc_creds.platform, anonymous=anonymous
                    ),
                    vcc_creds.credentials,
                )

    async def _open_repo_and_cache(self, mstore_config: HttpMetastoreConfig, repo_name: RepoName) -> OpenRepoResponse:
        """Open the repo once and seed the credential cache with all of its delegated credentials."""
        response = await self._metastore(mstore_config).open_repo(repo_name)
        self._populate_credential_cache(mstore_config, repo_name, response)
        return response

    async def _refresh_repo_bucket_credentials(
        self, mstore_config: HttpMetastoreConfig, repo_name: RepoName, platform: Platform
    ) -> TempCredentials:
        """Refresh the repo's own bucket credentials via ``/open``, going through the cache.

        Because ``/open`` also seeds the virtual chunk container credentials, a single repo-bucket
        refresh lands fresh credentials for the repo bucket and every virtual bucket at once.
        """
        org = mstore_config.org
        key = self._credential_cache_key(scope="repo", org=org, identifier=repo_name, platform=platform, anonymous=mstore_config.anonymous)

        async def fetch() -> TempCredentials:
            response = await self._open_repo_and_cache(mstore_config, repo_name)
            if response.repo_credentials is None:
                raise ValueError(f"Repo '{org}/{repo_name}' returned no refreshable credentials.")
            return response.repo_credentials

        return await get_or_refresh(key, fetch, use_cache=self._cache_credentials)

    async def _get_vcc_credentials_from_repo(
        self, org: OrgName, repo_name: RepoName, vcc_prefix: BucketPrefix, platform: str, *, anonymous: bool
    ) -> TempCredentials:
        """Re-fetch one virtual chunk container's credentials through the cache, from the repo's ``bucket-credentials?container=``.
        The server applies the same authorization as the initial open, including cross-org (subscription / exchange) containers."""
        key = self._credential_cache_key(scope="vcc", org=org, identifier=vcc_prefix, platform=platform, anonymous=anonymous)

        async def fetch() -> TempCredentials:
            # bucket-credentials needs a login, so a repo opened anonymously refreshes through /open.
            if anonymous:
                return await self._vcc_credentials_from_open(org, repo_name, vcc_prefix, anonymous=True)
            mstore = self._metastore_for_org(org)
            creds = await self._fetch_credentials(
                key, mstore, lambda: mstore.get_bucket_credentials_from_repo(repo_name, container=vcc_prefix)
            )
            # Older servers ignore ``container`` and return the repo bucket's credentials, always without ``refresh``.
            if creds.refresh is None:
                return await self._vcc_credentials_from_open(org, repo_name, vcc_prefix, anonymous=False)
            return creds

        return await get_or_refresh(key, fetch, use_cache=self._cache_credentials)

    async def _vcc_credentials_from_open(
        self, org: OrgName, repo_name: RepoName, vcc_prefix: BucketPrefix, *, anonymous: bool
    ) -> TempCredentials:
        response = await self._open_repo_and_cache(self._metastore_config(org, anonymous=anonymous), repo_name)
        vcc_creds = response.virtual_chunk_credentials.get(vcc_prefix)
        if vcc_creds is None or vcc_creds.credentials is None:
            raise ValueError(
                f"Could not refresh credentials for virtual chunk container prefix {vcc_prefix!r} in repo "
                f"'{org}/{repo_name}'; the repo may no longer authorize access to it."
            )
        return vcc_creds.credentials

    def _get_icechunk_s3_vcc_credentials_refresh_function(
        self, org: OrgName, repo_name: RepoName, vcc_prefix: BucketPrefix, platform: str, *, anonymous: bool
    ) -> icechunk.S3StaticCredentials:
        """Synchronous, no-arg S3 refresh function for a virtual chunk container.

        Icechunk calls this (synchronously, with no event loop) when the container's
        credentials expire, so it bridges to the async fetch via ``asyncio_run``.
        """
        credentials = asyncio_run(
            self._get_vcc_credentials_from_repo(org, repo_name, vcc_prefix, platform, anonymous=anonymous), timeout=None
        )
        assert isinstance(credentials, S3Credentials)
        return icechunk.S3StaticCredentials(
            access_key_id=credentials.aws_access_key_id,
            secret_access_key=credentials.aws_secret_access_key,
            session_token=credentials.aws_session_token,
            expires_after=credentials.expiration,
        )

    def _get_icechunk_gcs_vcc_credentials_refresh_function(
        self, org: OrgName, repo_name: RepoName, vcc_prefix: BucketPrefix, platform: str, *, anonymous: bool
    ) -> icechunk.GcsBearerCredential:
        """Synchronous, no-arg GCS refresh function for a virtual chunk container.

        Icechunk calls this (synchronously, with no event loop) when the container's
        credentials expire, so it bridges to the async fetch via ``asyncio_run``.
        """
        credentials = asyncio_run(
            self._get_vcc_credentials_from_repo(org, repo_name, vcc_prefix, platform, anonymous=anonymous), timeout=None
        )
        assert isinstance(credentials, GSCredentials)
        return icechunk.GcsBearerCredential(
            bearer=credentials.access_token,
            expires_after=credentials.expiration.replace(tzinfo=UTC) if credentials.expiration else None,
        )

    def _maybe_get_vcc_credential_refresh_func(
        self, vcc_creds: VirtualChunkCredentials, org: OrgName, repo_name: RepoName, vcc_prefix: BucketPrefix, *, anonymous: bool
    ) -> Callable | None:
        """Build a refresh closure for a server-provided virtual chunk container, if its
        credentials are refreshable.

        Delegated/temporary credentials carry an expiration; static (long-lived), anonymous,
        and bucket-policy credentials do not and are left as-is. Azure is not yet supported by
        Icechunk so it never gets a refresh function.
        """
        credentials = vcc_creds.credentials
        if credentials is None or credentials.expiration is None:
            return None
        if vcc_creds.platform in ("s3", "s3-compatible", "minio"):
            return partial(
                self._get_icechunk_s3_vcc_credentials_refresh_function, org, repo_name, vcc_prefix, vcc_creds.platform, anonymous=anonymous
            )
        elif vcc_creds.platform == "gs":
            return partial(
                self._get_icechunk_gcs_vcc_credentials_refresh_function, org, repo_name, vcc_prefix, vcc_creds.platform, anonymous=anonymous
            )
        return None

    def _delegated_credential_platform(self, bucket: BucketResponse) -> Platform | None:
        if bucket.platform == "s3" or _is_r2_bucket(bucket) or _is_web_identity_bucket(bucket):
            return "s3"
        if bucket.platform == "gs":
            return "gs"
        if bucket.platform == "azure":
            return "azure"
        return None

    async def _maybe_get_credentials_for_icechunk(
        self,
        bucket: BucketResponse,
        org: OrgName,
        repo_name: RepoName | None,
        bucket_access: Literal["read", "write"] = "read",
    ) -> TempCredentials | None:
        """Checks if the bucket is configured for delegated or HMAC credentials and gets the
        credentials if it is configured.

        Returns None if delegated or HMAC credentials are not configured for the bucket.

        ``bucket_access`` only applies when ``repo_name`` is None (the bucket-scoped path);
        repo-scoped credential fetches always inherit the caller's permissions on the repo.
        """
        _check_auth_method_is_supported(bucket)
        if _use_delegated_credentials(bucket):
            platform = self._delegated_credential_platform(bucket)
            if platform == "s3":
                if repo_name:
                    return await self._get_s3_delegated_credentials_from_repo(org, repo_name)
                else:
                    return await self._get_s3_delegated_credentials_from_bucket(org, bucket.nickname, access=bucket_access)
            elif platform == "gs":
                if repo_name:
                    return await self._get_gcs_delegated_credentials_from_repo(org, repo_name)
                else:
                    return await self._get_gcs_delegated_credentials_from_bucket(org, bucket.nickname, access=bucket_access)
            elif platform == "azure":
                if repo_name:
                    return await self._get_azure_delegated_credentials_from_repo(org, repo_name)
                else:
                    return await self._get_azure_delegated_credentials_from_bucket(org, bucket.nickname, access=bucket_access)
            else:
                raise ValueError(f"Unsupported platform for delegated credentials: {bucket.platform}")
        elif _use_hmac_credentials(bucket):
            return await _get_hmac_credentials(bucket)
        return None

    def _maybe_get_credential_refresh_func_for_icechunk(
        self, bucket: BucketResponse, mstore_config: HttpMetastoreConfig, repo_name: RepoName | None
    ) -> Callable | None:  # Removed S3StaticCredentials output type so icechunk import is not required
        """Checks if the bucket is configured for delegated credentials and gets the
        refresh function if it is configured.

        Returns None if delegated credentials are not configured for the bucket.
        """
        _check_auth_method_is_supported(bucket)
        org = mstore_config.org
        if _use_delegated_credentials(bucket):
            platform = self._delegated_credential_platform(bucket)
            if platform == "s3":
                if repo_name:
                    return partial(self._get_icechunk_s3_credentials_refresh_function_for_repo, mstore_config, repo_name)
                else:
                    return partial(self._get_icechunk_s3_credentials_refresh_function_for_bucket, org, bucket.nickname)
            elif platform == "gs":
                if repo_name:
                    return partial(self._get_icechunk_gcs_credentials_refresh_function_for_repo, mstore_config, repo_name)
                else:
                    return partial(self._get_icechunk_gcs_credentials_refresh_function_for_bucket, org, bucket.nickname)
            elif platform == "azure":
                # Credential refreshes currently not implemented in Icechunk, return None
                return None
            else:
                raise ValueError(f"Unsupported platform for delegated credentials: {bucket.platform}")
        return None

    async def get_repo_object(self, name: OrgAndRepoName) -> RepoModel:
        """Get the repo configuration object.

        See `get_repo` for an instantiated repo.

        Args:
            name: Full name of the repo (of the form [ORG]/[REPO])
        """
        org, repo_name = _parse_org_and_repo(name)
        mstore = self._metastore(self._read_metastore_config(org))

        repo_model = await mstore.get_database(repo_name)
        return repo_model

    async def _open_repo_response(self, name: OrgAndRepoName) -> tuple[HttpMetastoreConfig, RepoName, OpenRepoResponse]:
        """Open a repo on the server and run the shared operation-mode checks.

        Returns the metastore config the repo was opened with, the repo name, and the open-repo response.
        """
        org, repo_name = _parse_org_and_repo(name)
        mstore_config = self._read_metastore_config(org)
        mstore = self._metastore(mstore_config)

        # Single API call to get everything needed to open the repo
        response = await mstore.open_repo(repo_name)

        if response.status.mode == RepoOperationMode.OFFLINE:
            raise ValueError(_repo_status_text(f"Repo {name} is offline", response.status))
        elif response.status.mode == RepoOperationMode.MAINTENANCE:
            warnings.warn(_repo_status_text(f"Repo {name} is read-only for maintenance", response.status))
        elif response.status.mode != RepoOperationMode.ONLINE:
            warnings.warn(
                _repo_status_text(
                    f"Repo {name} is in mode '{response.status.mode}', which this client does not know. Upgrade arraylake", response.status
                )
            )

        return mstore_config, repo_name, response

    async def get_repo(
        self,
        name: OrgAndRepoName,
        *,
        config: icechunk.RepositoryConfig | None = None,
        authorize_virtual_chunk_access: Mapping[BucketPrefix, BucketNickname] | None = None,
        storage_options: StorageOptions | None = None,
    ) -> IcechunkRepository:
        """Get a repo by name.

        Virtual chunk containers authorized by a repo writer are discovered and
        authorized automatically when opening the repo.

        Args:
            name: Full name of the repo (of the form [ORG]/[REPO])
            config: Optional config for the repo.
                This is the `icechunk.RepositoryConfig`.
                Config settings passed here will take precedence over
                the stored repo config when opening the repo.
            storage_options: Optional storage options for the underlying Icechunk storage.
                Currently supports `network_stream_timeout_seconds` for S3, Tigris, and R2 storage.

        Returns:
            An icechunk.Repository object.
        """
        if config is not None and not isinstance(config, RepositoryConfig):
            raise ValueError(f"config must be an icechunk.RepositoryConfig object or None: {config}.")

        mstore_config, repo_name, response = await self._open_repo_response(name)

        return await self._icechunk_repo_from_response(
            mstore_config,
            repo_name,
            response,
            config=config,
            authorize_virtual_chunk_access=authorize_virtual_chunk_access,
            storage_options=storage_options,
        )

    async def get_iceberg(self, org: OrgName) -> RestCatalog:
        """Get an org's iceberg catalog.

        Every org has exactly one implicit iceberg catalog (the warehouse *is*
        the org). Its namespaces are the org's iceberg namespaces, so tables are
        addressed as ``"<namespace>.<table>"``:

        ```python
        catalog = await aclient.get_iceberg("my-org")
        namespaces = await asyncio.to_thread(catalog.list_namespaces)
        table = await asyncio.to_thread(catalog.load_table, "my-tables.measurements")
        ```

        Requires the ``arraylake[iceberg]`` extra. pyiceberg fetches the catalog
        config on construction, so an unknown org fails here. Construction runs
        in a worker thread. The returned catalog and its tables are synchronous;
        in async code use ``await asyncio.to_thread(catalog.load_table, identifier)``
        (and similarly for scans/writes) to avoid blocking the event loop.
        Cached user login tokens refresh automatically before expiry.

        Args:
            org: Name of the org whose catalog to open.

        Returns:
            A pyiceberg RestCatalog connected to the ``org`` warehouse.
        """
        from arraylake.repos.iceberg import get_iceberg_catalog

        return await asyncio.to_thread(
            get_iceberg_catalog,
            name=org,
            service_uri=self.service_uri,
            warehouse=org,
            token=self.token,
            anonymous=self._is_anonymous(),
        )

    async def create_iceberg_namespace(
        self,
        org: OrgName,
        name: str,
        *,
        bucket_config_nickname: BucketNickname | None = None,
        description: str | None = None,
        metadata: RepoMetadataT | None = None,
        visibility: RepoVisibility = RepoVisibility.PRIVATE,
        properties: dict[str, str] | None = None,
    ) -> IcebergNamespaceResponse:
        """Create an iceberg namespace in an org.

        Namespaces are the container for iceberg tables and the unit of storage
        binding and RBAC; engines then reach their tables through the org's
        catalog (`get_iceberg`).

        Args:
            org: Name of the org to create the namespace in.
            name: Name of the namespace (same naming rules as repos).
            bucket_config_nickname: Bucket the namespace's tables are stored in.
                Defaults to the org's default bucket. The prefix is always
                server-generated.
            description: Optional discovery description.
            metadata: Optional typed discovery metadata.
            visibility: Private by default; public requires a supported bucket.
            properties: Initial Iceberg properties (subsequent edits use the catalog).

        Returns:
            The created namespace.
        """
        mstore = self._metastore_for_org(org)
        return await mstore.create_iceberg_namespace(
            name,
            bucket_nickname=bucket_config_nickname,
            description=description,
            metadata=metadata,
            visibility=visibility,
            properties=properties,
        )

    async def delete_iceberg_namespace(
        self,
        org: OrgName,
        name: str,
        *,
        imsure: bool = False,
        immediate: bool = False,
        retain_data: bool = False,
    ) -> None:
        """Delete an iceberg namespace.

        The namespace must be empty; drop its tables first. By default this is a
        soft-delete: the namespace stays restorable for a grace period and keeps
        holding its name and storage prefix. When the grace period elapses its
        storage prefix is emptied and the namespace is removed.

        Args:
            org: Name of the org that owns the namespace.
            name: Name of the namespace.
            imsure: confirm you intend to delete this namespace.
            immediate: skip the grace period. The namespace can no longer be
                restored and its name is free to reuse right away; its storage
                is cleaned up by the next cleanup run.
            retain_data: leave the bytes under the namespace's storage prefix in
                the bucket; only the Arraylake namespace is removed.
        """
        mstore = self._metastore_for_org(org)
        await mstore.delete_iceberg_namespace(name, imsure=imsure, immediate=immediate, retain_data=retain_data)

    async def get_iceberg_namespace(self, org: OrgName, name: str) -> IcebergNamespaceResponse:
        """Get namespace storage, discovery metadata, visibility, and permissions."""
        return await self._metastore_for_org(org).get_iceberg_namespace(name)

    async def modify_iceberg_namespace(
        self,
        org: OrgName,
        name: str,
        *,
        description: str | None = None,
        add_metadata: RepoMetadataT | None = None,
        remove_metadata: list[str] | None = None,
        update_metadata: RepoMetadataT | None = None,
        visibility: RepoVisibility | None = None,
    ) -> IcebergNamespaceResponse:
        """Edit Arraylake discovery fields and visibility.

        Omitted/None fields remain unchanged; use an empty description to clear it.
        Metadata add/remove/update keys must be disjoint. Edit Iceberg properties
        with the PyIceberg catalog's update_namespace_properties method instead.
        """
        return await self._metastore_for_org(org).modify_iceberg_namespace(
            name,
            description=description,
            add_metadata=add_metadata,
            remove_metadata=remove_metadata,
            update_metadata=update_metadata,
            visibility=visibility,
        )

    async def restore_iceberg_namespace(self, org: OrgName, name: str) -> None:
        """Restore a soft-deleted namespace during its recovery period."""
        return await self._metastore_for_org(org).restore_iceberg_namespace(name)

    async def list_iceberg_namespaces(
        self,
        org: OrgName,
        *,
        filter_metadata: RepoMetadataT | None = None,
        search: str | None = None,
        sort: IcebergNamespaceSort | None = None,
        direction: Literal["asc", "desc"] = "desc",
        include_ghosts: bool = False,
    ) -> list[IcebergNamespaceResponse]:
        """List visible namespaces, optionally searching and sorting.

        Search defaults to relevance; browsing defaults to updated. Name sorting
        is only supported without search, and relevance requires search.
        Use the paginated variant to iterate large results lazily.
        """
        if filter_metadata is None and search is None and sort is None and direction == "desc":
            return await self._metastore_for_org(org).list_iceberg_namespaces(include_ghosts=include_ghosts)
        return [
            item
            async for item in self.list_iceberg_namespaces_paginated(
                org, filter_metadata=filter_metadata, search=search, sort=sort, direction=direction, include_ghosts=include_ghosts
            )
        ]

    async def list_iceberg_namespaces_paginated(
        self,
        org: OrgName,
        *,
        filter_metadata: RepoMetadataT | None = None,
        search: str | None = None,
        sort: IcebergNamespaceSort | None = None,
        direction: Literal["asc", "desc"] = "desc",
        include_ghosts: bool = False,
        page_size: int = 50,
    ) -> AsyncGenerator[IcebergNamespaceResponse, None]:
        """Yield visible namespaces one at a time, fetching pages lazily.

        Supports the same filters/sorts as the list method. page_size must be
        between 1 and 100.
        """
        if not 1 <= page_size <= 100:
            raise ValueError("page_size must be between 1 and 100")
        mstore = self._metastore_for_org(org)
        page = 1
        while True:
            result = await mstore.list_iceberg_namespaces_page(
                filter_metadata=filter_metadata,
                search=search,
                sort=sort,
                direction=direction,
                include_ghosts=include_ghosts,
                page=page,
                size=page_size,
            )
            for item in result.items:
                yield item
            if result.page >= result.pages:
                break
            page += 1

    async def list_iceberg_tables(
        self,
        org: OrgName,
        name: str,
        *,
        search: str | None = None,
        sort: IcebergTableSort | None = None,
        direction: Literal["asc", "desc"] = "desc",
    ) -> list[IcebergTableSummaryResponse]:
        """List visible tables, optionally searching and sorting.

        Search defaults to relevance; browsing defaults to updated. Name sorting
        is only supported without search, and relevance requires search.
        Use the paginated variant to iterate large results lazily.
        """
        return [item async for item in self.list_iceberg_tables_paginated(org, name, search=search, sort=sort, direction=direction)]

    async def list_iceberg_tables_paginated(
        self,
        org: OrgName,
        name: str,
        *,
        search: str | None = None,
        sort: IcebergTableSort | None = None,
        direction: Literal["asc", "desc"] = "desc",
        page_size: int = 50,
    ) -> AsyncGenerator[IcebergTableSummaryResponse, None]:
        """Yield visible tables one at a time, fetching pages lazily.

        Supports the same filters/sorts as the list method. page_size must be
        between 1 and 100.
        """
        if not 1 <= page_size <= 100:
            raise ValueError("page_size must be between 1 and 100")
        mstore = self._metastore_for_org(org)
        page = 1
        while True:
            result = await mstore.list_iceberg_tables_page(name, search=search, sort=sort, direction=direction, page=page, size=page_size)
            for item in result.items:
                yield item
            if result.page >= result.pages:
                break
            page += 1

    async def _icechunk_repo_from_response(
        self,
        mstore_config: HttpMetastoreConfig,
        repo_name: RepoName,
        response: OpenRepoResponse,
        *,
        config: icechunk.RepositoryConfig | None,
        authorize_virtual_chunk_access: Mapping[BucketPrefix, BucketNickname] | None,
        storage_options: StorageOptions | None,
    ) -> IcechunkRepository:
        """Build and open the ``icechunk.Repository`` for an already-opened repo."""
        from arraylake import __version__ as arraylake_version

        warn_if_authorize_virtual_chunk_access_passed(authorize_virtual_chunk_access)

        if config is None:
            # config object is really a config diff - so `RepositoryConfig.default()` will not override any existing configuration
            config = icechunk.RepositoryConfig.default()

        # Build icechunk storage from the response
        credential_refresh_func = self._maybe_get_credential_refresh_func_for_icechunk(
            bucket=response.repo_bucket, mstore_config=mstore_config, repo_name=repo_name
        )
        credentials = response.repo_credentials if credential_refresh_func is None else None
        # Seed the cache with the repo bucket credentials and every virtual chunk container's
        # credentials, so the first refresh of any of them is served from this single open.
        self._populate_credential_cache(mstore_config, repo_name, response)
        icechunk_storage = _get_icechunk_storage_obj(
            bucket_config=response.repo_bucket,
            prefix=response.repo_prefix,
            credential_type=_get_credential_type(credentials, credential_refresh_func),
            credentials=credentials,
            credential_refresh_func=credential_refresh_func,
            scatter_initial_credentials=arraylake_config.get("icechunk.scatter_initial_credentials", True),
            arraylake_version=arraylake_version,
            user_id=UUID(response.principal_id),
            storage_options=storage_options,
        )

        # Check if the user passed a custom config with VCCs that weren't authorized by the repo writer
        server_authorized_vcc_prefixes = set(response.virtual_chunk_credentials.keys())
        config_vccs = config.virtual_chunk_containers if config.virtual_chunk_containers is not None else {}
        if config_vccs:
            unauthorized_vccs = set(config_vccs.keys()) - server_authorized_vcc_prefixes
            if unauthorized_vccs:
                # TODO this is likely uneccessarily restrictive
                raise ValueError(
                    f"All virtual chunk access must be pre-authorized by a user with repo writer permissions, not just by the user reading the repo. "
                    f"The following virtual chunk container prefixes in your custom config were not authorized by a repo writer: {unauthorized_vccs}"
                )

        # Resolve VCC credentials from what the server authorized
        vcc_credentials: dict[BucketPrefix, icechunk.AnyCredential | None] = {}
        if response.virtual_chunk_credentials:
            credentials_map: dict[str, icechunk.AnyS3Credential | icechunk.AnyGcsCredential | icechunk.AnyAzureCredential | None] = {}
            for vcc_prefix, vcc_creds in response.virtual_chunk_credentials.items():
                # Create VCC objects for all server-provided VCCs, not just runtime ones,
                # because icechunk's config merge replaces virtual_chunk_containers
                # rather than extending them.
                store_config = vcc_creds.to_vcc_store_config(user_id=UUID(response.principal_id))
                container = icechunk.VirtualChunkContainer(
                    url_prefix=vcc_prefix,
                    store=store_config,
                )
                if vcc_creds.runtime_vcc_name is not None:
                    container.name = vcc_creds.runtime_vcc_name
                config.set_virtual_chunk_container(container)

                # TODO: support Azure virtual chunk credentials
                if isinstance(vcc_creds.credentials, AzureCredentials):
                    raise NotImplementedError(f"Azure virtual chunk credentials are not yet supported. (prefix: {vcc_prefix}).")
                # Refresh delegated/temporary credentials by re-opening the repo; pass static
                # credentials only when they aren't refreshable (icechunk forbids supplying both).
                refresh_func = self._maybe_get_vcc_credential_refresh_func(
                    vcc_creds, mstore_config.org, repo_name, vcc_prefix, anonymous=mstore_config.anonymous
                )
                # TODO: fix return type of get_icechunk_container_credentials (returns GcsBearerCredential
                # which is not in icechunk's AnyGcsCredential union — icechunk typing gap)
                credentials_map[vcc_prefix] = get_icechunk_container_credentials(  # type: ignore[assignment]
                    bucket_platform=vcc_creds.platform,
                    credentials=None if refresh_func is not None else vcc_creds.credentials,
                    credential_refresh_func=refresh_func,
                )
            vcc_credentials = icechunk.containers_credentials(credentials_map)

        ic_repo: IcechunkRepository = await IcechunkRepository.open_async(
            icechunk_storage,
            config=config,
            authorize_virtual_chunk_access=vcc_credentials,
        )

        ic_repo.set_default_commit_metadata({"author_name": response.author.name, "author_email": response.author.email})

        return ic_repo

    async def _maybe_fetch_credentials_for_virtual_chunks(
        self,
        org: OrgName,
        config: icechunk.RepositoryConfig,
        pre_authorized_vccs: Mapping[BucketPrefix, BucketNickname | None],
        authorize_virtual_chunk_access: Mapping[BucketPrefix, BucketNickname] | None,
    ) -> dict[BucketPrefix, icechunk.AnyCredential | None]:
        """
        Fetch credentials for accessing any virtual chunks.

        If there is no need to get any credentials for virtual chunks, this function is meant to detect that as quickly as possible without doing extra remote requests.
        This could happen either because `authorize_virtual_chunk_access` is explicitly an empty dict, or because pre-fetching the repo config found no VCCs.

        Note that we (currently) don't actually need to know the name of the repo in arraylake to do this - we only need to know about the IC repo config (for the VCCs),
        and which buckets are "pre-authorized" for virtual access (currently defined as all anonymous access buckets in the same org).

        Args:
            org: The organization the repo belongs to.
            config: icechunk.RepositoryConfig - the config the user asked for by passing it to `.create_repo`
            pre_authorized_vccs: Mapping[BucketPrefix, BucketNickname | None]
                VCCs fetched from the server. Nicknames may be None if the server could not resolve
                the VCC to a bucket config. Must be supplied as complete urls.
            authorize_virtual_chunk_access: A mapping from virtual chunk container prefixes to bucket nicknames.
                Credentials will be fetched for these buckets based on the auth configuration
                and used for the containers. Must be supplied as complete urls.
                Acts an an optional override of the default behaviour, which is to authorize using `pre_authorized_vccs`.

        Returns:
            prefixes_credential_mapping
        """

        # if `authorize_virtual_chunk_access` was set explicitly then it should take precedence
        # else we should use whatever was authorized by the repo writer (i.e. the `pre_authorized_vccs`)
        vccs = authorize_virtual_chunk_access if authorize_virtual_chunk_access is not None else pre_authorized_vccs
        buckets_to_authenticate = reject_unresolvable_vccs(vccs)

        # Check if the user passed a custom config with VCCs that weren't authorized by the writer,
        # otherwise this would be a sneaky way to get around the requirement for the repo writer to authorize all VCCs
        config_vccs = config.virtual_chunk_containers if config.virtual_chunk_containers is not None else {}
        if config_vccs:
            unauthorized_vccs = set(config_vccs.keys()) - set(pre_authorized_vccs.keys())
            if unauthorized_vccs:
                raise ValueError(
                    f"All virtual chunk access must be pre-authorized by the repo writer, not just by the reader. "
                    f"The following virtual chunk container prefixes in your custom config were not authorized by the repo writer: {unauthorized_vccs}"
                )

        # fetch credentials for any buckets containing virtual chunks
        prefixes_credential_mapping = await self._containers_credentials_for_buckets(
            org,
            containers_to_buckets_map=buckets_to_authenticate,
            forbid_configs_unsafe_for_virtual_chunks=True,
        )

        return prefixes_credential_mapping

    async def get_or_create_repo(
        self,
        name: OrgAndRepoName,
        *,
        bucket_config_nickname: BucketNickname | None = None,
        prefix: str | None = None,
        description: str | None = None,
        metadata: RepoMetadataT | None = None,
        config: icechunk.RepositoryConfig | None = None,
        authorize_virtual_chunk_access: Mapping[BucketPrefix, BucketNickname] | None = None,
        storage_options: StorageOptions | None = None,
    ) -> IcechunkRepository:
        """Get a repo by name. Create the repo if it doesn't already exist.

        Args:
            name: Full name of the repo (of the form [ORG]/[REPO]).
            bucket_config_nickname: Bucket in which the underlying repo will be created.
                If the repo exists, bucket_config_nickname is ignored.
            prefix: Optional prefix for Icechunk store. If not provided, a random ID + the repo name will be used.
            description: Optional description for the repo.
            metadata: Optional dictionary of metadata to tag the repo with.
                Dictionary values can be a scalar (string, int, float, bool, or None) or a list of scalars.
            config: Optional config for the repo.
                This is the `icechunk.RepositoryConfig`.
                Config settings passed here will take precedence over the stored repo config when opening the repo.
            authorize_virtual_chunk_access: A mapping from virtual chunk container prefixes to bucket nicknames.
                Credentials will be fetched for these buckets based on the auth configuration
                and used for the containers. Must be supplied as complete urls.
                Only used when the repo is created — if the repo already exists its authorized
                virtual chunk containers are discovered automatically and this argument is ignored.
            storage_options: Optional storage options for the underlying Icechunk storage.
                Currently supports `network_stream_timeout_seconds` for S3, Tigris, and R2 storage.

        Returns:
            An ``icechunk.Repository``.
        """
        org, repo_name = _parse_org_and_repo(name)
        repos = [r for r in await self.list_repos(org) if r.name == repo_name]
        if repos:
            (repo,) = repos
            if repo.kind != RepoKind.Icechunk:
                raise ValueError(f"repo {name} already exists with kind '{repo.kind}', which is not an icechunk repo")
            if bucket_config_nickname:
                if not repo.bucket:
                    raise ValueError(
                        "This repo exists, but does not have a bucket config attached. Please remove the bucket_config_nickname argument."
                    )
                elif bucket_config_nickname.lower() != repo.bucket.nickname.lower():
                    raise ValueError(
                        f"This repo exists, but the provided {bucket_config_nickname=} "
                        f"does not match the configured bucket_config_nickname {repo.bucket.nickname!r}."
                    )
                elif not repo.bucket:
                    raise ValueError(
                        "This repo exists, but does not have a bucket config attached. Please remove the bucket_config_nickname argument."
                    )

            return await self.get_repo(
                name,
                config=config,
                storage_options=storage_options,
            )
        else:
            return await self.create_repo(
                name,
                bucket_config_nickname=bucket_config_nickname,
                prefix=prefix,
                description=description,
                metadata=metadata,
                config=config,
                authorize_virtual_chunk_access=authorize_virtual_chunk_access,
                storage_options=storage_options,
            )

    async def create_repo(
        self,
        name: OrgAndRepoName,
        *,
        bucket_config_nickname: BucketNickname | None = None,
        prefix: str | None = None,
        description: str | None = None,
        metadata: RepoMetadataT | None = None,
        config: icechunk.RepositoryConfig | None = None,
        authorize_virtual_chunk_access: Mapping[BucketPrefix, BucketNickname] | None = None,
        storage_options: StorageOptions | None = None,
        spec_version: int = 2,
    ) -> IcechunkRepository:
        """Create a new repo.

        Args:
            name: Full name of the repo to create (of the form [ORG]/[REPO]).
            bucket_config_nickname: Bucket in which the underlying repo will be created.
            prefix: Optional prefix for the repo's storage. If not provided, a random ID + the repo name will be used.
            description: Optional description for the repo.
            metadata: Optional dictionary of metadata to tag the repo with.
                Dictionary values can be a scalar (string, int, float, bool, or None) or a list of scalars.
            config: Optional config for the repo.
                This is the `icechunk.RepositoryConfig`, and the config will be saved alongside the repo upon creation.
            authorize_virtual_chunk_access: A mapping from virtual chunk container prefixes to bucket nicknames.
                Credentials will be fetched for these buckets based on the auth configuration
                and used for the containers. Must be supplied as complete urls.
            storage_options: Optional storage options for the underlying Icechunk storage.
                Currently supports `network_stream_timeout_seconds` for S3, Tigris, and R2 storage.
            spec_version: The Icechunk spec version to use for the repo. Defaults to 2.

        Returns:
            An icechunk.Repository object for the new repo.
        """
        org, repo_name = _parse_org_and_repo(name)
        mstore = self._metastore_for_org(org)

        user = await mstore.get_user()
        author: Author = user.as_author()

        repo_model = await mstore.create_database(
            repo_name,
            bucket_config_nickname,
            kind=RepoKind.Icechunk,
            prefix=prefix,
            description=description,
            metadata=metadata,
        )

        # Raise a warning about token scoping for Azure delegated credentials
        if repo_model.bucket and repo_model.bucket.auth_config and repo_model.bucket.auth_config.method == "azure_credential_delegation":
            warnings.warn(
                "This bucket uses Azure credential delegation, so credentials cover the whole container, not only this repo. "
                "Users who can write to this repo can also write to every other blob in the container. "
                "Do not keep other data in this container.",
                UserWarning,
            )

        try:
            # Throw error if the bucket is configured for anonymous access, this is only supported for imported repo
            if _use_anonymous_credentials(repo_model.bucket):
                bucket_name = f"{repo_model.bucket.nickname}" if repo_model.bucket else ""
                raise ValueError(
                    f"The bucket {bucket_name} is configured for anonymous access and cannot be written to. Use `import_repo` to import existing repositories from this bucket."
                )

            if not isinstance(config, RepositoryConfig) and config is not None:
                raise ValueError(f"config must be an icechunk.RepositoryConfig object or None: {config}.")

            icechunk_storage = await self._get_icechunk_storage_from_repo_model(
                repo_model, user_id=user.id, storage_options=storage_options
            )

            if repo_model.bucket is not None:
                config = apply_bucket_repo_config(repo_model.bucket, config)

            if authorize_virtual_chunk_access is not None:
                config = await self._add_virtual_chunk_containers(
                    org=org, user=user, config=config, authorize_virtual_chunk_access=authorize_virtual_chunk_access
                )

                # fetch credentials to access buckets containing virtual chunks
                prefixes_credential_mapping = await self.containers_credentials_for_buckets(
                    org, containers_to_buckets_map=dict(authorize_virtual_chunk_access)
                )
            else:
                # TODO: make icechunk accept an empty dict instead of None
                prefixes_credential_mapping = None

            create_kwargs: dict[str, object] = {
                "config": config,
                "authorize_virtual_chunk_access": prefixes_credential_mapping,
                "spec_version": spec_version,
            }

            ic_repo = IcechunkRepository.create(
                icechunk_storage,
                **create_kwargs,  # type: ignore[arg-type]
            )

            ic_repo.set_default_commit_metadata({"author_name": author.name, "author_email": author.email})

            return ic_repo

        except (IcechunkError, ValueError):
            # If the repo fails to create, we need to delete the repo model
            await mstore.delete_database(repo_name, imsure=True, imreallysure=True, immediate=True, retain_data=True)
            raise

    async def import_repo(
        self,
        name: OrgAndRepoName,
        bucket_config_nickname: BucketNickname,
        prefix: str,
        *,
        description: str | None = None,
        metadata: RepoMetadataT | None = None,
        authorize_virtual_chunk_access: Mapping[BucketPrefix, BucketNickname] | None = None,
        storage_options: StorageOptions | None = None,
    ) -> IcechunkRepository:
        """Create a new Arraylake Repo by importing an existing Icechunk Repository.

        Args:
            name: Full name of the repo to create (of the form [ORG]/[REPO]).
            bucket_config_nickname: Bucket in which the underlying Icechunk repo exists.
            prefix: Prefix in which the Icechunk repo exists in the bucket.
            description: Optional description for the repo.
            metadata: Optional dictionary of metadata to tag the repo with.
                Dictionary values can be a scalar (string, int, float, bool, or None) or a list of scalars.
            authorize_virtual_chunk_access: A mapping from virtual chunk container prefixes to bucket nicknames.
                Credentials will be fetched for these buckets based on the auth configuration
                and used for the containers. Must be supplied as complete urls.
            storage_options: Optional storage options for the underlying Icechunk storage.
                Currently supports `network_stream_timeout_seconds` for S3, Tigris, and R2 storage.

        Returns:
            icechunk.Repository object for the repo.
        """
        org, repo_name = _parse_org_and_repo(name)
        mstore = self._metastore_for_org(org)

        user = await mstore.get_user()
        author: Author = user.as_author()

        repo_model = await mstore.import_database(
            repo_name,
            bucket_config_nickname,
            prefix=prefix,
            kind=RepoKind.Icechunk,
            description=description,
            metadata=metadata,
        )

        # Raise a warning about token scoping for Azure delegated credentials
        if repo_model.bucket and repo_model.bucket.auth_config and repo_model.bucket.auth_config.method == "azure_credential_delegation":
            warnings.warn(
                "This bucket uses Azure credential delegation, so credentials cover the whole container, not only this repo. "
                "Users who can write to this repo can also write to every other blob in the container. "
                "Do not keep other data in this container.",
                UserWarning,
            )

        try:
            icechunk_storage = await self._get_icechunk_storage_from_repo_model(
                repo_model, user_id=user.id, storage_options=storage_options
            )

            if authorize_virtual_chunk_access is not None:
                config = await self._add_virtual_chunk_containers(
                    org=org, user=user, config=None, authorize_virtual_chunk_access=authorize_virtual_chunk_access
                )

                # fetch credentials to access buckets containing virtual chunks
                prefixes_credential_mapping = await self.containers_credentials_for_buckets(
                    org, containers_to_buckets_map=dict(authorize_virtual_chunk_access)
                )

                # Warn that VCCs won't be persisted when importing
                warnings.warn(
                    "New virtual chunk containers will not be persisted to the icechunk repo config. "
                    "If you want future `client.get_repo` calls to be authorized to access the same virtual chunks, please now modify the config explicitly. "
                    "You can do this using `client.update_virtual_chunk_containers()` with the same mapping, i.e: "
                    f"`client.update_virtual_chunk_containers({name!r}, add={dict(authorize_virtual_chunk_access)})`. "
                    "Note that this requires write access to the location of the icechunk repository, so will not work for anonymous access buckets, for example.",
                    UserWarning,
                )
            else:
                config = None
                prefixes_credential_mapping = None

            if repo_model.bucket is not None:
                config = apply_bucket_repo_config(repo_model.bucket, config)

            ic_repo = IcechunkRepository.open(
                icechunk_storage,
                config=config,
                authorize_virtual_chunk_access=prefixes_credential_mapping,
            )

            ic_repo.set_default_commit_metadata({"author_name": author.name, "author_email": author.email})

            return ic_repo

        except (IcechunkError, ValueError):
            # If the repo fails to create, we need to delete the repo model
            await mstore.delete_database(repo_name, imsure=True, imreallysure=True, immediate=True, retain_data=True)
            raise

    async def subscribe_to_listing(
        self,
        name: OrgAndRepoName,
        listing_id: str,
        *,
        subscription_type: SubscriptionType = SubscriptionType.DIRECT,
        target_filter: DatasetFilter | None = None,
        bucket_config_nickname: BucketNickname | None = None,
        prefix: str | None = None,
        description: str | None = None,
        metadata: RepoMetadataT | None = None,
    ) -> RepoModel:
        """Subscribe to an exchange listing, creating a new subscriber repo.

        Example usage:

            ```python
            from arraylake import AsyncClient
            from arraylake.types import DatasetFilter, NodeFilter, SubscriptionType

            aclient = AsyncClient()
            await aclient.subscribe_to_listing("my-org/era5", "<listing-id>")
            await aclient.subscribe_to_listing(
                "my-org/era5-temperature",
                "<listing-id>",
                subscription_type=SubscriptionType.FILTERED,
                target_filter=DatasetFilter(nodes=NodeFilter(include_paths=["/temperature"])),
                bucket_config_nickname="my-bucket",
            )
            ```

        Args:
            name: Full name of the subscriber repo to create (of the form [ORG]/[REPO]).
            listing_id: ID of the exchange listing to subscribe to.
            subscription_type: `direct` reads the provider's data in place and is the only type
                free listings allow. `filtered` and `private` copy data into your own bucket and
                require a paid listing.
            target_filter: Groups and arrays to copy. Required for `filtered` and `private`,
                not allowed for `direct`.
            bucket_config_nickname: Bucket for the copied data. Used by `filtered` and `private`.
                Defaults to the org's default bucket.
            prefix: Optional prefix in the bucket. If not provided, one is generated.
            description: Optional description for the repo.
            metadata: Optional dictionary of metadata to tag the repo with.
                Dictionary values can be a scalar (string, int, float, bool, or None) or a list of scalars.

        Returns:
            The subscriber repo. `filtered` and `private` data arrives in the background, so the
            repo can be empty right after this call returns. Open it with `get_repo`.
        """
        org, repo_name = _parse_org_and_repo(name)
        body = RepoSubscribeBody(
            name=repo_name,
            exchange_listing_id=listing_id,
            subscription_type=subscription_type,
            target_filter=target_filter,
            bucket_nickname=bucket_config_nickname,
            prefix=prefix,
            description=description,
            metadata=metadata,
        )
        return await self._metastore_for_org(org).subscribe_to_listing(body)

    async def claim_subscription(
        self,
        name: OrgAndRepoName,
        claim_code: str,
        *,
        bucket_config_nickname: BucketNickname | None = None,
        prefix: str | None = None,
        description: str | None = None,
        metadata: RepoMetadataT | None = None,
    ) -> RepoModel:
        """Redeem a subscription claim code, creating a new subscriber repo.

        A provider issues a claim code for a subscription they set up for you.

        Args:
            name: Full name of the subscriber repo to create (of the form [ORG]/[REPO]).
            claim_code: The claim code from the provider.
            bucket_config_nickname: Bucket for the copied data when the subscription is `filtered`
                or `private`. Defaults to the org's default bucket.
            prefix: Optional prefix in the bucket. If not provided, one is generated.
            description: Optional description for the repo.
            metadata: Optional dictionary of metadata to tag the repo with.
                Dictionary values can be a scalar (string, int, float, bool, or None) or a list of scalars.

        Returns:
            The subscriber repo. Open it with `get_repo`.
        """
        org, repo_name = _parse_org_and_repo(name)
        body = RepoClaimBody(
            name=repo_name,
            claim_code=claim_code,
            bucket_nickname=bucket_config_nickname,
            prefix=prefix,
            description=description,
            metadata=metadata,
        )
        return await self._metastore_for_org(org).claim_subscription(body)

    async def _get_icechunk_storage_from_repo_model(
        self,
        repo_model: RepoModel,
        user_id: UUID,
        credentials_override: icechunk.AnyCredential | None = None,
        storage_options: StorageOptions | None = None,
    ) -> icechunk.Storage:
        """Get the icechunk storage object from a repo model.

        Args:
            repo_model: The repo model object.
            credentials_override: Optional credentials to use for the storage object.
            storage_options: Optional storage options to pass to the Icechunk storage
                creation functions. Currently supports `network_stream_timeout_seconds`
                for S3, Tigris, and R2 storage.

        Returns:
            icechunk.Storage object for the repo.
        """
        from arraylake import __version__ as arraylake_version

        if not repo_model.subscription and not repo_model.bucket:
            raise ValueError(f"Repo {repo_model.org}/{repo_model.name} has no storage bucket.")

        effective_bucket = repo_model.bucket
        effective_prefix = repo_model.prefix
        if repo_model.subscription and not repo_model.bucket:
            if repo_model.subscription.parent_repo:
                effective_bucket = repo_model.subscription.parent_repo.bucket
                effective_prefix = repo_model.subscription.parent_repo.prefix

        if effective_bucket is None:
            raise ValueError(f"Repo {repo_model.org}/{repo_model.name} has no storage bucket.")

        credential_refresh_func = self._maybe_get_credential_refresh_func_for_icechunk(
            bucket=effective_bucket, mstore_config=self._metastore_config(repo_model.org, anonymous=False), repo_name=repo_model.name
        )
        if credential_refresh_func is None:
            # We can't pass credentials to icechunk if we have a credential refresh function
            credentials = (
                credentials_override
                if credentials_override
                else await self._maybe_get_credentials_for_icechunk(bucket=effective_bucket, org=repo_model.org, repo_name=repo_model.name)
            )
        else:
            credentials = None

        # If config is not set, set scatter_initial_credentials to True by default
        scatter_initial_credentials = arraylake_config.get("icechunk.scatter_initial_credentials", True)

        return _get_icechunk_storage_obj(
            bucket_config=effective_bucket,
            prefix=effective_prefix,
            credential_type=_get_credential_type(credentials, credential_refresh_func),
            credentials=credentials,
            credential_refresh_func=credential_refresh_func,
            scatter_initial_credentials=scatter_initial_credentials,
            arraylake_version=arraylake_version,
            user_id=user_id,
            storage_options=storage_options,
        )

    async def get_icechunk_storage(self, name: OrgAndRepoName, credentials_override=None) -> icechunk.Storage:
        """Gets the icechunk storage object for the repo.

        Args:
            repo_name: Full name of the repo (of the form [ORG]/[REPO])
            credentials_override:
                Optional credentials to use for the storage object.
                If not provided, the credentials will be fetched from
                the bucket config.

        Returns:
            icechunk.Storage object for the repo.
        """
        org, repo_name = _parse_org_and_repo(name)

        mstore = self._metastore_for_org(org)

        # fetch everything we need from the metastore concurrently
        repo_model_raw, user_raw = await async_gather_tasks(
            mstore.get_database(repo_name),
            mstore.get_user(),
        )

        if not isinstance(repo_model_raw, RepoModel):
            raise ValueError("Expected Repo object from metastore")
        if isinstance(user_raw, RepoModel):
            raise ValueError("Expected UserInfo or ApiTokenInfo from metastore")

        user_id = UUID(str(user_raw.id)) if not isinstance(user_raw.id, UUID) else user_raw.id

        return await self._get_icechunk_storage_from_repo_model(repo_model_raw, user_id, credentials_override)

    async def get_icechunk_container_credentials_from_bucket(
        self,
        org: OrgName,
        bucket_config_nickname: BucketNickname,
    ) -> ICECHUNK_ANY_CREDENTIAL:
        """Get the icechunk virtual container credentials for a given bucket.

        Args:
            org: The organization the bucket belongs to.
            bucket_config_nickname: Nickname of the bucket to get credentials for.

        Returns:
            icechunk.Credentials.S3 | icechunk.Credentials.Gcs: The icechunk virtual chunk credentials for the bucket.
        """
        return await self._get_icechunk_container_credentials_from_bucket(
            org=org,
            bucket_config_nickname=bucket_config_nickname,
            forbid_configs_unsafe_for_virtual_chunks=False,
        )

    async def _get_icechunk_container_credentials_from_bucket(
        self,
        org: OrgName,
        bucket_config_nickname: BucketNickname,
        forbid_configs_unsafe_for_virtual_chunks: bool,
    ) -> ICECHUNK_ANY_CREDENTIAL:
        """
        A private version of ``get_icechunk_container_credentials_from_bucket``, which also includes an additional argument to forbid all bucket configs deemed unsafe for use with virtual chunks.
        """
        bucket = await self.get_bucket_config(org=org, nickname=bucket_config_nickname)

        if forbid_configs_unsafe_for_virtual_chunks:
            forbid_unsafe_virtual_bucket_configs(bucket=bucket, bucket_nickname=bucket_config_nickname)

        credential_refresh_func = self._maybe_get_credential_refresh_func_for_icechunk(
            bucket=bucket, mstore_config=self._metastore_config(org, anonymous=False), repo_name=None
        )
        if credential_refresh_func is None:
            credentials = await self._maybe_get_credentials_for_icechunk(bucket=bucket, org=org, repo_name=None)
        else:
            credentials = None

        # Azure credentials are not supported for virtual chunks yet
        if isinstance(credentials, AzureCredentials):
            credentials = None

        return get_icechunk_container_credentials(
            bucket_platform=bucket.platform, credentials=credentials, credential_refresh_func=credential_refresh_func
        )

    async def containers_credentials_for_buckets(
        self,
        org: OrgName,
        containers_to_buckets_map: dict[BucketPrefix, BucketNickname] = {},
        **kwargs: str,
    ) -> dict[BucketPrefix, icechunk.AnyCredential | None]:
        """Builds a map of credentials for icechunk virtual chunk containers
        from the provided bucket nicknames and calls icechunk.containers_credentials
        on this mapping.

        Args:
            org: The organization the buckets belong to.
            containers_to_buckets_map:
                A dictionary mapping virtual chunk container names to bucket nicknames.

        Returns:
            A dictionary mapping container names to icechunk virtual chunk credentials.
        """
        return await self._containers_credentials_for_buckets(
            org=org,
            containers_to_buckets_map=containers_to_buckets_map,
            forbid_configs_unsafe_for_virtual_chunks=False,
            **kwargs,
        )

    async def _containers_credentials_for_buckets(
        self,
        org: OrgName,
        containers_to_buckets_map: Mapping[BucketPrefix, BucketNickname] = {},
        forbid_configs_unsafe_for_virtual_chunks=False,
        **kwargs: str,
    ) -> dict[BucketPrefix, icechunk.AnyCredential | None]:
        """
        A private version of ``container_credentials_for_buckets``, which also includes an additional argument to forbid all bucket setups deemed unsafe for use with virtual chunks.
        """

        # We always run this check because there is no legitimate reason to use a `file:///` url prefix with Arraylake
        forbid_unsafe_virtual_chunk_containers(list(containers_to_buckets_map.keys()))

        containers_to_nicknames_map = {**containers_to_buckets_map, **kwargs}

        for container_name, bucket_nickname in containers_to_nicknames_map.items():
            if not isinstance(bucket_nickname, str):
                raise ValueError(f"Invalid bucket nickname {bucket_nickname} for container {container_name}.")

        # concurrently fetch all the credentials needed
        credentials = await async_gather_tasks(
            *[
                self._get_icechunk_container_credentials_from_bucket(
                    org=org,
                    bucket_config_nickname=bucket_nickname,
                    forbid_configs_unsafe_for_virtual_chunks=forbid_configs_unsafe_for_virtual_chunks,
                )
                for bucket_nickname in containers_to_nicknames_map.values()
            ]
        )

        credentials_map: Mapping[str, ICECHUNK_ANY_CREDENTIAL] = {
            container_name: creds for container_name, creds in zip(containers_to_nicknames_map.keys(), credentials)
        }

        return icechunk.containers_credentials(credentials_map)  # type: ignore[arg-type]

    async def authorize_virtual_chunk_access(
        self,
        name: OrgAndRepoName,
        authorize_virtual_chunk_access: Mapping[BucketPrefix, BucketNickname],
    ) -> None:
        """
        Set virtual chunk containers on the underlying Icechunk repo.

        Deprecated: use `update_virtual_chunk_containers` instead, which can also remove
        containers and returns the resulting mapping.

        Args:
            name: Full name of the repo to create (of the form [ORG]/[REPO])
            authorize_virtual_chunk_access: A mapping from virtual chunk container prefixes to bucket nicknames.
                Credentials will be fetched for these buckets based on the auth configuration
                and used for the containers. Must be supplied as complete urls. Used for Icechunk repos only.
        """
        warn_authorize_virtual_chunk_access_method_deprecated()
        await self.update_virtual_chunk_containers(name, add=authorize_virtual_chunk_access)

    async def update_virtual_chunk_containers(
        self,
        name: OrgAndRepoName,
        *,
        add: Mapping[BucketPrefix, BucketNickname] | None = None,
        remove: Iterable[BucketPrefix] | None = None,
    ) -> Mapping[BucketPrefix, BucketNickname | None]:
        """
        Add and/or remove virtual chunk containers on the underlying Icechunk repo.

        Containers not mentioned in `add` or `remove` are left alone, so this can be used to
        authorize access to an additional storage location without re-listing the existing ones.
        Requires write access to the repo.

        Args:
            name: Full name of the repo (of the form [ORG]/[REPO]).
            add: A mapping from virtual chunk container prefixes to bucket nicknames to authorize.
                Prefixes must be supplied as complete urls (e.g. `s3://my-bucket/legacy/`), and each
                bucket nickname must refer to an existing bucket config in the org. A prefix that is
                already authorized is remapped to the given bucket. Used for Icechunk repos only.
            remove: Virtual chunk container prefixes to deauthorize. Prefixes that are not currently
                authorized are ignored. A mapping may be passed here too, in which case its keys are used.

        Returns:
            The resulting mapping from virtual chunk container prefixes to bucket config nicknames.
            Nicknames may be None if a VCC could not be resolved to a bucket config.

        Examples:
            ```python
            await aclient.update_virtual_chunk_containers(
                "earthmover/my-repo",
                add={"s3://another-bucket/data/": "another-bucket-config"},
                remove=["s3://old-bucket/legacy/"],
            )
            ```
        """
        if not add and not remove:
            raise ValueError("Must pass at least one of `add` or `remove`.")

        org, repo_name = _parse_org_and_repo(name)
        mstore = self._metastore_for_org(org)
        return await mstore.patch_virtual_chunk_containers(
            repo_name,
            add=dict(add or {}),
            remove=list(remove or []),
        )

    async def _add_virtual_chunk_containers(
        self,
        org: OrgName,
        user,
        config: icechunk.RepositoryConfig | None,
        authorize_virtual_chunk_access: Mapping[BucketPrefix, BucketNickname],
    ) -> icechunk.RepositoryConfig:
        """Add virtual chunk containers to an `icechunk.RepositoryConfig` instance."""

        if config is None:
            # this should only change config fields that are explicitly set
            config = RepositoryConfig()

        # we list the unsafe ones too here instead of only the pre-authorized ones as `create_virtual_chunk_containers` will forbid the unsafe ones with a clear error message anyway
        bucket_configs = await self.list_bucket_configs(org=org)

        for prefix, nickname in authorize_virtual_chunk_access.items():
            matching_bucket_configs = [bucket for bucket in bucket_configs if bucket.nickname.lower() == nickname.lower()]

            if not matching_bucket_configs:
                raise ValueError(f"No existing bucket config found in org {org} with nickname {nickname}")

            container = create_virtual_chunk_container(
                bucket_config=matching_bucket_configs[0],
                prefix=prefix,
                user_id=user.id,
            )

            config.set_virtual_chunk_container(container)

        return config

    async def get_virtual_chunk_containers(self, name: OrgAndRepoName) -> Mapping[BucketPrefix, BucketNickname | None]:
        """
        Get virtual chunk containers for this repo and the buckets containing the data they refer to.

        Args:
            name: Full name of the repo (of the form [ORG]/[REPO]).

        Returns:
            A mapping from virtual chunk container prefixes to bucket config nicknames.
            Nicknames may be None if the VCC could not be resolved to a bucket config.
        """
        org, repo_name = _parse_org_and_repo(name)
        mstore = self._metastore_for_org(org)
        return await mstore.get_virtual_chunk_containers(repo_name)

    async def modify_repo(
        self,
        name: OrgAndRepoName,
        description: str | None = None,
        add_metadata: RepoMetadataT | None = None,
        remove_metadata: list[str] | None = None,
        update_metadata: RepoMetadataT | None = None,
        optimization_config: OptimizationConfig | None = None,
    ) -> None:
        """Modify a repo's metadata, description, or optimization config.

        Args:
            name: Full name of the repo (of the form [ORG]/[REPO])
            description: Optional description for the repo.
            add_metadata: Optional dictionary of metadata to add to the repo.
                Dictionary values can be a scalar (string, int, float, bool, or None) or a list of scalars.
                Cannot use if the key already exists in the metadata.
            remove_metadata: List of metadata keys to remove from the repo.
            update_metadata: Optional dictionary of metadata to update on the repo.
                Dictionary values can be a scalar (string, int, float, bool, or None) or a list of scalars.
            optimization_config: Optional optimization configuration for the repo.
        """
        org, repo_name = _parse_org_and_repo(name)
        mstore = self._metastore_for_org(org)
        await mstore.modify_database(
            repo_name,
            description=description,
            add_metadata=add_metadata,
            remove_metadata=remove_metadata,
            update_metadata=update_metadata,
            optimization_config=optimization_config,
        )

    async def delete_repo(
        self,
        name: OrgAndRepoName,
        *,
        imsure: bool = False,
        imreallysure: bool = False,
        immediate: bool = False,
        retain_data: bool = False,
    ) -> None:
        """Delete a repo.

        By default the repo enters a recoverable "ghost" state for a grace
        period (currently 7 days) and the bucket bytes are reclaimed by the
        daily cleanup job after that. A repo in the ghost state can be brought
        back through the web app.

        Args:
            name: Full name of the repo to delete (of the form [ORG]/[REPO])
            imsure, imreallysure: confirm you intend to delete this repo
            immediate: skip the grace period and move straight to cleanup.
                A repo with no bucket data of its own (a direct exchange
                subscription, or an anonymous read-only bucket) is removed
                synchronously regardless of retain_data.
            retain_data: leave the bucket bytes alone; only remove Arraylake
                metadata
        """
        org, repo_name = _parse_org_and_repo(name)
        mstore = self._metastore_for_org(org)
        await mstore.delete_database(
            repo_name,
            imsure=imsure,
            imreallysure=imreallysure,
            immediate=immediate,
            retain_data=retain_data,
        )

    async def _set_repo_status(
        self, qualified_repo_name: OrgAndRepoName, mode: RepoOperationMode, message: str | None = None
    ) -> RepoOperationStatusResponse:
        """Sets the repo status to the given mode.

        Args:
            qualified_repo_name: Full name of the repo (of the form [ORG]/[REPO])
            mode: The mode to set the repo to.
            message: Optional message to associate with the mode change.

        Returns:
            RepoOperationStatusResponse object containing mode change outputs.
        """
        org, repo_name = _parse_org_and_repo(qualified_repo_name)
        mstore = self._metastore_for_org(org)
        return await mstore.set_repo_status(repo_name, mode, message)

    async def _bucket_id_for_nickname(self, mstore: HttpMetastore, nickname: BucketNickname) -> UUID:
        buckets = await mstore.list_bucket_configs()
        bucket_id = next((b.id for b in buckets if b.nickname.lower() == nickname.lower()), None)
        if not bucket_id:
            raise BucketNotFoundError(nickname)
        return bucket_id

    def _make_bucket_config(
        self,
        *,
        nickname: BucketNickname,
        uri: str,
        region_name: str | None = None,
        endpoint_url: str | None = None,
        use_ssl: bool | None = None,
        force_path_style: bool | None = None,
        extra_config: dict | None = None,
        auth_config: dict | None = None,
    ) -> dict:
        if not nickname:
            raise ValueError("nickname must be specified if uri is provided.")

        # Build extra_config from explicit parameters, with extra_config dict as fallback
        # for backwards compatibility. Explicit parameters take precedence.
        merged_extra_config: dict[str, str | bool] = {}
        if extra_config is not None:
            warnings.warn(
                "Passing 'extra_config' as a dict is deprecated. "
                "Use the explicit keyword arguments instead: region_name, endpoint_url, use_ssl, force_path_style.",
                DeprecationWarning,
                stacklevel=3,
            )
            merged_extra_config.update(extra_config)
        if region_name is not None:
            merged_extra_config["region_name"] = region_name
        if endpoint_url is not None:
            merged_extra_config["endpoint_url"] = endpoint_url
        if use_ssl is not None:
            merged_extra_config["use_ssl"] = use_ssl
        if force_path_style is not None:
            merged_extra_config["force_path_style"] = force_path_style

        # unpack optionals
        if auth_config is None:
            auth_config = {"method": "anonymous"}

        # parse uri and get prefix
        res = urlparse(uri)
        platform: Literal["s3", "gs", "s3-compatible", "azure"] | None = (
            "s3" if res.scheme == "s3" else "gs" if res.scheme == "gs" else "azure" if res.scheme == "az" else None
        )
        if platform == "s3" and merged_extra_config.get("endpoint_url"):
            platform = "s3-compatible"
        if platform not in ["s3", "gs", "s3-compatible", "azure"]:
            raise ValueError(f"Invalid platform {platform} for uri {uri}")
        name = res.netloc
        prefix = res.path[1:] if res.path.startswith("/") else res.path  # is an empty string if not specified

        valid_methods = [
            "customer_managed_role",
            "aws_customer_managed_role",
            "gcp_customer_managed_role",
            "r2_customer_managed_role",
            "s3_compatible_web_identity",
            "azure_credential_delegation",
            "anonymous",
            "hmac",
        ]
        if "method" not in auth_config or auth_config["method"] not in valid_methods:
            raise ValueError(f"invalid auth_config, must provide method key {valid_methods}")

        if prefix != "" and auth_config["method"] == "hmac":
            warnings.warn(
                "HMAC bucket permissions cannot be downscoped to a specific prefix. "
                f"You are creating a BucketConfig for a bucket with HMAC authentication, but also specifying the object store prefix {prefix}. "
                "Arraylake cannot guarantee that the credentials are scoped only to the requested prefix due to how HMAC credentials work. "
                f"The scope of HMAC credentials is set once, when created, and there is no way for Arraylake to verify that the credentials that exist for your bucket are restricted only to the prefix {prefix}. "
                "Consider using delegated credentials instead. Please see https://docs.earthmover.io/setup/manage-storage#configuring-hmac for more details.",
                UserWarning,
            )

        return dict(
            platform=platform,
            name=name,
            prefix=prefix,
            nickname=nickname,
            extra_config=merged_extra_config,
            auth_config=auth_config,
        )

    async def create_bucket_config(
        self,
        *,
        org: OrgName,
        nickname: BucketNickname,
        uri: URI,
        region_name: str | None = None,
        endpoint_url: str | None = None,
        use_ssl: bool | None = None,
        force_path_style: bool | None = None,
        extra_config: dict | None = None,
        auth_config: dict | None = None,
    ) -> BucketResponse:
        """Create a new bucket config entry.

        NOTE: This does not create any actual buckets in the object store.

        Args:
            org: Name of the org.
            nickname: Bucket nickname (e.g. ``"my-s3-bucket"``).
            uri: The URI of the object store, of the form
                ``platform://bucket_name[/prefix]`` (e.g. ``"s3://my-bucket/prefix"``).
            region_name: Cloud region for the bucket (e.g. ``"us-west-2"``).
                Required for S3 buckets.
            endpoint_url: Custom endpoint URL for S3-compatible storage
                (e.g. ``"https://account-id.r2.cloudflarestorage.com"``).
                Setting this automatically marks the bucket as S3-compatible.
            use_ssl: Whether to use HTTPS for storage connections.
                Defaults to ``True``. Set to ``False`` for local or insecure endpoints.
                Only applies to S3-type buckets.
            force_path_style: Use path-style URLs (``endpoint/bucket``) instead of
                virtual-hosted style (``bucket.endpoint``). Defaults to ``False`` when
                ``use_ssl=True``, ``True`` when ``use_ssl=False``. Often required for
                S3-compatible storage. Only applies to S3-type buckets.
            extra_config: Dictionary of additional config options. Prefer using the
                explicit parameters above when possible. Keys set here are overridden
                by any explicit parameters that are also provided.
            auth_config: Dictionary of auth parameters. Must include a ``"method"`` key.
                Defaults to ``{"method": "anonymous"}``. Anonymous (public) Azure
                containers must also set ``storage_account`` in this dict.
        """
        validated = NewBucket(
            **self._make_bucket_config(
                nickname=nickname,
                uri=uri,
                region_name=region_name,
                endpoint_url=endpoint_url,
                use_ssl=use_ssl,
                force_path_style=force_path_style,
                extra_config=extra_config,
                auth_config=auth_config,
            )
        )
        mstore = self._metastore_for_org(org)
        bucket = await mstore.create_bucket_config(validated)
        return bucket

    async def set_default_bucket_config(self, *, org: OrgName, nickname: BucketNickname) -> None:
        """Set the organization's default bucket for any new repos

        Args:
            nickname: Nickname of the bucket config to set as default.
        """
        mstore = self._metastore_for_org(org)
        bucket_id = await self._bucket_id_for_nickname(mstore, nickname)
        await mstore.set_default_bucket_config(bucket_id)

    async def get_bucket_config(self, *, org: OrgName, nickname: BucketNickname) -> BucketResponse:
        """Get a bucket's configuration

        Args:
            org: Name of the org
            nickname: Nickname of the bucket config to retrieve.
        """
        mstore = self._metastore_for_org(org)
        bucket_id = await self._bucket_id_for_nickname(mstore, nickname)
        bucket = await mstore.get_bucket_config(bucket_id)
        return bucket

    async def get_obstore_for_bucket(
        self, *, org: OrgName, nickname: BucketNickname, access: Literal["read", "write"] = "read"
    ) -> obs.store.ObjectStore:
        """Get an obstore ObjectStore for the named bucket.

        Resolves the bucket nickname, fetches scoped credentials, and returns an
        ``obstore.store.S3Store``, ``GCSStore``, or ``AzureStore`` ready for use.

        Defaults to read-only credentials. Pass ``access="write"`` to request a
        read+write store; that variant requires ``CAN_WRITE_REPOS`` on the org.

        For buckets using delegated credentials on S3 or GCS, the returned store
        refreshes its credentials automatically, so operations that outlive a single
        credential lifetime (large listings, long uploads) don't fail with an expired
        token. Other auth types (HMAC, anonymous, bucket policy) and Azure get static
        credentials, since there is nothing to re-vend or no obstore hook to use.

        Requires the optional ``obstore`` extra (``pip install arraylake[obstore]``).

        Args:
            org: Name of the org that owns the bucket.
            nickname: Nickname of the bucket config.
            access: ``"read"`` (default) or ``"write"``.

        Returns:
            An obstore ObjectStore scoped to the bucket and its configured prefix.

        Raises:
            ImportError: If the optional ``obstore`` extra is not installed.
        """
        # Fail fast before making any API calls if obstore isn't available.
        try:
            import obstore  # noqa: F401
        except ImportError as e:
            raise ImportError(
                "The 'obstore' package is required for this functionality but is not installed. "
                "Install it with: pip install 'arraylake[obstore]'"
            ) from e
        bucket = await self.get_bucket_config(org=org, nickname=nickname)
        creds = await self._maybe_get_credentials_for_icechunk(bucket, org, repo_name=None, bucket_access=access)
        credential_provider = maybe_get_credential_provider(self, bucket, org, access, creds)
        return bucket.as_obstore_store(creds, credential_provider=credential_provider)

    async def list_bucket_configs(self, org: OrgName) -> list[BucketResponse]:
        """List all bucket config entries

        Args:
            org: Name of the organization.
        """
        mstore = self._metastore_for_org(org)
        return await mstore.list_bucket_configs()

    async def list_repos_for_bucket_config(self, *, org: OrgName, nickname: BucketNickname) -> RepoList:
        """List repos using a given bucket.

        Args:
            org: Name of the org
            nickname: Nickname of the bucket configuration.
        """
        mstore = self._metastore_for_org(org)
        bucket_id = await self._bucket_id_for_nickname(mstore, nickname)
        repos = await mstore.list_repos_for_bucket_config(bucket_id)
        return RepoList(repos, org=org)

    async def delete_bucket_config(
        self, *, org: OrgName, nickname: BucketNickname, imsure: bool = False, imreallysure: bool = False
    ) -> None:
        """Delete a bucket config entry

        NOTE: If a bucket config is in use by one or more repos, it cannot be
        deleted. This does not actually delete any buckets in the object store.

        Args:
            org: Name of the org
            nickname: Nickname of the bucket config to delete.
            imsure, imreallysure: confirm you intend to delete this bucket config
        """
        if not (imsure and imreallysure):
            raise ValueError("imsure and imreallysure must be set to True")
        mstore = self._metastore_for_org(org)
        bucket_id = await self._bucket_id_for_nickname(mstore, nickname)
        await mstore.delete_bucket_config(bucket_id)

    async def set_virtual_chunk_access_policy(
        self,
        org: OrgName,
        *,
        bucket_nickname: BucketNickname,
        subprefix: str = "",
        visibility: RepoVisibility | None = None,
        public: bool | None = None,
    ) -> ExplicitVirtualChunkAccessPolicyResponse:
        """Set an explicit virtual chunk access policy on this org.

        Args:
            org: Name of the organization.
            bucket_nickname: Nickname of the bucket config to associate with this VCAP.
            subprefix: Subprefix within the bucket for this VCAP.
            visibility: ``PRIVATE`` (the default), ``AUTHENTICATED_PUBLIC``, or ``PUBLIC`` (also
                readable without an account). Each level is a separate VCAP.
            public: Deprecated. True gives ``AUTHENTICATED_PUBLIC``, False gives ``PRIVATE``.
        """
        visibility = _vcap_visibility(visibility, public) or RepoVisibility.PRIVATE
        mstore = self._metastore_for_org(org)
        bucket_id = await self._bucket_id_for_nickname(mstore, bucket_nickname)
        vcap = await mstore.set_virtual_chunk_access_policy(
            bucket_id=str(bucket_id),
            subprefix=subprefix.strip("/"),
            visibility=visibility,
        )
        return ExplicitVirtualChunkAccessPolicyResponse.model_validate(vcap.model_dump())

    async def list_virtual_chunk_access_policies(self, org: OrgName) -> list[ExplicitVirtualChunkAccessPolicyResponse]:
        """List explicit virtual chunk access policies on this org.

        Args:
            org: Name of the organization.
        """
        mstore = self._metastore_for_org(org)
        vcaps = await mstore.list_virtual_chunk_access_policies()
        return [ExplicitVirtualChunkAccessPolicyResponse.model_validate(v.model_dump()) for v in vcaps if v.use_case == "explicit"]

    async def delete_virtual_chunk_access_policy(
        self,
        org: OrgName,
        *,
        bucket_nickname: BucketNickname,
        subprefix: str,
        visibility: RepoVisibility | None = None,
        public: bool | None = None,
    ) -> None:
        """Delete a virtual chunk access policy from this org (idempotent).

        Args:
            org: Name of the organization.
            bucket_nickname: Nickname of the bucket config for the VCAP.
            subprefix: Subprefix of the VCAP to delete.
            visibility: Visibility level of the VCAP to delete.
            public: Deprecated. True means ``AUTHENTICATED_PUBLIC``, False means ``PRIVATE``.
        """
        visibility = _vcap_visibility(visibility, public)
        if visibility is None:
            raise ValueError("Pass visibility.")
        mstore = self._metastore_for_org(org)
        bucket_id = await self._bucket_id_for_nickname(mstore, bucket_nickname)
        await mstore.delete_virtual_chunk_access_policy(
            bucket_id=str(bucket_id),
            subprefix=subprefix.strip("/"),
            visibility=visibility,
        )

    async def login(self, *, browser: bool = False) -> None:
        """Login to ArrayLake.

        Args:
            browser: if True, open the browser to the login page
        """
        handler = get_auth_handler(api_endpoint=self.service_uri)
        await handler.login(browser=browser)

    async def logout(self) -> None:
        """Log out of ArrayLake."""
        handler = get_auth_handler(api_endpoint=self.service_uri)
        await handler.logout()

    async def get_auth_headers(self) -> dict[str, str]:
        """HTTP headers that authenticate a request to Arraylake as this client.

        Uses the client's API token if set (``token=`` or ``ARRAYLAKE_TOKEN``), otherwise the
        cached ``al auth login`` session, refreshed first if it has expired or is about to.
        Use these for direct HTTP calls (e.g. compute services, SQL drivers) rather than
        reading token files. Call again for each request batch: login tokens expire.

        Returns:
            dict: Request headers of the form ``{"Authorization": "Bearer <token>"}``.
        """
        token = self.token or await asyncio.to_thread(get_fresh_id_token, self.service_uri)
        return {"Authorization": f"Bearer {token}"}

    async def get_api_client_from_token(self, org: OrgName, token: str) -> ApiClientResponse:
        """Fetch the user corresponding to the provided token"""
        mstore = self._metastore_for_org(org)
        api_client = await mstore.get_api_client_from_token(token)
        return api_client

    async def get_permission_check(self, org: OrgName, principal_id: str, resource: str, action: OrgActions | RepoActions) -> bool:
        """Verify whether the provided principal has permission to perform the
        action against the resource"""
        mstore = self._metastore_for_org(org)
        is_approved = await mstore.get_permission_check(principal_id, resource, action)
        return is_approved

    def get_services(self, org: OrgName) -> AsyncComputeClient:
        """Get the compute client services for the given org.

        Args:
            org: Name of the org
        """
        return AsyncComputeClient(service_uri=self.service_uri, token=self.token, org=org)


class Client:
    """Client for interacting with ArrayLake.

    Args:
        service_uri (str):
            [Optional] The service URI to target.
        token (str):
            [Optional] API token for service account authentication.
        cache_credentials (bool):
            [Optional] When True (default), delegated bucket credentials are
            served from a process-wide cache. Set to False for server-side
            contexts that should not retain credentials in memory.
    """

    aclient: AsyncClient

    def __init__(self, service_uri: str | None = None, token: str | None = None, cache_credentials: bool = True) -> None:
        self.aclient = AsyncClient(service_uri=service_uri, token=token, cache_credentials=cache_credentials)

    @property
    def service_uri(self) -> str:
        """The service URI to target."""
        return self.aclient.service_uri

    @property
    def token(self) -> str | None:
        """API token for service account authentication."""
        return self.aclient.token

    def __repr__(self):
        return f"arraylake.Client(service_uri='{self.service_uri}')"

    def list_repos(self, org: OrgName, filter_metadata: RepoMetadataT | None = None, include_ghosts: bool = False) -> RepoList:
        """List all repositories for the specified org

        Args:
            org: Name of the org
            filter_metadata: Optional metadata to filter the repos by.
                If provided, only repos with the specified metadata will be returned.
                Filtering is inclusive and will return repos that match all of the provided metadata.
            include_ghosts: Also return soft-deleted repos still within their
                recovery grace period (deleted_at set, cleanup not yet started).
        """
        return sync(self.aclient.list_repos, org=org, filter_metadata=filter_metadata, include_ghosts=include_ghosts)

    def list_repos_paginated(
        self,
        org: OrgName,
        filter_metadata: RepoMetadataT | None = None,
        page_size: int = 50,
        include_ghosts: bool = False,
    ) -> Generator[RepoModel, None, None]:
        """List repositories for the specified org, yielding results page by page.

        This is a generator that lazily fetches pages from the server.

        Args:
            org: Name of the org
            filter_metadata: Optional metadata to filter the repos by.
            page_size: Number of repos per page.
            include_ghosts: Also return soft-deleted repos still within their
                recovery grace period.

        Yields:
            Repo objects one at a time, fetching pages as needed.
        """
        # Can't use sync(self.aclient.list_repos_paginated, ...) here because
        # sync() runs a single coroutine to completion, and async generators
        # aren't coroutines. Instead we sync() each page fetch individually.
        mstore = self.aclient._metastore_for_org(org)
        page = 1
        while True:
            result = sync(
                mstore.list_databases_page,
                filter_metadata=filter_metadata,
                page=page,
                size=page_size,
                include_ghosts=include_ghosts,
            )
            yield from result.items
            if result.page >= result.pages:
                break
            page += 1

    def get_orgs(self) -> list[OrgResponse]:
        """List all organizations for the authenticated user.

        Returns:
            List of OrgResponse objects for all orgs the user belongs to
        """
        return sync(self.aclient.get_orgs)

    def list_orgs(self) -> list[OrgResponse]:
        """List all organizations for the authenticated user. Alias of #get_orgs.

        Returns:
            List of OrgResponse objects for all orgs the user belongs to
        """
        return self.get_orgs()

    def get_repo_object(self, name: OrgAndRepoName) -> RepoModel:
        """Get the repo configuration object.
        See `get_repo` for an instantiated repo.

        Args:
            name: Full name of the repo (of the form [ORG]/[REPO])
        """
        return sync(self.aclient.get_repo_object, name=name)

    def get_repo(
        self,
        name: OrgAndRepoName,
        *,
        config: icechunk.RepositoryConfig | None = None,
        storage_options: StorageOptions | None = None,
        authorize_virtual_chunk_access: Mapping[BucketPrefix, BucketNickname] | None = None,
    ) -> IcechunkRepository:
        """Get a repo by name.

        Virtual chunk containers authorized by a repo writer are discovered and
        authorized automatically when opening the repo.

        Args:
            name: Full name of the repo (of the form [ORG]/[REPO])
            config: Optional config for the repo. For Icechunk repos, this is the RepositoryConfig.
                Config settings passed here will take precedence over
                the stored repo config when opening the repo.
            storage_options: Optional storage options for the underlying Icechunk storage.
                Currently supports `network_stream_timeout_seconds` for S3, Tigris, and R2 storage.

        Returns:
            An icechunk.Repository object.
        """
        # Warn here rather than forwarding, so the warning points at the caller instead of
        # the worker thread `sync` runs the coroutine in.
        warn_if_authorize_virtual_chunk_access_passed(authorize_virtual_chunk_access)

        return sync(
            self.aclient.get_repo,
            name,
            config=config,
            storage_options=storage_options,
        )

    def get_iceberg(self, org: OrgName) -> RestCatalog:
        """Get an org's iceberg catalog.

        Every org has exactly one implicit iceberg catalog (the warehouse *is*
        the org). Its namespaces are the org's iceberg namespaces, so tables are
        addressed as ``"<namespace>.<table>"``:

        ```python
        catalog = client.get_iceberg("my-org")
        catalog.list_namespaces()  # the namespaces this caller can see
        table = catalog.load_table("my-tables.measurements")
        ```

        Args:
            org: Name of the org whose catalog to open.

        Returns:
            A pyiceberg RestCatalog connected to the ``org`` warehouse.
        """
        return sync(self.aclient.get_iceberg, org)

    def create_iceberg_namespace(
        self,
        org: OrgName,
        name: str,
        *,
        bucket_config_nickname: BucketNickname | None = None,
        description: str | None = None,
        metadata: RepoMetadataT | None = None,
        visibility: RepoVisibility = RepoVisibility.PRIVATE,
        properties: dict[str, str] | None = None,
    ) -> IcebergNamespaceResponse:
        """Create an iceberg namespace in an org.

        Namespaces are the container for iceberg tables and the unit of storage
        binding and RBAC; engines then reach their tables through the org's
        catalog (`get_iceberg`).

        Args:
            org: Name of the org to create the namespace in.
            name: Name of the namespace (same naming rules as repos).
            bucket_config_nickname: Bucket the namespace's tables are stored in.
                Defaults to the org's default bucket. The prefix is always
                server-generated.
            description: Optional discovery description.
            metadata: Optional typed discovery metadata.
            visibility: Private by default; public requires a supported bucket.
            properties: Initial Iceberg properties (subsequent edits use the catalog).

        Returns:
            The created namespace.
        """
        return sync(
            self.aclient.create_iceberg_namespace,
            org,
            name,
            bucket_config_nickname=bucket_config_nickname,
            description=description,
            metadata=metadata,
            visibility=visibility,
            properties=properties,
        )

    def delete_iceberg_namespace(
        self, org: OrgName, name: str, *, imsure: bool = False, immediate: bool = False, retain_data: bool = False
    ) -> None:
        """Delete an iceberg namespace.

        The namespace must be empty; drop its tables first. By default this is a
        soft-delete: the namespace stays restorable for a grace period and keeps
        holding its name and storage prefix. When the grace period elapses its
        storage prefix is emptied and the namespace is removed.

        Args:
            org: Name of the org that owns the namespace.
            name: Name of the namespace.
            imsure: confirm you intend to delete this namespace.
            immediate: skip the grace period. The namespace can no longer be
                restored and its name is free to reuse right away; its storage
                is cleaned up by the next cleanup run.
            retain_data: leave the bytes under the namespace's storage prefix in
                the bucket; only the Arraylake namespace is removed.
        """
        return sync(self.aclient.delete_iceberg_namespace, org, name, imsure=imsure, immediate=immediate, retain_data=retain_data)

    def get_iceberg_namespace(self, org: OrgName, name: str) -> IcebergNamespaceResponse:
        """Get namespace storage, discovery metadata, visibility, and permissions."""
        return sync(self.aclient.get_iceberg_namespace, org, name)

    def modify_iceberg_namespace(
        self,
        org: OrgName,
        name: str,
        *,
        description: str | None = None,
        add_metadata: RepoMetadataT | None = None,
        remove_metadata: list[str] | None = None,
        update_metadata: RepoMetadataT | None = None,
        visibility: RepoVisibility | None = None,
    ) -> IcebergNamespaceResponse:
        """Edit Arraylake discovery fields and visibility.

        Omitted/None fields remain unchanged; use an empty description to clear it.
        Metadata add/remove/update keys must be disjoint. Edit Iceberg properties
        with the PyIceberg catalog's update_namespace_properties method instead.
        """
        return sync(
            self.aclient.modify_iceberg_namespace,
            org,
            name,
            description=description,
            add_metadata=add_metadata,
            remove_metadata=remove_metadata,
            update_metadata=update_metadata,
            visibility=visibility,
        )

    def restore_iceberg_namespace(self, org: OrgName, name: str) -> None:
        """Restore a soft-deleted namespace during its recovery period."""
        return sync(self.aclient.restore_iceberg_namespace, org, name)

    def list_iceberg_namespaces(
        self,
        org: OrgName,
        *,
        filter_metadata: RepoMetadataT | None = None,
        search: str | None = None,
        sort: IcebergNamespaceSort | None = None,
        direction: Literal["asc", "desc"] = "desc",
        include_ghosts: bool = False,
    ) -> list[IcebergNamespaceResponse]:
        """List visible namespaces, optionally searching and sorting.

        Search defaults to relevance; browsing defaults to updated. Name sorting
        is only supported without search, and relevance requires search.
        Use the paginated variant to iterate large results lazily.
        """
        return sync(
            self.aclient.list_iceberg_namespaces,
            org,
            filter_metadata=filter_metadata,
            search=search,
            sort=sort,
            direction=direction,
            include_ghosts=include_ghosts,
        )

    def list_iceberg_namespaces_paginated(
        self,
        org: OrgName,
        *,
        filter_metadata: RepoMetadataT | None = None,
        search: str | None = None,
        sort: IcebergNamespaceSort | None = None,
        direction: Literal["asc", "desc"] = "desc",
        include_ghosts: bool = False,
        page_size: int = 50,
    ) -> Generator[IcebergNamespaceResponse, None, None]:
        """Yield visible namespaces one at a time, fetching pages lazily.

        Supports the same filters/sorts as the list method. page_size must be
        between 1 and 100. Table summaries do not load object-store metadata
        or record accesses.
        """
        if not 1 <= page_size <= 100:
            raise ValueError("page_size must be between 1 and 100")
        mstore = self.aclient._metastore_for_org(org)
        page = 1
        while True:
            result = sync(
                mstore.list_iceberg_namespaces_page,
                filter_metadata=filter_metadata,
                search=search,
                sort=sort,
                direction=direction,
                include_ghosts=include_ghosts,
                page=page,
                size=page_size,
            )
            yield from result.items
            if result.page >= result.pages:
                break
            page += 1

    def list_iceberg_tables(
        self,
        org: OrgName,
        name: str,
        *,
        search: str | None = None,
        sort: IcebergTableSort | None = None,
        direction: Literal["asc", "desc"] = "desc",
    ) -> list[IcebergTableSummaryResponse]:
        """List visible tables, optionally searching and sorting.

        Search defaults to relevance; browsing defaults to updated. Name sorting
        is only supported without search, and relevance requires search.
        Use the paginated variant to iterate large results lazily.
        """
        return sync(self.aclient.list_iceberg_tables, org, name, search=search, sort=sort, direction=direction)

    def list_iceberg_tables_paginated(
        self,
        org: OrgName,
        name: str,
        *,
        search: str | None = None,
        sort: IcebergTableSort | None = None,
        direction: Literal["asc", "desc"] = "desc",
        page_size: int = 50,
    ) -> Generator[IcebergTableSummaryResponse, None, None]:
        """Yield visible tables one at a time, fetching pages lazily.

        Supports the same filters/sorts as the list method. page_size must be
        between 1 and 100. Table summaries do not load object-store metadata
        or record accesses.
        """
        if not 1 <= page_size <= 100:
            raise ValueError("page_size must be between 1 and 100")
        mstore = self.aclient._metastore_for_org(org)
        page = 1
        while True:
            result = sync(mstore.list_iceberg_tables_page, name, search=search, sort=sort, direction=direction, page=page, size=page_size)
            yield from result.items
            if result.page >= result.pages:
                break
            page += 1

    def get_or_create_repo(
        self,
        name: OrgAndRepoName,
        *,
        bucket_config_nickname: BucketNickname | None = None,
        prefix: str | None = None,
        description: str | None = None,
        metadata: RepoMetadataT | None = None,
        config: icechunk.RepositoryConfig | None = None,
        authorize_virtual_chunk_access: Mapping[BucketPrefix, BucketNickname] | None = None,
        storage_options: StorageOptions | None = None,
    ) -> IcechunkRepository:
        """Get a repo by name. Create the repo if it doesn't already exist.

        Args:
            name: Full name of the repo (of the form [ORG]/[REPO])
            bucket_config_nickname: The created repo will use this bucket for its chunks.
                If the repo exists, bucket_config_nickname is ignored.
            prefix: Optional prefix for Icechunk store. If not provided, a random ID + the repo name will be used.
            description: Optional description for the repo.
            metadata: Optional dictionary of metadata to tag the repo with.
                Dictionary values can be a scalar (string, int, float, bool, or None) or a list of scalars.
            config: Optional config for the repo.
                For Icechunk repos, this is the RepositoryConfig.
                Config settings passed here will take precedence over
                the stored repo config when opening the repo. When creating
                a new repo, the config will be saved alongside the repo.
            authorize_virtual_chunk_access: A mapping from virtual chunk container prefixes to bucket nicknames.
                Credentials will be fetched for these buckets based on the auth configuration
                and used for the containers. Must be supplied as complete urls.
                Only used when the repo is created — if the repo already exists its authorized
                virtual chunk containers are discovered automatically and this argument is ignored.
            storage_options: Optional storage options for the underlying Icechunk storage.
                Currently supports `network_stream_timeout_seconds` for S3, Tigris, and R2 storage.

        Returns:
            An ``icechunk.Repository``.
        """
        return sync(
            self.aclient.get_or_create_repo,
            name,
            bucket_config_nickname=bucket_config_nickname,
            prefix=prefix,
            description=description,
            metadata=metadata,
            config=config,
            authorize_virtual_chunk_access=authorize_virtual_chunk_access,
            storage_options=storage_options,
        )

    def create_repo(
        self,
        name: OrgAndRepoName,
        *,
        bucket_config_nickname: BucketNickname | None = None,
        prefix: str | None = None,
        description: str | None = None,
        metadata: RepoMetadataT | None = None,
        config: icechunk.RepositoryConfig | None = None,
        authorize_virtual_chunk_access: Mapping[BucketPrefix, BucketNickname] | None = None,
        storage_options: StorageOptions | None = None,
        spec_version: int = 2,
    ) -> IcechunkRepository:
        """Create a new repo.

        Args:
            name: Full name of the repo to create (of the form [ORG]/[REPO])
            bucket_config_nickname: An optional bucket to use for the chunkstore
            prefix: Optional prefix for Icechunk store. If not provided, a random ID + the repo name will be used.
            description: Optional description for the repo.
            metadata: Optional dictionary of metadata to tag the repo with.
                Dictionary values can be a scalar (string, int, float, bool, or None) or a list of scalars.
            config: Optional config for the repo.
                For Icechunk repos, this is the RepositoryConfig, and
                the config will be saved alongside the repo upon creation.
            authorize_virtual_chunk_access: A mapping from virtual chunk container prefixes to bucket nicknames.
                Credentials will be fetched for these buckets based on the auth configuration
                and used for the containers. Used for Icechunk repos only.
            storage_options: Optional storage options for the underlying Icechunk storage.
                Currently supports `network_stream_timeout_seconds` for S3, Tigris, and R2 storage.
            spec_version: The Icechunk spec version to use for the repo. Defaults to 2. Icechunk repos only.

        Returns:
            An icechunk.Repository.
        """
        return sync(
            self.aclient.create_repo,
            name,
            bucket_config_nickname=bucket_config_nickname,
            prefix=prefix,
            description=description,
            metadata=metadata,
            config=config,
            authorize_virtual_chunk_access=authorize_virtual_chunk_access,
            storage_options=storage_options,
            spec_version=spec_version,
        )

    def import_repo(
        self,
        name: OrgAndRepoName,
        bucket_config_nickname: BucketNickname,
        prefix: str,
        *,
        description: str | None = None,
        metadata: RepoMetadataT | None = None,
        authorize_virtual_chunk_access: Mapping[BucketPrefix, BucketNickname] | None = None,
        storage_options: StorageOptions | None = None,
    ) -> IcechunkRepository:
        """Create a new Arraylake Repo by importing an existing Icechunk Repository.

        Args:
            name: Full name of the repo to create (of the form [ORG]/[REPO]).
            bucket_config_nickname: Bucket in which the underlying Icechunk repo exists.
            prefix: Prefix in which the Icechunk repo exists in the bucket.
            description: Optional description for the repo.
            metadata: Optional dictionary of metadata to tag the repo with.
                Dictionary values can be a scalar (string, int, float, bool, or None) or a list of scalars.
            authorize_virtual_chunk_access: A mapping from virtual chunk container prefixes to bucket nicknames.
                Credentials will be fetched for these buckets based on the auth configuration
                and used for the containers. Must be supplied as complete urls.
            storage_options: Optional storage options for the underlying Icechunk storage.
                Currently supports `network_stream_timeout_seconds` for S3, Tigris, and R2 storage.

        Returns:
            icechunk.Repository object for the repo.
        """
        return sync(
            self.aclient.import_repo,
            name,
            bucket_config_nickname,
            prefix,
            description=description,
            metadata=metadata,
            authorize_virtual_chunk_access=authorize_virtual_chunk_access,
            storage_options=storage_options,
        )

    def subscribe_to_listing(
        self,
        name: OrgAndRepoName,
        listing_id: str,
        *,
        subscription_type: SubscriptionType = SubscriptionType.DIRECT,
        target_filter: DatasetFilter | None = None,
        bucket_config_nickname: BucketNickname | None = None,
        prefix: str | None = None,
        description: str | None = None,
        metadata: RepoMetadataT | None = None,
    ) -> RepoModel:
        """Subscribe to an exchange listing, creating a new subscriber repo.

        Example usage:

            ```python
            from arraylake import Client
            from arraylake.types import DatasetFilter, NodeFilter, SubscriptionType

            client = Client()
            client.subscribe_to_listing("my-org/era5", "<listing-id>")
            client.subscribe_to_listing(
                "my-org/era5-temperature",
                "<listing-id>",
                subscription_type=SubscriptionType.FILTERED,
                target_filter=DatasetFilter(nodes=NodeFilter(include_paths=["/temperature"])),
                bucket_config_nickname="my-bucket",
            )
            ```

        Args:
            name: Full name of the subscriber repo to create (of the form [ORG]/[REPO]).
            listing_id: ID of the exchange listing to subscribe to.
            subscription_type: `direct` reads the provider's data in place and is the only type
                free listings allow. `filtered` and `private` copy data into your own bucket and
                require a paid listing.
            target_filter: Groups and arrays to copy. Required for `filtered` and `private`,
                not allowed for `direct`.
            bucket_config_nickname: Bucket for the copied data. Used by `filtered` and `private`.
                Defaults to the org's default bucket.
            prefix: Optional prefix in the bucket. If not provided, one is generated.
            description: Optional description for the repo.
            metadata: Optional dictionary of metadata to tag the repo with.
                Dictionary values can be a scalar (string, int, float, bool, or None) or a list of scalars.

        Returns:
            The subscriber repo. `filtered` and `private` data arrives in the background, so the
            repo can be empty right after this call returns. Open it with `get_repo`.
        """
        return sync(
            self.aclient.subscribe_to_listing,
            name,
            listing_id,
            subscription_type=subscription_type,
            target_filter=target_filter,
            bucket_config_nickname=bucket_config_nickname,
            prefix=prefix,
            description=description,
            metadata=metadata,
        )

    def claim_subscription(
        self,
        name: OrgAndRepoName,
        claim_code: str,
        *,
        bucket_config_nickname: BucketNickname | None = None,
        prefix: str | None = None,
        description: str | None = None,
        metadata: RepoMetadataT | None = None,
    ) -> RepoModel:
        """Redeem a subscription claim code, creating a new subscriber repo.

        A provider issues a claim code for a subscription they set up for you.

        Args:
            name: Full name of the subscriber repo to create (of the form [ORG]/[REPO]).
            claim_code: The claim code from the provider.
            bucket_config_nickname: Bucket for the copied data when the subscription is `filtered`
                or `private`. Defaults to the org's default bucket.
            prefix: Optional prefix in the bucket. If not provided, one is generated.
            description: Optional description for the repo.
            metadata: Optional dictionary of metadata to tag the repo with.
                Dictionary values can be a scalar (string, int, float, bool, or None) or a list of scalars.

        Returns:
            The subscriber repo. Open it with `get_repo`.
        """
        return sync(
            self.aclient.claim_subscription,
            name,
            claim_code,
            bucket_config_nickname=bucket_config_nickname,
            prefix=prefix,
            description=description,
            metadata=metadata,
        )

    def get_icechunk_storage(self, name: OrgAndRepoName, *, credentials_override: icechunk.AnyCredential | None = None) -> icechunk.Storage:
        """Gets the icechunk storage object for the repo.

        Example usage:

            ```python
            from arraylake import Client
            client = Client()
            storage = client.get_icechunk_storage("my-org/my-repo")
            icechunk.Repository.exists(storage)
            icechunk.Repository.fetch_config(storage)
            repo = icechunk.Repository.open(storage)
            ```

        Args:
            repo_name: Full name of the repo (of the form [ORG]/[REPO])
            credentials_override: Optional credentials to use for the storage object.
                If not provided, the credentials will be fetched from
                the bucket config.

        Returns:
            icechunk.Storage object for the repo.
        """
        return sync(self.aclient.get_icechunk_storage, name, credentials_override=credentials_override)

    def get_icechunk_container_credentials_from_bucket(
        self, org: OrgName, bucket_config_nickname: BucketNickname
    ) -> icechunk.Credentials.S3 | icechunk.Credentials.Gcs:
        """Get the icechunk virtual chunk credentials for a given bucket.

        Args:
            org: The organization the bucket belongs to.
            bucket_config_nickname: Nickname of the bucket to get credentials for.

        Returns:
            icechunk.Credentials.S3 | icechunk.Credentials.Gcs: The icechunk virtual chunk credentials for the bucket.
        """
        return sync(self.aclient.get_icechunk_container_credentials_from_bucket, org, bucket_config_nickname)

    def containers_credentials_for_buckets(
        self, org: OrgName, containers_to_buckets_map: dict[BucketPrefix, BucketNickname] = {}, **kwargs: str
    ) -> dict[BucketPrefix, icechunk.AnyCredential]:
        """Builds a map of credentials for icechunk virtual chunk containers
        from the provided bucket nicknames and calls icechunk.containers_credentials
        on this mapping.

        Example usage:
        ```python
        import icechunk as ic
        from arraylake import Client

        client = Client()
        storage = client.get_icechunk_storage("my-org/my-repo")
        config = ic.Repository.fetch_config(storage)
        container_names = [container.name for container in config.virtual_chunk_containers()]
        container_creds = client.containers_credentials_for_buckets("my-org", conatiner_name="my-bucket")
        repo = ic.Repository.open(storage, config=config, virtual_chunk_credentials=container_creds)
        ```

        Args:
            org: The organization the bucket belongs to.
            containers_to_buckets_map:
                A dictionary mapping virtual chunk container names to bucket nicknames.

        Returns:
            A dictionary mapping container names to icechunk virtual chunk credentials.
        """
        return sync(
            self.aclient.containers_credentials_for_buckets,
            org=org,
            containers_to_buckets_map=containers_to_buckets_map,
            **kwargs,  # type: ignore
        )

    def authorize_virtual_chunk_access(
        self,
        name: OrgAndRepoName,
        authorize_virtual_chunk_access: Mapping[BucketPrefix, BucketNickname] | None = None,
    ) -> None:
        """
        Set virtual chunk containers on the underlying Icechunk repo.

        Deprecated: use `update_virtual_chunk_containers` instead, which can also remove
        containers and returns the resulting mapping.

        Args:
            name: Full name of the repo (of the form [ORG]/[REPO]).
            authorize_virtual_chunk_access: A mapping from virtual chunk container prefixes to bucket nicknames.
                Credentials will be fetched for these buckets based on the auth configuration
                and used for the containers. Must be supplied as complete urls. Used for Icechunk repos only.
        """
        warn_authorize_virtual_chunk_access_method_deprecated()
        sync(
            self.aclient.update_virtual_chunk_containers,
            name=name,
            add=authorize_virtual_chunk_access,
        )

    def update_virtual_chunk_containers(
        self,
        name: OrgAndRepoName,
        *,
        add: Mapping[BucketPrefix, BucketNickname] | None = None,
        remove: Iterable[BucketPrefix] | None = None,
    ) -> Mapping[BucketPrefix, BucketNickname | None]:
        """
        Add and/or remove virtual chunk containers on the underlying Icechunk repo.

        Containers not mentioned in `add` or `remove` are left alone, so this can be used to
        authorize access to an additional storage location without re-listing the existing ones.
        Requires write access to the repo.

        Args:
            name: Full name of the repo (of the form [ORG]/[REPO]).
            add: A mapping from virtual chunk container prefixes to bucket nicknames to authorize.
                Prefixes must be supplied as complete urls (e.g. `s3://my-bucket/legacy/`), and each
                bucket nickname must refer to an existing bucket config in the org. A prefix that is
                already authorized is remapped to the given bucket. Used for Icechunk repos only.
            remove: Virtual chunk container prefixes to deauthorize. Prefixes that are not currently
                authorized are ignored. A mapping may be passed here too, in which case its keys are used.

        Returns:
            The resulting mapping from virtual chunk container prefixes to bucket config nicknames.
            Nicknames may be None if a VCC could not be resolved to a bucket config.

        Examples:
            ```python
            client.update_virtual_chunk_containers(
                "earthmover/my-repo",
                add={"s3://another-bucket/data/": "another-bucket-config"},
                remove=["s3://old-bucket/legacy/"],
            )
            ```
        """
        return sync(
            self.aclient.update_virtual_chunk_containers,
            name=name,
            add=add,
            remove=remove,
        )

    def get_virtual_chunk_containers(
        self,
        name: OrgAndRepoName,
    ) -> Mapping[BucketPrefix, BucketNickname | None]:
        """
        Get virtual chunk containers for this repo and the buckets containing the data they refer to.

        Args:
            name: Full name of the repo to create (of the form [ORG]/[REPO]).

        Returns:
            A mapping from virtual chunk container prefixes to bucket config nicknames.
            Nicknames may be None if the VCC could not be resolved to a bucket config.
        """
        return sync(
            self.aclient.get_virtual_chunk_containers,
            name=name,
        )

    def modify_repo(
        self,
        name: OrgAndRepoName,
        description: str | None = None,
        add_metadata: RepoMetadataT | None = None,
        remove_metadata: list[str] | None = None,
        update_metadata: RepoMetadataT | None = None,
        optimization_config: OptimizationConfig | None = None,
    ) -> None:
        """Modify a repo's metadata, description, or optimization config.

        Args:
            name: Full name of the repo (of the form [ORG]/[REPO])
            description: Optional description for the repo.
            add_metadata: Optional dictionary of metadata to add to the repo.
                Dictionary values can be a scalar (string, int, float, bool, or None) or a list of scalars.
                Cannot use if the key already exists in the metadata.
            remove_metadata: List of metadata keys to remove from the repo.
            update_metadata: Optional dictionary of metadata to update on the repo.
                Dictionary values can be a scalar (string, int, float, bool, or None) or a list of scalars.
            optimization_config: Optional optimization configurations for the repo.
        """
        return sync(
            self.aclient.modify_repo,
            name,
            description=description,
            add_metadata=add_metadata,
            remove_metadata=remove_metadata,
            update_metadata=update_metadata,
            optimization_config=optimization_config,
        )

    def delete_repo(
        self,
        name: OrgAndRepoName,
        *,
        imsure: bool = False,
        imreallysure: bool = False,
        immediate: bool = False,
        retain_data: bool = False,
    ) -> None:
        """Delete a repo.

        By default the repo enters a recoverable "ghost" state for a grace
        period (currently 7 days) and the bucket bytes are reclaimed by the
        daily cleanup job after that. A repo in the ghost state can be brought
        back through the web app.

        Args:
            name: Full name of the repo to delete (of the form [ORG]/[REPO])
            imsure, imreallysure: confirm you intend to delete this repo
            immediate: skip the grace period and move straight to cleanup.
                A repo with no bucket data of its own (a direct exchange
                subscription, or an anonymous read-only bucket) is removed
                synchronously regardless of retain_data.
            retain_data: leave the bucket bytes alone; only remove Arraylake
                metadata
        """

        return sync(
            self.aclient.delete_repo,
            name,
            imsure=imsure,
            imreallysure=imreallysure,
            immediate=immediate,
            retain_data=retain_data,
        )

    def create_bucket_config(
        self,
        *,
        org: OrgName,
        nickname: BucketNickname,
        uri: URI,
        region_name: str | None = None,
        endpoint_url: str | None = None,
        use_ssl: bool | None = None,
        force_path_style: bool | None = None,
        extra_config: dict | None = None,
        auth_config: dict | None = None,
    ) -> BucketResponse:
        """Create a new bucket config entry.

        NOTE: This does not create any actual buckets in the object store.

        Args:
            org: Name of the org.
            nickname: Bucket nickname (e.g. ``"my-s3-bucket"``).
            uri: The URI of the object store, of the form
                ``platform://bucket_name[/prefix]`` (e.g. ``"s3://my-bucket/prefix"``).
            region_name: Cloud region for the bucket (e.g. ``"us-west-2"``).
                Required for S3 buckets.
            endpoint_url: Custom endpoint URL for S3-compatible storage
                (e.g. ``"https://account-id.r2.cloudflarestorage.com"``).
                Setting this automatically marks the bucket as S3-compatible.
            use_ssl: Whether to use HTTPS for storage connections.
                Defaults to ``True``. Set to ``False`` for local or insecure endpoints.
                Only applies to S3-type buckets.
            force_path_style: Use path-style URLs (``endpoint/bucket``) instead of
                virtual-hosted style (``bucket.endpoint``). Defaults to ``False`` when
                ``use_ssl=True``, ``True`` when ``use_ssl=False``. Often required for
                S3-compatible storage. Only applies to S3-type buckets.
            extra_config: Dictionary of additional config options. Prefer using the
                explicit parameters above when possible. Keys set here are overridden
                by any explicit parameters that are also provided.
            auth_config: Dictionary of auth parameters. Must include a ``"method"`` key.
                Defaults to ``{"method": "anonymous"}``. Anonymous (public) Azure
                containers must also set ``storage_account`` in this dict.
        """
        return sync(
            self.aclient.create_bucket_config,
            org=org,
            nickname=nickname,
            uri=uri,
            region_name=region_name,
            endpoint_url=endpoint_url,
            use_ssl=use_ssl,
            force_path_style=force_path_style,
            extra_config=extra_config,
            auth_config=auth_config,
        )

    def set_default_bucket_config(self, *, org: OrgName, nickname: BucketNickname) -> None:
        """Set the organization's default bucket config for any new repos

        Args:
            org: Name of the org
            nickname: Nickname of the bucket config to set as default.
        """
        return sync(self.aclient.set_default_bucket_config, org=org, nickname=nickname)

    def get_bucket_config(self, *, org: OrgName, nickname: BucketNickname) -> BucketResponse:
        """Get a bucket's configuration

        Args:
            org: Name of the org
            nickname: Nickname of the bucket config to retrieve.
        """
        return sync(self.aclient.get_bucket_config, org=org, nickname=nickname)

    def get_obstore_for_bucket(
        self, *, org: OrgName, nickname: BucketNickname, access: Literal["read", "write"] = "read"
    ) -> obs.store.ObjectStore:
        """Get an obstore ObjectStore for the named bucket.

        Defaults to read-only credentials. Pass ``access="write"`` to request a
        read+write store; that variant requires ``CAN_WRITE_REPOS`` on the org.

        For buckets using delegated credentials on S3 or GCS, the returned store
        refreshes its credentials automatically, so operations that outlive a single
        credential lifetime (large listings, long uploads) don't fail with an expired
        token.

        Requires the optional ``obstore`` extra (``pip install arraylake[obstore]``).

        Args:
            org: Name of the org that owns the bucket.
            nickname: Nickname of the bucket config.
            access: ``"read"`` (default) or ``"write"``.

        Returns:
            An obstore ObjectStore scoped to the bucket and its configured prefix.
        """
        return sync(self.aclient.get_obstore_for_bucket, org=org, nickname=nickname, access=access)

    def list_bucket_configs(self, org: OrgName) -> list[BucketResponse]:
        """List all buckets for the specified org

        Args:
            org: Name of the org
        """
        return sync(self.aclient.list_bucket_configs, org)

    def list_repos_for_bucket_config(self, *, org: OrgName, nickname: BucketNickname) -> RepoList:
        """List repos using a given bucket config

        Args:
            org: Name of the org
            nickname: Nickname of the bucket.
        """
        return sync(self.aclient.list_repos_for_bucket_config, org=org, nickname=nickname)

    def delete_bucket_config(self, *, org: OrgName, nickname: BucketNickname, imsure: bool = False, imreallysure: bool = False) -> None:
        """Delete a bucket config entry

        NOTE: If a bucket config is in use by one or more repos, it cannot be
        deleted. This does not actually delete any buckets in the object store.

        Args:
            org: Name of the org
            nickname: Nickname of the bucket config to delete.
            imsure, imreallysure: confirm you intend to delete this bucket config
        """
        return sync(self.aclient.delete_bucket_config, org=org, nickname=nickname, imsure=imsure, imreallysure=imreallysure)

    def set_virtual_chunk_access_policy(
        self,
        org: OrgName,
        *,
        bucket_nickname: BucketNickname,
        subprefix: str,
        visibility: RepoVisibility | None = None,
        public: bool | None = None,
    ) -> ExplicitVirtualChunkAccessPolicyResponse:
        """Set an explicit virtual chunk access policy on this org.

        Args:
            org: Name of the organization.
            bucket_nickname: Nickname of the bucket config to associate with this VCAP.
            subprefix: Subprefix within the bucket for this VCAP.
            visibility: ``PRIVATE`` (the default), ``AUTHENTICATED_PUBLIC``, or ``PUBLIC`` (also
                readable without an account). Each level is a separate VCAP.
            public: Deprecated. True gives ``AUTHENTICATED_PUBLIC``, False gives ``PRIVATE``.
        """
        return sync(
            self.aclient.set_virtual_chunk_access_policy,
            org,
            bucket_nickname=bucket_nickname,
            subprefix=subprefix,
            visibility=_vcap_visibility(visibility, public),
        )

    def list_virtual_chunk_access_policies(self, org: OrgName) -> list[ExplicitVirtualChunkAccessPolicyResponse]:
        """List explicit virtual chunk access policies on this org.

        Args:
            org: Name of the organization.
        """
        return sync(self.aclient.list_virtual_chunk_access_policies, org)

    def delete_virtual_chunk_access_policy(
        self,
        org: OrgName,
        *,
        bucket_nickname: BucketNickname,
        subprefix: str,
        visibility: RepoVisibility | None = None,
        public: bool | None = None,
    ) -> None:
        """Delete a virtual chunk access policy from this org.

        Args:
            org: Name of the organization.
            bucket_nickname: Nickname of the bucket config for the VCAP.
            subprefix: Subprefix of the VCAP to delete.
            visibility: Visibility level of the VCAP to delete.
            public: Deprecated. True means ``AUTHENTICATED_PUBLIC``, False means ``PRIVATE``.
        """
        return sync(
            self.aclient.delete_virtual_chunk_access_policy,
            org,
            bucket_nickname=bucket_nickname,
            subprefix=subprefix,
            visibility=_vcap_visibility(visibility, public),
        )

    def login(self, *, browser: bool = False) -> None:
        """Login to ArrayLake.

        Args:
            browser: if True, open the browser to the login page
        """
        return sync(self.aclient.login, browser=browser)

    def logout(self) -> None:
        """Log out of ArrayLake."""
        return sync(self.aclient.logout)

    def get_auth_headers(self) -> dict[str, str]:
        """HTTP headers that authenticate a request to Arraylake as this client.

        Uses the client's API token if set (``token=`` or ``ARRAYLAKE_TOKEN``), otherwise the
        cached ``al auth login`` session, refreshed first if it has expired or is about to.
        Use these for direct HTTP calls (e.g. compute services, SQL drivers) rather than
        reading token files. Call again for each request batch: login tokens expire.

        Returns:
            dict: Request headers of the form ``{"Authorization": "Bearer <token>"}``.
        """
        return sync(self.aclient.get_auth_headers)

    def get_services(self, org: OrgName) -> ComputeClient:
        """Get the compute client services for the given org.

        Args:
            org: Name of the org
        """
        return self.aclient.get_services(org).to_sync_client()

    def get_openeo_connection(self, org: OrgName, deployment_name: str | None = None) -> openeo.Connection:
        """Connect to this org's deployed openEO service with the openeo client.

        Resolves the URL of the org's enabled openEO compute service and returns
        an authenticated ``openeo.Connection``. Requires the optional ``openeo``
        dependency (``pip install 'arraylake[openeo]'``) and an enabled openEO
        service (``Client().get_services(org).enable("openeo", sku_code="s")``).

        Authenticates with the client's API token if set, otherwise with the cached
        ``al auth login`` session, which is refreshed as needed on each request so
        long-running sessions don't fail when the login token expires.

        Args:
            org: Name of the org.
            deployment_name: Select a specific openEO deployment by name when the
                org has more than one. Defaults to the only/first openEO service.
        """
        try:
            import openeo
        except ImportError as e:
            raise ImportError(
                "The 'openeo' package is required for get_openeo_connection. Install it with `pip install 'arraylake[openeo]'`."
            ) from e

        deployments = [d for d in self.get_services(org).list_enabled() if d.config.service_type == ServiceType.openeo]
        if deployment_name is not None:
            deployments = [d for d in deployments if (d.config.deployment_name or ServiceType.openeo.value) == deployment_name]
        if not deployments and deployment_name is not None:
            raise ValueError(f"Org {org!r} has no openEO service named {deployment_name!r}.")
        if not deployments:
            raise ValueError(
                f"Org {org!r} has no openEO service. Enable one with Client().get_services({org!r}).enable('openeo', sku_code='s')."
            )

        from openeo.rest.auth.auth import BearerAuth

        from arraylake.compute.openeo_connection import CachedLoginBearerAuth, silence_unknown_dimension_warning

        auth: BearerAuth
        if self.aclient.token:
            auth = BearerAuth(bearer=self.aclient.token)
        elif get_auth_handler(self.aclient.service_uri).tokens is not None:
            auth = CachedLoginBearerAuth(self.aclient.service_uri)
        else:
            raise ValueError(
                "An Arraylake API token is required to authenticate to openEO. "
                "Provide one via Client(token=...) or log in with `al auth login`."
            )

        silence_unknown_dimension_warning()
        connection = openeo.connect(deployments[0].url)
        connection.auth = auth
        return connection

    def get_zax_client(self, org: OrgName, deployment_name: str | None = None) -> zax_client.Client:
        """Connect to this org's deployed zax service with the zax-client package.

        Resolves the gRPC endpoint of the org's enabled zax compute service and returns an
        unopened ``zax_client.Client``; open it with ``async with``. Requires the ``zax-client``
        package and an enabled zax service.

        Authenticates with the client's API token if set, otherwise with the cached
        ``al auth login`` session, which is refreshed as needed on each call so
        long-running queries don't fail when the login token expires.

        Args:
            org: Name of the org.
            deployment_name: Select a specific zax deployment by name when the
                org has more than one. Defaults to the only/first zax service.
        """
        # TEMPORARY(zax-private): zax-client is on Earthmover's private package index, so arraylake
        # declares no extra for it. Add one when zax-client is on PyPI.
        try:
            import zax_client
        except ImportError as e:
            raise ImportError(
                "The 'zax-client' package is required for get_zax_client. It is not on PyPI yet: "
                "ask Earthmover for access to its package index, then `pip install zax-client`."
            ) from e

        deployments = [d for d in self.get_services(org).list_enabled() if d.config.service_type == ServiceType.zax]
        if deployment_name is not None:
            deployments = [d for d in deployments if (d.config.deployment_name or ServiceType.zax.value) == deployment_name]
        if not deployments and deployment_name is not None:
            raise ValueError(f"Org {org!r} has no zax service named {deployment_name!r}.")
        if not deployments:
            raise ValueError(f"Org {org!r} has no zax service. Enable one with Client().get_services({org!r}).enable('zax', sku_code='m').")

        token: str | Callable[[], str]
        if self.aclient.token:
            token = self.aclient.token
        elif get_auth_handler(self.aclient.service_uri).tokens is not None:
            service_uri = self.aclient.service_uri

            def token() -> str:
                return get_fresh_id_token(service_uri)
        else:
            raise ValueError(
                "An Arraylake API token is required to authenticate to zax. Provide one via Client(token=...) or log in with `al auth login`."
            )

        host = urlparse(deployments[0].url).hostname
        return zax_client.Client(f"{host}:{ZAX_PORT}", tls=True, token=token)
