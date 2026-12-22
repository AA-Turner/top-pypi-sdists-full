from typing import Any, Optional, Generator, List, Union
from ..services.utils.validator import Validator
from ..services.utils.base_service import BaseService
from ..types.utils.sentinel import SENTINEL
from ..types.utils.cast_models import cast_models
from ..types.utils.base_model import construct_lenient
from ..types.packages_list_versions_bad_request_response import (
    PackagesListVersionsBadRequestResponse_adapter,
)
from ..types.packages_list_version_files_bad_request_response import (
    PackagesListVersionFilesBadRequestResponse_adapter,
)
from ..types.packages_list_version_catalog_bad_request_response import (
    PackagesListVersionCatalogBadRequestResponse_adapter,
)
from ..types.packages_list_tags_bad_request_response import (
    PackagesListTagsBadRequestResponse_adapter,
)
from ..types.package_version_manifest import PackageVersionManifest_adapter
from ..types.package_version_detail import PackageVersionDetail_adapter
from ..types import (
    BadGatewayEncoded,
    BadRequestEncoded,
    ConflictEncoded,
    ForbiddenEncoded,
    GatewayTimeoutEncoded,
    InternalServerErrorEncoded,
    NotFoundEncoded,
    PackageAccess,
    PackageGrantResult,
    PackageGrants,
    PackageResourcePermissions,
    PackagesCreateGrantRequest,
    PackagesCreateShareLinkRequest,
    PackagesCreateShareLinkResponse,
    PackagesDeleteGrantRequestDryRun,
    PackagesGetShareLinkResponse,
    PackagesGetVersionRequestIncludePrivateTaskCount,
    PackagesListShareLinksResponse,
    PackagesListTagsBadRequestResponse,
    PackagesListTagsResponse,
    PackagesListVersionCatalogBadRequestResponse,
    PackagesListVersionCatalogRequestIncludeYanked,
    PackagesListVersionCatalogRequestType,
    PackagesListVersionFilesBadRequestResponse,
    PackagesListVersionsBadRequestResponse,
    PackagesListVersionsRequestIncludeYanked,
    PackagesRedeemShareLinkRequest,
    PackagesRedeemShareLinkResponse,
    PackagesRevokeShareLinkResponse,
    PackagesSetVisibilityRequest,
    PackagesSetVisibilityRequestVisibility,
    PackagesUpdateGrantRequest,
    PackagesUpdateOrganizationAccessRequest,
    PackagesUpdateOrganizationAccessRequestAction,
    PackagesUpdateShareLinkRequest,
    PackagesUpdateShareLinkResponse,
    PackageTag,
    PackageVersionCatalogPage,
    PackageVersionDetail,
    PackageVersionFilePage,
    PackageVersionManifest,
    PackageVersionSummary,
    RegistryPackage,
    RegistryPackageVersion,
    RegistryPackageVersionPage,
    RegistryVersionFile,
    ReserveTemporaryPackageRequest,
    ReserveTemporaryTaskResponse,
    ServiceUnavailableEncoded,
    SetPackageVisibilityResponse,
    StorageDownload,
    TagPackageVersionRequest,
    TagPackageVersionResponse,
    TooManyRequestsEncoded,
    UnauthorizedEncoded,
    UnpublishedPackageVersion,
    UpdatePackageAccessResponse,
)
from ..net.transport.serializer import Serializer
from ..net.transport.pagination import SyncPager
from ..net.transport.http_response import HttpResponse
from ..net.sdk_config import should_validate_response
from ..net.sdk_config import SdkConfig
from ..net.environment.environment import HarborApiClientEnvironment
from ..core.request_options import RequestOptions
from ..services.async_.utils.to_async import to_async
from typing import Awaitable
from ..net.transport.pagination import AsyncPager
import asyncio


class PackagesClient(BaseService):
    """
    Fern-style resource client for PackagesClient.
    Exposes this resource's endpoints and, when the resource has sub-resources, lazy
    accessors to its child clients (`client.<parent>.<child>.method(...)`).
    Inherits authentication, base-url and request handling from BaseService.
    """

    def __init__(self, *args, **kwargs):
        """Initialize the resource client, its child clients and method-level configs."""
        super().__init__(*args, **kwargs)
        self._raw_client = self.with_raw_response
        self._list_grants_config: SdkConfig = {}
        self._create_grant_config: SdkConfig = {}
        self._update_grant_config: SdkConfig = {}
        self._delete_grant_config: SdkConfig = {}
        self._set_visibility_config: SdkConfig = {}
        self._update_organization_access_config: SdkConfig = {}
        self._get_access_config: SdkConfig = {}
        self._get_version_config: SdkConfig = {}
        self._unpublish_version_config: SdkConfig = {}
        self._get_version_manifest_config: SdkConfig = {}
        self._list_version_files_config: SdkConfig = {}
        self._list_tags_config: SdkConfig = {}
        self._tag_version_config: SdkConfig = {}
        self._reserve_temporary_task_config: SdkConfig = {}
        self._get_private_task_count_config: SdkConfig = {}
        self._list_version_catalog_config: SdkConfig = {}
        self._list_share_links_config: SdkConfig = {}
        self._create_share_link_config: SdkConfig = {}
        self._get_share_link_config: SdkConfig = {}
        self._update_share_link_config: SdkConfig = {}
        self._revoke_share_link_config: SdkConfig = {}
        self._redeem_share_link_config: SdkConfig = {}
        self._get_config: SdkConfig = {}
        self._get_permissions_config: SdkConfig = {}
        self._list_versions_config: SdkConfig = {}
        self._download_archive_config: SdkConfig = {}
        self._download_file_config: SdkConfig = {}

    def set_list_grants_config(self, config: SdkConfig):
        """
        Sets method-level configuration for list_grants.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._list_grants_config = config
        return self

    def set_create_grant_config(self, config: SdkConfig):
        """
        Sets method-level configuration for create_grant.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._create_grant_config = config
        return self

    def set_update_grant_config(self, config: SdkConfig):
        """
        Sets method-level configuration for update_grant.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._update_grant_config = config
        return self

    def set_delete_grant_config(self, config: SdkConfig):
        """
        Sets method-level configuration for delete_grant.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._delete_grant_config = config
        return self

    def set_set_visibility_config(self, config: SdkConfig):
        """
        Sets method-level configuration for set_visibility.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._set_visibility_config = config
        return self

    def set_update_organization_access_config(self, config: SdkConfig):
        """
        Sets method-level configuration for update_organization_access.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._update_organization_access_config = config
        return self

    def set_get_access_config(self, config: SdkConfig):
        """
        Sets method-level configuration for get_access.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._get_access_config = config
        return self

    def set_get_version_config(self, config: SdkConfig):
        """
        Sets method-level configuration for get_version.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._get_version_config = config
        return self

    def set_unpublish_version_config(self, config: SdkConfig):
        """
        Sets method-level configuration for unpublish_version.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._unpublish_version_config = config
        return self

    def set_get_version_manifest_config(self, config: SdkConfig):
        """
        Sets method-level configuration for get_version_manifest.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._get_version_manifest_config = config
        return self

    def set_list_version_files_config(self, config: SdkConfig):
        """
        Sets method-level configuration for list_version_files.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._list_version_files_config = config
        return self

    def set_list_tags_config(self, config: SdkConfig):
        """
        Sets method-level configuration for list_tags.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._list_tags_config = config
        return self

    def set_tag_version_config(self, config: SdkConfig):
        """
        Sets method-level configuration for tag_version.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._tag_version_config = config
        return self

    def set_reserve_temporary_task_config(self, config: SdkConfig):
        """
        Sets method-level configuration for reserve_temporary_task.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._reserve_temporary_task_config = config
        return self

    def set_get_private_task_count_config(self, config: SdkConfig):
        """
        Sets method-level configuration for get_private_task_count.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._get_private_task_count_config = config
        return self

    def set_list_version_catalog_config(self, config: SdkConfig):
        """
        Sets method-level configuration for list_version_catalog.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._list_version_catalog_config = config
        return self

    def set_list_share_links_config(self, config: SdkConfig):
        """
        Sets method-level configuration for list_share_links.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._list_share_links_config = config
        return self

    def set_create_share_link_config(self, config: SdkConfig):
        """
        Sets method-level configuration for create_share_link.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._create_share_link_config = config
        return self

    def set_get_share_link_config(self, config: SdkConfig):
        """
        Sets method-level configuration for get_share_link.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._get_share_link_config = config
        return self

    def set_update_share_link_config(self, config: SdkConfig):
        """
        Sets method-level configuration for update_share_link.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._update_share_link_config = config
        return self

    def set_revoke_share_link_config(self, config: SdkConfig):
        """
        Sets method-level configuration for revoke_share_link.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._revoke_share_link_config = config
        return self

    def set_redeem_share_link_config(self, config: SdkConfig):
        """
        Sets method-level configuration for redeem_share_link.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._redeem_share_link_config = config
        return self

    def set_get_config(self, config: SdkConfig):
        """
        Sets method-level configuration for get.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._get_config = config
        return self

    def set_get_permissions_config(self, config: SdkConfig):
        """
        Sets method-level configuration for get_permissions.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._get_permissions_config = config
        return self

    def set_list_versions_config(self, config: SdkConfig):
        """
        Sets method-level configuration for list_versions.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._list_versions_config = config
        return self

    def set_download_archive_config(self, config: SdkConfig):
        """
        Sets method-level configuration for download_archive.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._download_archive_config = config
        return self

    def set_download_file_config(self, config: SdkConfig):
        """
        Sets method-level configuration for download_file.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._download_file_config = config
        return self

    @property
    def with_raw_response(self) -> "RawPackagesClient":
        """
        Returns a raw-response client whose methods mirror this resource but return
        ``HttpResponse[T]`` (parsed body plus the raw status code and headers) instead of
        the bare deserialized body.
        """
        return RawPackagesClient(self)

    @cast_models
    def list_grants(
        self,
        organization_name: str,
        name: str,
        *,
        request_options: Optional[RequestOptions] = None,
    ) -> PackageGrants:
        """list_grants

        :param organization_name: organization_name
        :type organization_name: str
        :param name: name
        :type name: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: PackageGrants
        """

        Validator(str).validate(organization_name, "organization_name")
        Validator(str).validate(name, "name")

        resolved_config = self._get_resolved_config(
            self._list_grants_config, request_options
        )

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/packages/{{organization_name}}/{{name}}/grants",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("organization_name", organization_name)
            .add_path("name", name)
            .add_error(401, UnauthorizedEncoded)
            .add_error(403, ForbiddenEncoded)
            .add_error(404, NotFoundEncoded)
            .add_error(429, TooManyRequestsEncoded)
            .add_error(500, InternalServerErrorEncoded)
            .add_error(502, BadGatewayEncoded)
            .add_error(503, ServiceUnavailableEncoded)
            .add_error(504, GatewayTimeoutEncoded)
            .serialize()
            .set_method("GET")
        )

        response, status, content = self.send_request(serialized_request)
        return (
            None
            if response in (b"", "")
            else (
                PackageGrants.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(PackageGrants, response)
            )
        )

    @cast_models
    def create_grant(
        self,
        organization_name: str,
        name: str,
        *,
        organization_id: str,
        expires_at: Union[Any, None] = SENTINEL,
        confirm_non_member_organization: bool = SENTINEL,
        dry_run: bool = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> PackageGrantResult:
        """create_grant

        :param request_body: The request body.
        :type request_body: PackagesCreateGrantRequest
        :param organization_name: organization_name
        :type organization_name: str
        :param name: name
        :type name: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: PackageGrantResult
        """

        Validator(str).validate(organization_name, "organization_name")
        Validator(str).validate(name, "name")

        resolved_config = self._get_resolved_config(
            self._create_grant_config, request_options
        )

        request_body = PackagesCreateGrantRequest(
            organization_id=organization_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "expires_at": expires_at,
                        "confirm_non_member_organization": confirm_non_member_organization,
                        "dry_run": dry_run,
                    }.items()
                    if v is not SENTINEL
                }
            ),
        )
        Validator(PackagesCreateGrantRequest).validate(request_body, "request_body")
        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/packages/{{organization_name}}/{{name}}/grants",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("organization_name", organization_name)
            .add_path("name", name)
            .add_error(401, UnauthorizedEncoded)
            .add_error(403, ForbiddenEncoded)
            .add_error(404, NotFoundEncoded)
            .add_error(429, TooManyRequestsEncoded)
            .add_error(500, InternalServerErrorEncoded)
            .add_error(502, BadGatewayEncoded)
            .add_error(503, ServiceUnavailableEncoded)
            .add_error(504, GatewayTimeoutEncoded)
            .serialize()
            .set_method("POST")
            .set_body(request_body)
        )

        response, status, content = self.send_request(serialized_request)
        return (
            None
            if response in (b"", "")
            else (
                PackageGrantResult.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(PackageGrantResult, response)
            )
        )

    @cast_models
    def update_grant(
        self,
        organization_name: str,
        name: str,
        grant_id: str,
        *,
        expires_at: Union[Any, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> PackageGrantResult:
        """update_grant

        :param request_body: The request body.
        :type request_body: PackagesUpdateGrantRequest
        :param organization_name: organization_name
        :type organization_name: str
        :param name: name
        :type name: str
        :param grant_id: grant_id
        :type grant_id: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: PackageGrantResult
        """

        Validator(str).validate(organization_name, "organization_name")
        Validator(str).validate(name, "name")
        Validator(str).validate(grant_id, "grant_id")

        resolved_config = self._get_resolved_config(
            self._update_grant_config, request_options
        )

        request_body = PackagesUpdateGrantRequest(
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"expires_at": expires_at}.items()
                    if v is not SENTINEL
                }
            )
        )
        Validator(PackagesUpdateGrantRequest).validate(request_body, "request_body")
        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/packages/{{organization_name}}/{{name}}/grants/{{grant_id}}",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("organization_name", organization_name)
            .add_path("name", name)
            .add_path("grant_id", grant_id)
            .add_error(401, UnauthorizedEncoded)
            .add_error(403, ForbiddenEncoded)
            .add_error(404, NotFoundEncoded)
            .add_error(429, TooManyRequestsEncoded)
            .add_error(500, InternalServerErrorEncoded)
            .add_error(502, BadGatewayEncoded)
            .add_error(503, ServiceUnavailableEncoded)
            .add_error(504, GatewayTimeoutEncoded)
            .serialize()
            .set_method("PATCH")
            .set_body(request_body)
        )

        response, status, content = self.send_request(serialized_request)
        return (
            None
            if response in (b"", "")
            else (
                PackageGrantResult.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(PackageGrantResult, response)
            )
        )

    @cast_models
    def delete_grant(
        self,
        organization_name: str,
        name: str,
        grant_id: str,
        *,
        dry_run: PackagesDeleteGrantRequestDryRun = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> PackageGrantResult:
        """delete_grant

        :param organization_name: organization_name
        :type organization_name: str
        :param name: name
        :type name: str
        :param grant_id: grant_id
        :type grant_id: str
        :param dry_run: dry_run, defaults to None
        :type dry_run: PackagesDeleteGrantRequestDryRun, optional
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: PackageGrantResult
        """

        Validator(str).validate(organization_name, "organization_name")
        Validator(str).validate(name, "name")
        Validator(str).validate(grant_id, "grant_id")
        Validator(PackagesDeleteGrantRequestDryRun).is_optional().validate(
            dry_run, "dry_run"
        )

        resolved_config = self._get_resolved_config(
            self._delete_grant_config, request_options
        )

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/packages/{{organization_name}}/{{name}}/grants/{{grant_id}}",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("organization_name", organization_name)
            .add_path("name", name)
            .add_path("grant_id", grant_id)
            .add_query("dry_run", dry_run)
            .add_error(401, UnauthorizedEncoded)
            .add_error(403, ForbiddenEncoded)
            .add_error(404, NotFoundEncoded)
            .add_error(429, TooManyRequestsEncoded)
            .add_error(500, InternalServerErrorEncoded)
            .add_error(502, BadGatewayEncoded)
            .add_error(503, ServiceUnavailableEncoded)
            .add_error(504, GatewayTimeoutEncoded)
            .serialize()
            .set_method("DELETE")
        )

        response, status, content = self.send_request(serialized_request)
        return (
            None
            if response in (b"", "")
            else (
                PackageGrantResult.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(PackageGrantResult, response)
            )
        )

    @cast_models
    def set_visibility(
        self,
        organization_name: str,
        name: str,
        *,
        visibility: Union[PackagesSetVisibilityRequestVisibility, None] = SENTINEL,
        toggle: bool = SENTINEL,
        cascade: bool = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> SetPackageVisibilityResponse:
        """set_visibility

        :param request_body: The request body.
        :type request_body: PackagesSetVisibilityRequest
        :param organization_name: organization_name
        :type organization_name: str
        :param name: name
        :type name: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: SetPackageVisibilityResponse
        """

        Validator(str).validate(organization_name, "organization_name")
        Validator(str).validate(name, "name")

        resolved_config = self._get_resolved_config(
            self._set_visibility_config, request_options
        )

        request_body = PackagesSetVisibilityRequest(
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "visibility": visibility,
                        "toggle": toggle,
                        "cascade": cascade,
                    }.items()
                    if v is not SENTINEL
                }
            )
        )
        Validator(PackagesSetVisibilityRequest).validate(request_body, "request_body")
        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/packages/{{organization_name}}/{{name}}/visibility",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("organization_name", organization_name)
            .add_path("name", name)
            .add_error(401, UnauthorizedEncoded)
            .add_error(403, ForbiddenEncoded)
            .add_error(404, NotFoundEncoded)
            .add_error(429, TooManyRequestsEncoded)
            .add_error(500, InternalServerErrorEncoded)
            .add_error(502, BadGatewayEncoded)
            .add_error(503, ServiceUnavailableEncoded)
            .add_error(504, GatewayTimeoutEncoded)
            .serialize()
            .set_method("PATCH")
            .set_body(request_body)
        )

        response, status, content = self.send_request(serialized_request)
        return (
            None
            if response in (b"", "")
            else (
                SetPackageVisibilityResponse.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(SetPackageVisibilityResponse, response)
            )
        )

    @cast_models
    def update_organization_access(
        self,
        organization_name: str,
        name: str,
        target_organization_id: str,
        *,
        action: PackagesUpdateOrganizationAccessRequestAction,
        confirm_non_member_organization: bool = SENTINEL,
        dry_run: bool = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> UpdatePackageAccessResponse:
        """update_organization_access

        :param request_body: The request body.
        :type request_body: PackagesUpdateOrganizationAccessRequest
        :param organization_name: organization_name
        :type organization_name: str
        :param name: name
        :type name: str
        :param target_organization_id: target_organization_id
        :type target_organization_id: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: UpdatePackageAccessResponse
        """

        Validator(str).validate(organization_name, "organization_name")
        Validator(str).validate(name, "name")
        Validator(str).validate(target_organization_id, "target_organization_id")

        resolved_config = self._get_resolved_config(
            self._update_organization_access_config, request_options
        )

        request_body = PackagesUpdateOrganizationAccessRequest(
            action=action,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "confirm_non_member_organization": confirm_non_member_organization,
                        "dry_run": dry_run,
                    }.items()
                    if v is not SENTINEL
                }
            ),
        )
        Validator(PackagesUpdateOrganizationAccessRequest).validate(
            request_body, "request_body"
        )
        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/packages/{{organization_name}}/{{name}}/access/organizations/{{target_organization_id}}",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("organization_name", organization_name)
            .add_path("name", name)
            .add_path("target_organization_id", target_organization_id)
            .add_error(401, UnauthorizedEncoded)
            .add_error(403, ForbiddenEncoded)
            .add_error(404, NotFoundEncoded)
            .add_error(429, TooManyRequestsEncoded)
            .add_error(500, InternalServerErrorEncoded)
            .add_error(502, BadGatewayEncoded)
            .add_error(503, ServiceUnavailableEncoded)
            .add_error(504, GatewayTimeoutEncoded)
            .serialize()
            .set_method("PATCH")
            .set_body(request_body)
        )

        response, status, content = self.send_request(serialized_request)
        return (
            None
            if response in (b"", "")
            else (
                UpdatePackageAccessResponse.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(UpdatePackageAccessResponse, response)
            )
        )

    @cast_models
    def get_access(
        self,
        organization_name: str,
        name: str,
        *,
        request_options: Optional[RequestOptions] = None,
    ) -> PackageAccess:
        """get_access

        :param organization_name: organization_name
        :type organization_name: str
        :param name: name
        :type name: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: PackageAccess
        """

        Validator(str).validate(organization_name, "organization_name")
        Validator(str).validate(name, "name")

        resolved_config = self._get_resolved_config(
            self._get_access_config, request_options
        )

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/packages/{{organization_name}}/{{name}}/access",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("organization_name", organization_name)
            .add_path("name", name)
            .add_error(401, UnauthorizedEncoded)
            .add_error(403, ForbiddenEncoded)
            .add_error(404, NotFoundEncoded)
            .add_error(429, TooManyRequestsEncoded)
            .add_error(500, InternalServerErrorEncoded)
            .add_error(502, BadGatewayEncoded)
            .add_error(503, ServiceUnavailableEncoded)
            .add_error(504, GatewayTimeoutEncoded)
            .serialize()
            .set_method("GET")
        )

        response, status, content = self.send_request(serialized_request)
        return (
            None
            if response in (b"", "")
            else (
                PackageAccess.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(PackageAccess, response)
            )
        )

    @cast_models
    def get_version(
        self,
        organization_name: str,
        name: str,
        ref: str,
        *,
        include_private_task_count: PackagesGetVersionRequestIncludePrivateTaskCount = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> PackageVersionDetail:
        """get_version

        :param organization_name: organization_name
        :type organization_name: str
        :param name: name
        :type name: str
        :param ref: ref
        :type ref: str
        :param include_private_task_count: include_private_task_count, defaults to None
        :type include_private_task_count: PackagesGetVersionRequestIncludePrivateTaskCount, optional
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: PackageVersionDetail
        """

        Validator(str).validate(organization_name, "organization_name")
        Validator(str).validate(name, "name")
        Validator(str).validate(ref, "ref")
        Validator(
            PackagesGetVersionRequestIncludePrivateTaskCount
        ).is_optional().validate(
            include_private_task_count, "include_private_task_count"
        )

        resolved_config = self._get_resolved_config(
            self._get_version_config, request_options
        )

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/packages/{{organization_name}}/{{name}}/versions/{{ref}}",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("organization_name", organization_name)
            .add_path("name", name)
            .add_path("ref", ref)
            .add_query("include_private_task_count", include_private_task_count)
            .add_error(401, UnauthorizedEncoded)
            .add_error(403, ForbiddenEncoded)
            .add_error(404, NotFoundEncoded)
            .add_error(429, TooManyRequestsEncoded)
            .add_error(500, InternalServerErrorEncoded)
            .add_error(502, BadGatewayEncoded)
            .add_error(503, ServiceUnavailableEncoded)
            .add_error(504, GatewayTimeoutEncoded)
            .serialize()
            .set_method("GET")
        )

        response, status, content = self.send_request(serialized_request)
        return (
            None
            if response in (b"", "")
            else (
                PackageVersionDetail_adapter.validate_python(response)
                if should_validate_response(resolved_config)
                else construct_lenient(PackageVersionDetail, response)
            )
        )

    @cast_models
    def unpublish_version(
        self,
        organization_name: str,
        name: str,
        ref: str,
        *,
        version_id: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> UnpublishedPackageVersion:
        """Deletes a version of a package the caller's organization owns, so its version can be published again. Only within 72 hours of publishing, and never the package's only version, a task version a dataset includes or a queued or running hosted trial uses, or a dataset version a leaderboard uses (409). A version tagged `latest` hands the tag to the newest remaining unyanked version.

        :param organization_name: organization_name
        :type organization_name: str
        :param name: name
        :type name: str
        :param ref: ref
        :type ref: str
        :param version_id: version_id, defaults to None
        :type version_id: str, optional
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: UnpublishedPackageVersion
        """

        Validator(str).validate(organization_name, "organization_name")
        Validator(str).validate(name, "name")
        Validator(str).validate(ref, "ref")
        Validator(str).is_optional().validate(version_id, "version_id")

        resolved_config = self._get_resolved_config(
            self._unpublish_version_config, request_options
        )

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/packages/{{organization_name}}/{{name}}/versions/{{ref}}",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("organization_name", organization_name)
            .add_path("name", name)
            .add_path("ref", ref)
            .add_query("version_id", version_id)
            .add_error(401, UnauthorizedEncoded)
            .add_error(403, ForbiddenEncoded)
            .add_error(404, NotFoundEncoded)
            .add_error(429, TooManyRequestsEncoded)
            .add_error(500, InternalServerErrorEncoded)
            .add_error(502, BadGatewayEncoded)
            .add_error(503, ServiceUnavailableEncoded)
            .add_error(504, GatewayTimeoutEncoded)
            .serialize()
            .set_method("DELETE")
        )

        response, status, content = self.send_request(serialized_request)
        return (
            None
            if response in (b"", "")
            else (
                UnpublishedPackageVersion.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(UnpublishedPackageVersion, response)
            )
        )

    @cast_models
    def get_version_manifest(
        self,
        organization_name: str,
        name: str,
        ref: str,
        *,
        request_options: Optional[RequestOptions] = None,
    ) -> PackageVersionManifest:
        """get_version_manifest

        :param organization_name: organization_name
        :type organization_name: str
        :param name: name
        :type name: str
        :param ref: ref
        :type ref: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: PackageVersionManifest
        """

        Validator(str).validate(organization_name, "organization_name")
        Validator(str).validate(name, "name")
        Validator(str).validate(ref, "ref")

        resolved_config = self._get_resolved_config(
            self._get_version_manifest_config, request_options
        )

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/packages/{{organization_name}}/{{name}}/versions/{{ref}}/manifest",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("organization_name", organization_name)
            .add_path("name", name)
            .add_path("ref", ref)
            .add_error(401, UnauthorizedEncoded)
            .add_error(403, ForbiddenEncoded)
            .add_error(404, NotFoundEncoded)
            .add_error(429, TooManyRequestsEncoded)
            .add_error(500, InternalServerErrorEncoded)
            .add_error(502, BadGatewayEncoded)
            .add_error(503, ServiceUnavailableEncoded)
            .add_error(504, GatewayTimeoutEncoded)
            .serialize()
            .set_method("GET")
        )

        response, status, content = self.send_request(serialized_request)
        return (
            None
            if response in (b"", "")
            else (
                PackageVersionManifest_adapter.validate_python(response)
                if should_validate_response(resolved_config)
                else construct_lenient(PackageVersionManifest, response)
            )
        )

    @cast_models
    def list_version_files(
        self,
        organization_name: str,
        name: str,
        ref: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> SyncPager[RegistryVersionFile]:
        """list_version_files

        :param organization_name: organization_name
        :type organization_name: str
        :param name: name
        :type name: str
        :param ref: ref
        :type ref: str
        :param page_size: page_size, defaults to None
        :type page_size: str, optional
        :param cursor: cursor, defaults to None
        :type cursor: str, optional
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: SyncPager[RegistryVersionFile]
        """
        self = self._for_one_call()

        Validator(str).validate(organization_name, "organization_name")
        Validator(str).validate(name, "name")
        Validator(str).validate(ref, "ref")
        Validator(str).is_optional().validate(page_size, "page_size")
        Validator(str).is_optional().validate(cursor, "cursor")

        resolved_config = self._get_resolved_config(
            self._list_version_files_config, request_options
        )

        def _paginate() -> Generator[List[RegistryVersionFile], None, None]:
            nonlocal cursor
            while True:
                serialized_request = (
                    Serializer(
                        f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/packages/{{organization_name}}/{{name}}/versions/{{ref}}/files",
                        [self.get_access_token(resolved_config)],
                        resolved_config,
                    )
                    .add_header(
                        "Harbor-API-Version",
                        self._global_headers.get("Harbor-API-Version"),
                    )
                    .add_path("organization_name", organization_name)
                    .add_path("name", name)
                    .add_path("ref", ref)
                    .add_query("page_size", page_size)
                    .add_query("cursor", cursor)
                    .add_error(401, UnauthorizedEncoded)
                    .add_error(403, ForbiddenEncoded)
                    .add_error(404, NotFoundEncoded)
                    .add_error(429, TooManyRequestsEncoded)
                    .add_error(500, InternalServerErrorEncoded)
                    .add_error(502, BadGatewayEncoded)
                    .add_error(503, ServiceUnavailableEncoded)
                    .add_error(504, GatewayTimeoutEncoded)
                    .serialize()
                    .set_method("GET")
                )
                response, status, content = self.send_request(serialized_request)
                parsed_response = (
                    PackageVersionFilePage.model_validate(response)
                    if should_validate_response(resolved_config)
                    else construct_lenient(PackageVersionFilePage, response)
                )
                current_page = parsed_response.items

                yield current_page

                next_cursor = parsed_response.next_cursor
                if not next_cursor:
                    break

                cursor = next_cursor

        return SyncPager(_paginate(), lambda: self._last_response)

    @cast_models
    def list_tags(
        self,
        organization_name: str,
        name: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> SyncPager[PackageTag]:
        """list_tags

        :param organization_name: organization_name
        :type organization_name: str
        :param name: name
        :type name: str
        :param page_size: page_size, defaults to None
        :type page_size: str, optional
        :param cursor: cursor, defaults to None
        :type cursor: str, optional
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: SyncPager[PackageTag]
        """

        Validator(str).validate(organization_name, "organization_name")
        Validator(str).validate(name, "name")
        Validator(str).is_optional().validate(page_size, "page_size")
        Validator(str).is_optional().validate(cursor, "cursor")

        resolved_config = self._get_resolved_config(
            self._list_tags_config, request_options
        )

        def _paginate() -> Generator[List[PackageTag], None, None]:
            nonlocal cursor
            while True:
                serialized_request = (
                    Serializer(
                        f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/packages/{{organization_name}}/{{name}}/tags",
                        [self.get_access_token(resolved_config)],
                        resolved_config,
                    )
                    .add_header(
                        "Harbor-API-Version",
                        self._global_headers.get("Harbor-API-Version"),
                    )
                    .add_path("organization_name", organization_name)
                    .add_path("name", name)
                    .add_query("page_size", page_size)
                    .add_query("cursor", cursor)
                    .add_error(401, UnauthorizedEncoded)
                    .add_error(403, ForbiddenEncoded)
                    .add_error(404, NotFoundEncoded)
                    .add_error(429, TooManyRequestsEncoded)
                    .add_error(500, InternalServerErrorEncoded)
                    .add_error(502, BadGatewayEncoded)
                    .add_error(503, ServiceUnavailableEncoded)
                    .add_error(504, GatewayTimeoutEncoded)
                    .serialize()
                    .set_method("GET")
                )
                response, status, content = self.send_request(serialized_request)
                parsed_response = (
                    PackagesListTagsResponse.model_validate(response)
                    if should_validate_response(resolved_config)
                    else construct_lenient(PackagesListTagsResponse, response)
                )
                current_page = parsed_response.items

                yield current_page

                next_cursor = parsed_response.next_cursor
                if not next_cursor:
                    break

                cursor = next_cursor

        return SyncPager(_paginate(), lambda: self._last_response)

    @cast_models
    def tag_version(
        self,
        organization_name: str,
        name: str,
        tag: str,
        *,
        revision: int,
        request_options: Optional[RequestOptions] = None,
    ) -> TagPackageVersionResponse:
        """tag_version

        :param request_body: The request body.
        :type request_body: TagPackageVersionRequest
        :param organization_name: organization_name
        :type organization_name: str
        :param name: name
        :type name: str
        :param tag: tag
        :type tag: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: TagPackageVersionResponse
        """

        Validator(str).validate(organization_name, "organization_name")
        Validator(str).validate(name, "name")
        Validator(str).validate(tag, "tag")

        resolved_config = self._get_resolved_config(
            self._tag_version_config, request_options
        )

        request_body = TagPackageVersionRequest(revision=revision)
        Validator(TagPackageVersionRequest).validate(request_body, "request_body")
        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/packages/{{organization_name}}/{{name}}/tags/{{tag}}",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("organization_name", organization_name)
            .add_path("name", name)
            .add_path("tag", tag)
            .add_error(401, UnauthorizedEncoded)
            .add_error(403, ForbiddenEncoded)
            .add_error(404, NotFoundEncoded)
            .add_error(429, TooManyRequestsEncoded)
            .add_error(500, InternalServerErrorEncoded)
            .add_error(502, BadGatewayEncoded)
            .add_error(503, ServiceUnavailableEncoded)
            .add_error(504, GatewayTimeoutEncoded)
            .serialize()
            .set_method("PUT")
            .set_body(request_body)
        )

        response, status, content = self.send_request(serialized_request)
        return (
            None
            if response in (b"", "")
            else (
                TagPackageVersionResponse.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(TagPackageVersionResponse, response)
            )
        )

    @cast_models
    def reserve_temporary_task(
        self,
        *,
        content_hash: str,
        idempotency_key: str,
        organization_id: Union[str, None] = SENTINEL,
        name: Union[str, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> ReserveTemporaryTaskResponse:
        """reserve_temporary_task

        :param request_body: The request body.
        :type request_body: ReserveTemporaryPackageRequest
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: ReserveTemporaryTaskResponse
        """

        resolved_config = self._get_resolved_config(
            self._reserve_temporary_task_config, request_options
        )

        request_body = ReserveTemporaryPackageRequest(
            content_hash=content_hash,
            idempotency_key=idempotency_key,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "organization_id": organization_id,
                        "name": name,
                    }.items()
                    if v is not SENTINEL
                }
            ),
        )
        Validator(ReserveTemporaryPackageRequest).validate(request_body, "request_body")
        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/packages/reserve-temporary",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_error(401, UnauthorizedEncoded)
            .add_error(403, ForbiddenEncoded)
            .add_error(404, NotFoundEncoded)
            .add_error(429, TooManyRequestsEncoded)
            .add_error(500, InternalServerErrorEncoded)
            .add_error(502, BadGatewayEncoded)
            .add_error(503, ServiceUnavailableEncoded)
            .add_error(504, GatewayTimeoutEncoded)
            .serialize()
            .set_method("POST")
            .set_body(request_body)
        )

        response, status, content = self.send_request(serialized_request)
        return (
            None
            if response in (b"", "")
            else (
                ReserveTemporaryTaskResponse.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(ReserveTemporaryTaskResponse, response)
            )
        )

    @cast_models
    def get_private_task_count(
        self,
        organization_name: str,
        name: str,
        *,
        request_options: Optional[RequestOptions] = None,
    ) -> int:
        """get_private_task_count

        :param organization_name: organization_name
        :type organization_name: str
        :param name: name
        :type name: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: int
        """

        Validator(str).validate(organization_name, "organization_name")
        Validator(str).validate(name, "name")

        resolved_config = self._get_resolved_config(
            self._get_private_task_count_config, request_options
        )

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/packages/{{organization_name}}/{{name}}/private-task-count",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("organization_name", organization_name)
            .add_path("name", name)
            .add_error(401, UnauthorizedEncoded)
            .add_error(403, ForbiddenEncoded)
            .add_error(404, NotFoundEncoded)
            .add_error(429, TooManyRequestsEncoded)
            .add_error(500, InternalServerErrorEncoded)
            .add_error(502, BadGatewayEncoded)
            .add_error(503, ServiceUnavailableEncoded)
            .add_error(504, GatewayTimeoutEncoded)
            .serialize()
            .set_method("GET")
        )

        response, status, content = self.send_request(serialized_request)
        return response

    @cast_models
    def list_version_catalog(
        self,
        *,
        type: PackagesListVersionCatalogRequestType,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        organization_id: str = SENTINEL,
        include_yanked: PackagesListVersionCatalogRequestIncludeYanked = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> SyncPager[PackageVersionSummary]:
        """list_version_catalog

        :param type: type
        :type type: PackagesListVersionCatalogRequestType
        :param page_size: page_size, defaults to None
        :type page_size: str, optional
        :param cursor: cursor, defaults to None
        :type cursor: str, optional
        :param organization_id: organization_id, defaults to None
        :type organization_id: str, optional
        :param include_yanked: include_yanked, defaults to None
        :type include_yanked: PackagesListVersionCatalogRequestIncludeYanked, optional
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: SyncPager[PackageVersionSummary]
        """
        self = self._for_one_call()

        Validator(PackagesListVersionCatalogRequestType).validate(type, "type")
        Validator(str).is_optional().validate(page_size, "page_size")
        Validator(str).is_optional().validate(cursor, "cursor")
        Validator(str).is_optional().validate(organization_id, "organization_id")
        Validator(
            PackagesListVersionCatalogRequestIncludeYanked
        ).is_optional().validate(include_yanked, "include_yanked")

        resolved_config = self._get_resolved_config(
            self._list_version_catalog_config, request_options
        )

        def _paginate() -> Generator[List[PackageVersionSummary], None, None]:
            nonlocal cursor
            while True:
                serialized_request = (
                    Serializer(
                        f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/packages/versions",
                        [self.get_access_token(resolved_config)],
                        resolved_config,
                    )
                    .add_header(
                        "Harbor-API-Version",
                        self._global_headers.get("Harbor-API-Version"),
                    )
                    .add_query("page_size", page_size)
                    .add_query("cursor", cursor)
                    .add_query("type", type)
                    .add_query("organization_id", organization_id)
                    .add_query("include_yanked", include_yanked)
                    .add_error(401, UnauthorizedEncoded)
                    .add_error(403, ForbiddenEncoded)
                    .add_error(404, NotFoundEncoded)
                    .add_error(429, TooManyRequestsEncoded)
                    .add_error(500, InternalServerErrorEncoded)
                    .add_error(502, BadGatewayEncoded)
                    .add_error(503, ServiceUnavailableEncoded)
                    .add_error(504, GatewayTimeoutEncoded)
                    .serialize()
                    .set_method("GET")
                )
                response, status, content = self.send_request(serialized_request)
                parsed_response = (
                    PackageVersionCatalogPage.model_validate(response)
                    if should_validate_response(resolved_config)
                    else construct_lenient(PackageVersionCatalogPage, response)
                )
                current_page = parsed_response.items

                yield current_page

                next_cursor = parsed_response.next_cursor
                if not next_cursor:
                    break

                cursor = next_cursor

        return SyncPager(_paginate(), lambda: self._last_response)

    @cast_models
    def list_share_links(
        self,
        organization_name: str,
        name: str,
        *,
        request_options: Optional[RequestOptions] = None,
    ) -> PackagesListShareLinksResponse:
        """list_share_links

        :param organization_name: organization_name
        :type organization_name: str
        :param name: name
        :type name: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: PackagesListShareLinksResponse
        """

        Validator(str).validate(organization_name, "organization_name")
        Validator(str).validate(name, "name")

        resolved_config = self._get_resolved_config(
            self._list_share_links_config, request_options
        )

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/packages/{{organization_name}}/{{name}}/share-links",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("organization_name", organization_name)
            .add_path("name", name)
            .add_error(401, UnauthorizedEncoded)
            .add_error(403, ForbiddenEncoded)
            .add_error(404, NotFoundEncoded)
            .add_error(429, TooManyRequestsEncoded)
            .add_error(500, InternalServerErrorEncoded)
            .add_error(502, BadGatewayEncoded)
            .add_error(503, ServiceUnavailableEncoded)
            .add_error(504, GatewayTimeoutEncoded)
            .serialize()
            .set_method("GET")
        )

        response, status, content = self.send_request(serialized_request)
        return (
            None
            if response in (b"", "")
            else (
                PackagesListShareLinksResponse.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(PackagesListShareLinksResponse, response)
            )
        )

    @cast_models
    def create_share_link(
        self,
        organization_name: str,
        name_: str,
        *,
        name: str,
        link_password: str,
        expires_in_days: Union[int, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> PackagesCreateShareLinkResponse:
        """create_share_link

        :param request_body: The request body.
        :type request_body: PackagesCreateShareLinkRequest
        :param organization_name: organization_name
        :type organization_name: str
        :param name_: name_
        :type name_: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: PackagesCreateShareLinkResponse
        """

        Validator(str).validate(organization_name, "organization_name")
        Validator(str).validate(name_, "name_")

        resolved_config = self._get_resolved_config(
            self._create_share_link_config, request_options
        )

        request_body = PackagesCreateShareLinkRequest(
            name=name,
            link_password=link_password,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"expires_in_days": expires_in_days}.items()
                    if v is not SENTINEL
                }
            ),
        )
        Validator(PackagesCreateShareLinkRequest).validate(request_body, "request_body")
        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/packages/{{organization_name}}/{{name}}/share-links",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("organization_name", organization_name)
            .add_path("name", name_)
            .add_error(401, UnauthorizedEncoded)
            .add_error(403, ForbiddenEncoded)
            .add_error(404, NotFoundEncoded)
            .add_error(429, TooManyRequestsEncoded)
            .add_error(500, InternalServerErrorEncoded)
            .add_error(502, BadGatewayEncoded)
            .add_error(503, ServiceUnavailableEncoded)
            .add_error(504, GatewayTimeoutEncoded)
            .serialize()
            .set_method("POST")
            .set_body(request_body)
        )

        response, status, content = self.send_request(serialized_request)
        return (
            None
            if response in (b"", "")
            else (
                PackagesCreateShareLinkResponse.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(PackagesCreateShareLinkResponse, response)
            )
        )

    @cast_models
    def get_share_link(
        self, link_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> PackagesGetShareLinkResponse:
        """get_share_link

        :param link_id: link_id
        :type link_id: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: PackagesGetShareLinkResponse
        """

        Validator(str).validate(link_id, "link_id")

        resolved_config = self._get_resolved_config(
            self._get_share_link_config, request_options
        )

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/share-links/{{link_id}}",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("link_id", link_id)
            .add_error(401, UnauthorizedEncoded)
            .add_error(403, ForbiddenEncoded)
            .add_error(404, NotFoundEncoded)
            .add_error(429, TooManyRequestsEncoded)
            .add_error(500, InternalServerErrorEncoded)
            .add_error(502, BadGatewayEncoded)
            .add_error(503, ServiceUnavailableEncoded)
            .add_error(504, GatewayTimeoutEncoded)
            .serialize()
            .set_method("GET")
        )

        response, status, content = self.send_request(serialized_request)
        return (
            None
            if response in (b"", "")
            else (
                PackagesGetShareLinkResponse.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(PackagesGetShareLinkResponse, response)
            )
        )

    @cast_models
    def update_share_link(
        self,
        link_id: str,
        *,
        expires_at: Union[Any, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> PackagesUpdateShareLinkResponse:
        """update_share_link

        :param request_body: The request body.
        :type request_body: PackagesUpdateShareLinkRequest
        :param link_id: link_id
        :type link_id: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: PackagesUpdateShareLinkResponse
        """

        Validator(str).validate(link_id, "link_id")

        resolved_config = self._get_resolved_config(
            self._update_share_link_config, request_options
        )

        request_body = PackagesUpdateShareLinkRequest(
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"expires_at": expires_at}.items()
                    if v is not SENTINEL
                }
            )
        )
        Validator(PackagesUpdateShareLinkRequest).validate(request_body, "request_body")
        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/share-links/{{link_id}}",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("link_id", link_id)
            .add_error(401, UnauthorizedEncoded)
            .add_error(403, ForbiddenEncoded)
            .add_error(404, NotFoundEncoded)
            .add_error(429, TooManyRequestsEncoded)
            .add_error(500, InternalServerErrorEncoded)
            .add_error(502, BadGatewayEncoded)
            .add_error(503, ServiceUnavailableEncoded)
            .add_error(504, GatewayTimeoutEncoded)
            .serialize()
            .set_method("PATCH")
            .set_body(request_body)
        )

        response, status, content = self.send_request(serialized_request)
        return (
            None
            if response in (b"", "")
            else (
                PackagesUpdateShareLinkResponse.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(PackagesUpdateShareLinkResponse, response)
            )
        )

    @cast_models
    def revoke_share_link(
        self, link_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> PackagesRevokeShareLinkResponse:
        """revoke_share_link

        :param link_id: link_id
        :type link_id: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: PackagesRevokeShareLinkResponse
        """

        Validator(str).validate(link_id, "link_id")

        resolved_config = self._get_resolved_config(
            self._revoke_share_link_config, request_options
        )

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/share-links/{{link_id}}",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("link_id", link_id)
            .add_error(401, UnauthorizedEncoded)
            .add_error(403, ForbiddenEncoded)
            .add_error(404, NotFoundEncoded)
            .add_error(429, TooManyRequestsEncoded)
            .add_error(500, InternalServerErrorEncoded)
            .add_error(502, BadGatewayEncoded)
            .add_error(503, ServiceUnavailableEncoded)
            .add_error(504, GatewayTimeoutEncoded)
            .serialize()
            .set_method("DELETE")
        )

        response, status, content = self.send_request(serialized_request)
        return (
            None
            if response in (b"", "")
            else (
                PackagesRevokeShareLinkResponse.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(PackagesRevokeShareLinkResponse, response)
            )
        )

    @cast_models
    def redeem_share_link(
        self,
        link_id: str,
        *,
        password: str = SENTINEL,
        organization_id: str = SENTINEL,
        session: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> PackagesRedeemShareLinkResponse:
        """redeem_share_link

        :param request_body: The request body.
        :type request_body: PackagesRedeemShareLinkRequest
        :param link_id: link_id
        :type link_id: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: PackagesRedeemShareLinkResponse
        """

        Validator(str).validate(link_id, "link_id")

        resolved_config = self._get_resolved_config(
            self._redeem_share_link_config, request_options
        )

        request_body = PackagesRedeemShareLinkRequest(
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "password": password,
                        "organization_id": organization_id,
                        "session": session,
                    }.items()
                    if v is not SENTINEL
                }
            )
        )
        Validator(PackagesRedeemShareLinkRequest).validate(request_body, "request_body")
        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/share-links/{{link_id}}/grants",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("link_id", link_id)
            .add_error(401, UnauthorizedEncoded)
            .add_error(403, ForbiddenEncoded)
            .add_error(404, NotFoundEncoded)
            .add_error(429, TooManyRequestsEncoded)
            .add_error(500, InternalServerErrorEncoded)
            .add_error(502, BadGatewayEncoded)
            .add_error(503, ServiceUnavailableEncoded)
            .add_error(504, GatewayTimeoutEncoded)
            .serialize()
            .set_method("POST")
            .set_body(request_body)
        )

        response, status, content = self.send_request(serialized_request)
        return (
            None
            if response in (b"", "")
            else (
                PackagesRedeemShareLinkResponse.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(PackagesRedeemShareLinkResponse, response)
            )
        )

    @cast_models
    def get(
        self,
        organization_name: str,
        name: str,
        *,
        request_options: Optional[RequestOptions] = None,
    ) -> RegistryPackage:
        """get

        :param organization_name: organization_name
        :type organization_name: str
        :param name: name
        :type name: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: RegistryPackage
        """

        Validator(str).validate(organization_name, "organization_name")
        Validator(str).validate(name, "name")

        resolved_config = self._get_resolved_config(self._get_config, request_options)

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/packages/{{organization_name}}/{{name}}",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("organization_name", organization_name)
            .add_path("name", name)
            .add_error(401, UnauthorizedEncoded)
            .add_error(403, ForbiddenEncoded)
            .add_error(404, NotFoundEncoded)
            .add_error(429, TooManyRequestsEncoded)
            .add_error(500, InternalServerErrorEncoded)
            .add_error(502, BadGatewayEncoded)
            .add_error(503, ServiceUnavailableEncoded)
            .add_error(504, GatewayTimeoutEncoded)
            .serialize()
            .set_method("GET")
        )

        response, status, content = self.send_request(serialized_request)
        return (
            None
            if response in (b"", "")
            else (
                RegistryPackage.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(RegistryPackage, response)
            )
        )

    @cast_models
    def get_permissions(
        self,
        organization_name: str,
        name: str,
        *,
        organization_id: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> PackageResourcePermissions:
        """get_permissions

        :param organization_name: organization_name
        :type organization_name: str
        :param name: name
        :type name: str
        :param organization_id: organization_id, defaults to None
        :type organization_id: str, optional
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: PackageResourcePermissions
        """

        Validator(str).validate(organization_name, "organization_name")
        Validator(str).validate(name, "name")
        Validator(str).is_optional().validate(organization_id, "organization_id")

        resolved_config = self._get_resolved_config(
            self._get_permissions_config, request_options
        )

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/packages/{{organization_name}}/{{name}}/permissions",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("organization_name", organization_name)
            .add_path("name", name)
            .add_query("organization_id", organization_id)
            .add_error(401, UnauthorizedEncoded)
            .add_error(403, ForbiddenEncoded)
            .add_error(404, NotFoundEncoded)
            .add_error(429, TooManyRequestsEncoded)
            .add_error(500, InternalServerErrorEncoded)
            .add_error(502, BadGatewayEncoded)
            .add_error(503, ServiceUnavailableEncoded)
            .add_error(504, GatewayTimeoutEncoded)
            .serialize()
            .set_method("GET")
        )

        response, status, content = self.send_request(serialized_request)
        return (
            None
            if response in (b"", "")
            else (
                PackageResourcePermissions.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(PackageResourcePermissions, response)
            )
        )

    @cast_models
    def list_versions(
        self,
        organization_name: str,
        name: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        include_yanked: PackagesListVersionsRequestIncludeYanked = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> SyncPager[RegistryPackageVersion]:
        """list_versions

        :param organization_name: organization_name
        :type organization_name: str
        :param name: name
        :type name: str
        :param page_size: page_size, defaults to None
        :type page_size: str, optional
        :param cursor: cursor, defaults to None
        :type cursor: str, optional
        :param include_yanked: include_yanked, defaults to None
        :type include_yanked: PackagesListVersionsRequestIncludeYanked, optional
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: SyncPager[RegistryPackageVersion]
        """
        self = self._for_one_call()

        Validator(str).validate(organization_name, "organization_name")
        Validator(str).validate(name, "name")
        Validator(str).is_optional().validate(page_size, "page_size")
        Validator(str).is_optional().validate(cursor, "cursor")
        Validator(PackagesListVersionsRequestIncludeYanked).is_optional().validate(
            include_yanked, "include_yanked"
        )

        resolved_config = self._get_resolved_config(
            self._list_versions_config, request_options
        )

        def _paginate() -> Generator[List[RegistryPackageVersion], None, None]:
            nonlocal cursor
            while True:
                serialized_request = (
                    Serializer(
                        f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/packages/{{organization_name}}/{{name}}/versions",
                        [self.get_access_token(resolved_config)],
                        resolved_config,
                    )
                    .add_header(
                        "Harbor-API-Version",
                        self._global_headers.get("Harbor-API-Version"),
                    )
                    .add_path("organization_name", organization_name)
                    .add_path("name", name)
                    .add_query("page_size", page_size)
                    .add_query("cursor", cursor)
                    .add_query("include_yanked", include_yanked)
                    .add_error(401, UnauthorizedEncoded)
                    .add_error(403, ForbiddenEncoded)
                    .add_error(404, NotFoundEncoded)
                    .add_error(429, TooManyRequestsEncoded)
                    .add_error(500, InternalServerErrorEncoded)
                    .add_error(502, BadGatewayEncoded)
                    .add_error(503, ServiceUnavailableEncoded)
                    .add_error(504, GatewayTimeoutEncoded)
                    .serialize()
                    .set_method("GET")
                )
                response, status, content = self.send_request(serialized_request)
                parsed_response = (
                    RegistryPackageVersionPage.model_validate(response)
                    if should_validate_response(resolved_config)
                    else construct_lenient(RegistryPackageVersionPage, response)
                )
                current_page = parsed_response.items

                yield current_page

                next_cursor = parsed_response.next_cursor
                if not next_cursor:
                    break

                cursor = next_cursor

        return SyncPager(_paginate(), lambda: self._last_response)

    @cast_models
    def download_archive(
        self,
        version_id: str,
        *,
        transfer_id: str = SENTINEL,
        dataset_version_id: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> StorageDownload:
        """download_archive

        :param version_id: version_id
        :type version_id: str
        :param transfer_id: transfer_id, defaults to None
        :type transfer_id: str, optional
        :param dataset_version_id: dataset_version_id, defaults to None
        :type dataset_version_id: str, optional
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: StorageDownload
        """

        Validator(str).validate(version_id, "version_id")
        Validator(str).is_optional().validate(transfer_id, "transfer_id")
        Validator(str).is_optional().validate(dataset_version_id, "dataset_version_id")

        resolved_config = self._get_resolved_config(
            self._download_archive_config, request_options
        )

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/packages/versions/{{version_id}}/archive",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("version_id", version_id)
            .add_query("transfer_id", transfer_id)
            .add_query("dataset_version_id", dataset_version_id)
            .add_error(401, UnauthorizedEncoded)
            .add_error(403, ForbiddenEncoded)
            .add_error(404, NotFoundEncoded)
            .add_error(429, TooManyRequestsEncoded)
            .add_error(500, InternalServerErrorEncoded)
            .add_error(502, BadGatewayEncoded)
            .add_error(503, ServiceUnavailableEncoded)
            .add_error(504, GatewayTimeoutEncoded)
            .serialize()
            .set_method("GET")
        )

        response, status, content = self.send_request(serialized_request)
        return (
            None
            if response in (b"", "")
            else (
                StorageDownload.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(StorageDownload, response)
            )
        )

    @cast_models
    def download_file(
        self,
        version_id: str,
        file: str,
        *,
        transfer_id: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> StorageDownload:
        """download_file

        :param version_id: version_id
        :type version_id: str
        :param file: file
        :type file: str
        :param transfer_id: transfer_id, defaults to None
        :type transfer_id: str, optional
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: StorageDownload
        """

        Validator(str).validate(version_id, "version_id")
        Validator(str).validate(file, "file")
        Validator(str).is_optional().validate(transfer_id, "transfer_id")

        resolved_config = self._get_resolved_config(
            self._download_file_config, request_options
        )

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/packages/versions/{{version_id}}/files/{{file}}",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("version_id", version_id)
            .add_path("file", file)
            .add_query("transfer_id", transfer_id)
            .add_error(401, UnauthorizedEncoded)
            .add_error(403, ForbiddenEncoded)
            .add_error(404, NotFoundEncoded)
            .add_error(429, TooManyRequestsEncoded)
            .add_error(500, InternalServerErrorEncoded)
            .add_error(502, BadGatewayEncoded)
            .add_error(503, ServiceUnavailableEncoded)
            .add_error(504, GatewayTimeoutEncoded)
            .serialize()
            .set_method("GET")
        )

        response, status, content = self.send_request(serialized_request)
        return (
            None
            if response in (b"", "")
            else (
                StorageDownload.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(StorageDownload, response)
            )
        )


class RawPackagesClient:
    """
    Raw-response client for PackagesClient.

    Each method delegates to the matching :class:`PackagesClient` method and wraps the result in
    an ``HttpResponse[T]`` so callers can read ``.data`` alongside ``.status_code`` and
    ``.headers``.
    """

    def __init__(self, client: PackagesClient):
        self._client = client
        self._client_wrapper = client._client_wrapper

    def list_grants(
        self,
        organization_name: str,
        name: str,
        *,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[PackageGrants]:
        data = PackagesClient.list_grants(
            self._client, organization_name, name, request_options=request_options
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def create_grant(
        self,
        organization_name: str,
        name: str,
        *,
        organization_id: str,
        expires_at: Union[Any, None] = SENTINEL,
        confirm_non_member_organization: bool = SENTINEL,
        dry_run: bool = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[PackageGrantResult]:
        data = PackagesClient.create_grant(
            self._client,
            organization_name,
            name,
            organization_id=organization_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "expires_at": expires_at,
                        "confirm_non_member_organization": confirm_non_member_organization,
                        "dry_run": dry_run,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def update_grant(
        self,
        organization_name: str,
        name: str,
        grant_id: str,
        *,
        expires_at: Union[Any, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[PackageGrantResult]:
        data = PackagesClient.update_grant(
            self._client,
            organization_name,
            name,
            grant_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"expires_at": expires_at}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def delete_grant(
        self,
        organization_name: str,
        name: str,
        grant_id: str,
        *,
        dry_run: PackagesDeleteGrantRequestDryRun = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[PackageGrantResult]:
        data = PackagesClient.delete_grant(
            self._client,
            organization_name,
            name,
            grant_id,
            **dict[str, Any](
                {k: v for k, v in {"dry_run": dry_run}.items() if v is not SENTINEL}
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def set_visibility(
        self,
        organization_name: str,
        name: str,
        *,
        visibility: Union[PackagesSetVisibilityRequestVisibility, None] = SENTINEL,
        toggle: bool = SENTINEL,
        cascade: bool = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[SetPackageVisibilityResponse]:
        data = PackagesClient.set_visibility(
            self._client,
            organization_name,
            name,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "visibility": visibility,
                        "toggle": toggle,
                        "cascade": cascade,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def update_organization_access(
        self,
        organization_name: str,
        name: str,
        target_organization_id: str,
        *,
        action: PackagesUpdateOrganizationAccessRequestAction,
        confirm_non_member_organization: bool = SENTINEL,
        dry_run: bool = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[UpdatePackageAccessResponse]:
        data = PackagesClient.update_organization_access(
            self._client,
            organization_name,
            name,
            target_organization_id,
            action=action,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "confirm_non_member_organization": confirm_non_member_organization,
                        "dry_run": dry_run,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def get_access(
        self,
        organization_name: str,
        name: str,
        *,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[PackageAccess]:
        data = PackagesClient.get_access(
            self._client, organization_name, name, request_options=request_options
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def get_version(
        self,
        organization_name: str,
        name: str,
        ref: str,
        *,
        include_private_task_count: PackagesGetVersionRequestIncludePrivateTaskCount = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[PackageVersionDetail]:
        data = PackagesClient.get_version(
            self._client,
            organization_name,
            name,
            ref,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "include_private_task_count": include_private_task_count
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def unpublish_version(
        self,
        organization_name: str,
        name: str,
        ref: str,
        *,
        version_id: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[UnpublishedPackageVersion]:
        data = PackagesClient.unpublish_version(
            self._client,
            organization_name,
            name,
            ref,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"version_id": version_id}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def get_version_manifest(
        self,
        organization_name: str,
        name: str,
        ref: str,
        *,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[PackageVersionManifest]:
        data = PackagesClient.get_version_manifest(
            self._client, organization_name, name, ref, request_options=request_options
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def list_version_files(
        self,
        organization_name: str,
        name: str,
        ref: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[SyncPager[RegistryVersionFile]]:
        data = PackagesClient.list_version_files(
            self._client,
            organization_name,
            name,
            ref,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"page_size": page_size, "cursor": cursor}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response_source=lambda: data.last_response)

    def list_tags(
        self,
        organization_name: str,
        name: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[SyncPager[PackageTag]]:
        data = PackagesClient.list_tags(
            self._client,
            organization_name,
            name,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"page_size": page_size, "cursor": cursor}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response_source=lambda: data.last_response)

    def tag_version(
        self,
        organization_name: str,
        name: str,
        tag: str,
        *,
        revision: int,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[TagPackageVersionResponse]:
        data = PackagesClient.tag_version(
            self._client,
            organization_name,
            name,
            tag,
            revision=revision,
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def reserve_temporary_task(
        self,
        *,
        content_hash: str,
        idempotency_key: str,
        organization_id: Union[str, None] = SENTINEL,
        name: Union[str, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[ReserveTemporaryTaskResponse]:
        data = PackagesClient.reserve_temporary_task(
            self._client,
            content_hash=content_hash,
            idempotency_key=idempotency_key,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "organization_id": organization_id,
                        "name": name,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def get_private_task_count(
        self,
        organization_name: str,
        name: str,
        *,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[int]:
        data = PackagesClient.get_private_task_count(
            self._client, organization_name, name, request_options=request_options
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def list_version_catalog(
        self,
        *,
        type: PackagesListVersionCatalogRequestType,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        organization_id: str = SENTINEL,
        include_yanked: PackagesListVersionCatalogRequestIncludeYanked = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[SyncPager[PackageVersionSummary]]:
        data = PackagesClient.list_version_catalog(
            self._client,
            type=type,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "page_size": page_size,
                        "cursor": cursor,
                        "organization_id": organization_id,
                        "include_yanked": include_yanked,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response_source=lambda: data.last_response)

    def list_share_links(
        self,
        organization_name: str,
        name: str,
        *,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[PackagesListShareLinksResponse]:
        data = PackagesClient.list_share_links(
            self._client, organization_name, name, request_options=request_options
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def create_share_link(
        self,
        organization_name: str,
        name_: str,
        *,
        name: str,
        link_password: str,
        expires_in_days: Union[int, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[PackagesCreateShareLinkResponse]:
        data = PackagesClient.create_share_link(
            self._client,
            organization_name,
            name_,
            name=name,
            link_password=link_password,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"expires_in_days": expires_in_days}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def get_share_link(
        self, link_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> HttpResponse[PackagesGetShareLinkResponse]:
        data = PackagesClient.get_share_link(
            self._client, link_id, request_options=request_options
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def update_share_link(
        self,
        link_id: str,
        *,
        expires_at: Union[Any, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[PackagesUpdateShareLinkResponse]:
        data = PackagesClient.update_share_link(
            self._client,
            link_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"expires_at": expires_at}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def revoke_share_link(
        self, link_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> HttpResponse[PackagesRevokeShareLinkResponse]:
        data = PackagesClient.revoke_share_link(
            self._client, link_id, request_options=request_options
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def redeem_share_link(
        self,
        link_id: str,
        *,
        password: str = SENTINEL,
        organization_id: str = SENTINEL,
        session: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[PackagesRedeemShareLinkResponse]:
        data = PackagesClient.redeem_share_link(
            self._client,
            link_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "password": password,
                        "organization_id": organization_id,
                        "session": session,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def get(
        self,
        organization_name: str,
        name: str,
        *,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[RegistryPackage]:
        data = PackagesClient.get(
            self._client, organization_name, name, request_options=request_options
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def get_permissions(
        self,
        organization_name: str,
        name: str,
        *,
        organization_id: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[PackageResourcePermissions]:
        data = PackagesClient.get_permissions(
            self._client,
            organization_name,
            name,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"organization_id": organization_id}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def list_versions(
        self,
        organization_name: str,
        name: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        include_yanked: PackagesListVersionsRequestIncludeYanked = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[SyncPager[RegistryPackageVersion]]:
        data = PackagesClient.list_versions(
            self._client,
            organization_name,
            name,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "page_size": page_size,
                        "cursor": cursor,
                        "include_yanked": include_yanked,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response_source=lambda: data.last_response)

    def download_archive(
        self,
        version_id: str,
        *,
        transfer_id: str = SENTINEL,
        dataset_version_id: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[StorageDownload]:
        data = PackagesClient.download_archive(
            self._client,
            version_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "transfer_id": transfer_id,
                        "dataset_version_id": dataset_version_id,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def download_file(
        self,
        version_id: str,
        file: str,
        *,
        transfer_id: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[StorageDownload]:
        data = PackagesClient.download_file(
            self._client,
            version_id,
            file,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"transfer_id": transfer_id}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)


class AsyncPackagesClient(PackagesClient):
    """
    Async wrapper for PackagesClient. Mirrors the sync client's endpoints (awaitable) and, for a
    resource with sub-resources, its lazy child accessors (returning the async child clients).
    """

    @property
    def with_raw_response(self) -> "AsyncRawPackagesClient":  # type: ignore[override]
        """
        Returns an async raw-response client whose methods mirror this resource but return
        ``HttpResponse[T]`` (parsed body plus the raw status code and headers).
        """
        return AsyncRawPackagesClient(self)

    def list_grants(
        self,
        organization_name: str,
        name: str,
        *,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[PackageGrants]:  # type: ignore[override]
        return to_async(super().list_grants)(
            organization_name, name, request_options=request_options
        )

    def create_grant(
        self,
        organization_name: str,
        name: str,
        *,
        organization_id: str,
        expires_at: Union[Any, None] = SENTINEL,
        confirm_non_member_organization: bool = SENTINEL,
        dry_run: bool = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[PackageGrantResult]:  # type: ignore[override]
        return to_async(super().create_grant)(
            organization_name,
            name,
            organization_id=organization_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "expires_at": expires_at,
                        "confirm_non_member_organization": confirm_non_member_organization,
                        "dry_run": dry_run,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

    def update_grant(
        self,
        organization_name: str,
        name: str,
        grant_id: str,
        *,
        expires_at: Union[Any, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[PackageGrantResult]:  # type: ignore[override]
        return to_async(super().update_grant)(
            organization_name,
            name,
            grant_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"expires_at": expires_at}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

    def delete_grant(
        self,
        organization_name: str,
        name: str,
        grant_id: str,
        *,
        dry_run: PackagesDeleteGrantRequestDryRun = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[PackageGrantResult]:  # type: ignore[override]
        return to_async(super().delete_grant)(
            organization_name,
            name,
            grant_id,
            **dict[str, Any](
                {k: v for k, v in {"dry_run": dry_run}.items() if v is not SENTINEL}
            ),
            request_options=request_options,
        )

    def set_visibility(
        self,
        organization_name: str,
        name: str,
        *,
        visibility: Union[PackagesSetVisibilityRequestVisibility, None] = SENTINEL,
        toggle: bool = SENTINEL,
        cascade: bool = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[SetPackageVisibilityResponse]:  # type: ignore[override]
        return to_async(super().set_visibility)(
            organization_name,
            name,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "visibility": visibility,
                        "toggle": toggle,
                        "cascade": cascade,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

    def update_organization_access(
        self,
        organization_name: str,
        name: str,
        target_organization_id: str,
        *,
        action: PackagesUpdateOrganizationAccessRequestAction,
        confirm_non_member_organization: bool = SENTINEL,
        dry_run: bool = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[UpdatePackageAccessResponse]:  # type: ignore[override]
        return to_async(super().update_organization_access)(
            organization_name,
            name,
            target_organization_id,
            action=action,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "confirm_non_member_organization": confirm_non_member_organization,
                        "dry_run": dry_run,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

    def get_access(
        self,
        organization_name: str,
        name: str,
        *,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[PackageAccess]:  # type: ignore[override]
        return to_async(super().get_access)(
            organization_name, name, request_options=request_options
        )

    def get_version(
        self,
        organization_name: str,
        name: str,
        ref: str,
        *,
        include_private_task_count: PackagesGetVersionRequestIncludePrivateTaskCount = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[PackageVersionDetail]:  # type: ignore[override]
        return to_async(super().get_version)(
            organization_name,
            name,
            ref,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "include_private_task_count": include_private_task_count
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

    def unpublish_version(
        self,
        organization_name: str,
        name: str,
        ref: str,
        *,
        version_id: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[UnpublishedPackageVersion]:  # type: ignore[override]
        return to_async(super().unpublish_version)(
            organization_name,
            name,
            ref,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"version_id": version_id}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

    def get_version_manifest(
        self,
        organization_name: str,
        name: str,
        ref: str,
        *,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[PackageVersionManifest]:  # type: ignore[override]
        return to_async(super().get_version_manifest)(
            organization_name, name, ref, request_options=request_options
        )

    def list_version_files(
        self,
        organization_name: str,
        name: str,
        ref: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> AsyncPager[RegistryVersionFile]:  # type: ignore[override]
        sync_pager = super().list_version_files(
            organization_name,
            name,
            ref,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"page_size": page_size, "cursor": cursor}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

        async def _paginate():
            pages = sync_pager.iter_pages()
            while True:
                page = await to_async(next)(pages, None)
                if page is None:
                    return
                yield page

        return AsyncPager(_paginate(), lambda: sync_pager.last_response)

    def list_tags(
        self,
        organization_name: str,
        name: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> AsyncPager[PackageTag]:  # type: ignore[override]
        sync_pager = super().list_tags(
            organization_name,
            name,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"page_size": page_size, "cursor": cursor}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

        async def _paginate():
            pages = sync_pager.iter_pages()
            while True:
                page = await to_async(next)(pages, None)
                if page is None:
                    return
                yield page

        return AsyncPager(_paginate(), lambda: sync_pager.last_response)

    def tag_version(
        self,
        organization_name: str,
        name: str,
        tag: str,
        *,
        revision: int,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[TagPackageVersionResponse]:  # type: ignore[override]
        return to_async(super().tag_version)(
            organization_name,
            name,
            tag,
            revision=revision,
            request_options=request_options,
        )

    def reserve_temporary_task(
        self,
        *,
        content_hash: str,
        idempotency_key: str,
        organization_id: Union[str, None] = SENTINEL,
        name: Union[str, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[ReserveTemporaryTaskResponse]:  # type: ignore[override]
        return to_async(super().reserve_temporary_task)(
            content_hash=content_hash,
            idempotency_key=idempotency_key,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "organization_id": organization_id,
                        "name": name,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

    def get_private_task_count(
        self,
        organization_name: str,
        name: str,
        *,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[int]:  # type: ignore[override]
        return to_async(super().get_private_task_count)(
            organization_name, name, request_options=request_options
        )

    def list_version_catalog(
        self,
        *,
        type: PackagesListVersionCatalogRequestType,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        organization_id: str = SENTINEL,
        include_yanked: PackagesListVersionCatalogRequestIncludeYanked = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> AsyncPager[PackageVersionSummary]:  # type: ignore[override]
        sync_pager = super().list_version_catalog(
            type=type,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "page_size": page_size,
                        "cursor": cursor,
                        "organization_id": organization_id,
                        "include_yanked": include_yanked,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

        async def _paginate():
            pages = sync_pager.iter_pages()
            while True:
                page = await to_async(next)(pages, None)
                if page is None:
                    return
                yield page

        return AsyncPager(_paginate(), lambda: sync_pager.last_response)

    def list_share_links(
        self,
        organization_name: str,
        name: str,
        *,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[PackagesListShareLinksResponse]:  # type: ignore[override]
        return to_async(super().list_share_links)(
            organization_name, name, request_options=request_options
        )

    def create_share_link(
        self,
        organization_name: str,
        name_: str,
        *,
        name: str,
        link_password: str,
        expires_in_days: Union[int, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[PackagesCreateShareLinkResponse]:  # type: ignore[override]
        return to_async(super().create_share_link)(
            organization_name,
            name_,
            name=name,
            link_password=link_password,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"expires_in_days": expires_in_days}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

    def get_share_link(
        self, link_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> Awaitable[PackagesGetShareLinkResponse]:  # type: ignore[override]
        return to_async(super().get_share_link)(
            link_id, request_options=request_options
        )

    def update_share_link(
        self,
        link_id: str,
        *,
        expires_at: Union[Any, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[PackagesUpdateShareLinkResponse]:  # type: ignore[override]
        return to_async(super().update_share_link)(
            link_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"expires_at": expires_at}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

    def revoke_share_link(
        self, link_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> Awaitable[PackagesRevokeShareLinkResponse]:  # type: ignore[override]
        return to_async(super().revoke_share_link)(
            link_id, request_options=request_options
        )

    def redeem_share_link(
        self,
        link_id: str,
        *,
        password: str = SENTINEL,
        organization_id: str = SENTINEL,
        session: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[PackagesRedeemShareLinkResponse]:  # type: ignore[override]
        return to_async(super().redeem_share_link)(
            link_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "password": password,
                        "organization_id": organization_id,
                        "session": session,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

    def get(
        self,
        organization_name: str,
        name: str,
        *,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[RegistryPackage]:  # type: ignore[override]
        return to_async(super().get)(
            organization_name, name, request_options=request_options
        )

    def get_permissions(
        self,
        organization_name: str,
        name: str,
        *,
        organization_id: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[PackageResourcePermissions]:  # type: ignore[override]
        return to_async(super().get_permissions)(
            organization_name,
            name,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"organization_id": organization_id}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

    def list_versions(
        self,
        organization_name: str,
        name: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        include_yanked: PackagesListVersionsRequestIncludeYanked = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> AsyncPager[RegistryPackageVersion]:  # type: ignore[override]
        sync_pager = super().list_versions(
            organization_name,
            name,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "page_size": page_size,
                        "cursor": cursor,
                        "include_yanked": include_yanked,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

        async def _paginate():
            pages = sync_pager.iter_pages()
            while True:
                page = await to_async(next)(pages, None)
                if page is None:
                    return
                yield page

        return AsyncPager(_paginate(), lambda: sync_pager.last_response)

    def download_archive(
        self,
        version_id: str,
        *,
        transfer_id: str = SENTINEL,
        dataset_version_id: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[StorageDownload]:  # type: ignore[override]
        return to_async(super().download_archive)(
            version_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "transfer_id": transfer_id,
                        "dataset_version_id": dataset_version_id,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

    def download_file(
        self,
        version_id: str,
        file: str,
        *,
        transfer_id: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[StorageDownload]:  # type: ignore[override]
        return to_async(super().download_file)(
            version_id,
            file,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"transfer_id": transfer_id}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )


class AsyncRawPackagesClient:
    """
    Async raw-response client for AsyncPackagesClient.
    """

    def __init__(self, client: AsyncPackagesClient):
        self._client = client
        self._client_wrapper = client._client_wrapper

    async def list_grants(
        self,
        organization_name: str,
        name: str,
        *,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[PackageGrants]:
        data = await AsyncPackagesClient.list_grants(
            self._client, organization_name, name, request_options=request_options
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def create_grant(
        self,
        organization_name: str,
        name: str,
        *,
        organization_id: str,
        expires_at: Union[Any, None] = SENTINEL,
        confirm_non_member_organization: bool = SENTINEL,
        dry_run: bool = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[PackageGrantResult]:
        data = await AsyncPackagesClient.create_grant(
            self._client,
            organization_name,
            name,
            organization_id=organization_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "expires_at": expires_at,
                        "confirm_non_member_organization": confirm_non_member_organization,
                        "dry_run": dry_run,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def update_grant(
        self,
        organization_name: str,
        name: str,
        grant_id: str,
        *,
        expires_at: Union[Any, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[PackageGrantResult]:
        data = await AsyncPackagesClient.update_grant(
            self._client,
            organization_name,
            name,
            grant_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"expires_at": expires_at}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def delete_grant(
        self,
        organization_name: str,
        name: str,
        grant_id: str,
        *,
        dry_run: PackagesDeleteGrantRequestDryRun = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[PackageGrantResult]:
        data = await AsyncPackagesClient.delete_grant(
            self._client,
            organization_name,
            name,
            grant_id,
            **dict[str, Any](
                {k: v for k, v in {"dry_run": dry_run}.items() if v is not SENTINEL}
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def set_visibility(
        self,
        organization_name: str,
        name: str,
        *,
        visibility: Union[PackagesSetVisibilityRequestVisibility, None] = SENTINEL,
        toggle: bool = SENTINEL,
        cascade: bool = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[SetPackageVisibilityResponse]:
        data = await AsyncPackagesClient.set_visibility(
            self._client,
            organization_name,
            name,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "visibility": visibility,
                        "toggle": toggle,
                        "cascade": cascade,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def update_organization_access(
        self,
        organization_name: str,
        name: str,
        target_organization_id: str,
        *,
        action: PackagesUpdateOrganizationAccessRequestAction,
        confirm_non_member_organization: bool = SENTINEL,
        dry_run: bool = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[UpdatePackageAccessResponse]:
        data = await AsyncPackagesClient.update_organization_access(
            self._client,
            organization_name,
            name,
            target_organization_id,
            action=action,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "confirm_non_member_organization": confirm_non_member_organization,
                        "dry_run": dry_run,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def get_access(
        self,
        organization_name: str,
        name: str,
        *,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[PackageAccess]:
        data = await AsyncPackagesClient.get_access(
            self._client, organization_name, name, request_options=request_options
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def get_version(
        self,
        organization_name: str,
        name: str,
        ref: str,
        *,
        include_private_task_count: PackagesGetVersionRequestIncludePrivateTaskCount = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[PackageVersionDetail]:
        data = await AsyncPackagesClient.get_version(
            self._client,
            organization_name,
            name,
            ref,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "include_private_task_count": include_private_task_count
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def unpublish_version(
        self,
        organization_name: str,
        name: str,
        ref: str,
        *,
        version_id: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[UnpublishedPackageVersion]:
        data = await AsyncPackagesClient.unpublish_version(
            self._client,
            organization_name,
            name,
            ref,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"version_id": version_id}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def get_version_manifest(
        self,
        organization_name: str,
        name: str,
        ref: str,
        *,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[PackageVersionManifest]:
        data = await AsyncPackagesClient.get_version_manifest(
            self._client, organization_name, name, ref, request_options=request_options
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def list_version_files(
        self,
        organization_name: str,
        name: str,
        ref: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[AsyncPager[RegistryVersionFile]]:
        data = AsyncPackagesClient.list_version_files(
            self._client,
            organization_name,
            name,
            ref,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"page_size": page_size, "cursor": cursor}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response_source=lambda: data.last_response)

    def list_tags(
        self,
        organization_name: str,
        name: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[AsyncPager[PackageTag]]:
        data = AsyncPackagesClient.list_tags(
            self._client,
            organization_name,
            name,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"page_size": page_size, "cursor": cursor}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response_source=lambda: data.last_response)

    async def tag_version(
        self,
        organization_name: str,
        name: str,
        tag: str,
        *,
        revision: int,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[TagPackageVersionResponse]:
        data = await AsyncPackagesClient.tag_version(
            self._client,
            organization_name,
            name,
            tag,
            revision=revision,
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def reserve_temporary_task(
        self,
        *,
        content_hash: str,
        idempotency_key: str,
        organization_id: Union[str, None] = SENTINEL,
        name: Union[str, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[ReserveTemporaryTaskResponse]:
        data = await AsyncPackagesClient.reserve_temporary_task(
            self._client,
            content_hash=content_hash,
            idempotency_key=idempotency_key,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "organization_id": organization_id,
                        "name": name,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def get_private_task_count(
        self,
        organization_name: str,
        name: str,
        *,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[int]:
        data = await AsyncPackagesClient.get_private_task_count(
            self._client, organization_name, name, request_options=request_options
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def list_version_catalog(
        self,
        *,
        type: PackagesListVersionCatalogRequestType,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        organization_id: str = SENTINEL,
        include_yanked: PackagesListVersionCatalogRequestIncludeYanked = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[AsyncPager[PackageVersionSummary]]:
        data = AsyncPackagesClient.list_version_catalog(
            self._client,
            type=type,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "page_size": page_size,
                        "cursor": cursor,
                        "organization_id": organization_id,
                        "include_yanked": include_yanked,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response_source=lambda: data.last_response)

    async def list_share_links(
        self,
        organization_name: str,
        name: str,
        *,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[PackagesListShareLinksResponse]:
        data = await AsyncPackagesClient.list_share_links(
            self._client, organization_name, name, request_options=request_options
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def create_share_link(
        self,
        organization_name: str,
        name_: str,
        *,
        name: str,
        link_password: str,
        expires_in_days: Union[int, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[PackagesCreateShareLinkResponse]:
        data = await AsyncPackagesClient.create_share_link(
            self._client,
            organization_name,
            name_,
            name=name,
            link_password=link_password,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"expires_in_days": expires_in_days}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def get_share_link(
        self, link_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> HttpResponse[PackagesGetShareLinkResponse]:
        data = await AsyncPackagesClient.get_share_link(
            self._client, link_id, request_options=request_options
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def update_share_link(
        self,
        link_id: str,
        *,
        expires_at: Union[Any, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[PackagesUpdateShareLinkResponse]:
        data = await AsyncPackagesClient.update_share_link(
            self._client,
            link_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"expires_at": expires_at}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def revoke_share_link(
        self, link_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> HttpResponse[PackagesRevokeShareLinkResponse]:
        data = await AsyncPackagesClient.revoke_share_link(
            self._client, link_id, request_options=request_options
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def redeem_share_link(
        self,
        link_id: str,
        *,
        password: str = SENTINEL,
        organization_id: str = SENTINEL,
        session: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[PackagesRedeemShareLinkResponse]:
        data = await AsyncPackagesClient.redeem_share_link(
            self._client,
            link_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "password": password,
                        "organization_id": organization_id,
                        "session": session,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def get(
        self,
        organization_name: str,
        name: str,
        *,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[RegistryPackage]:
        data = await AsyncPackagesClient.get(
            self._client, organization_name, name, request_options=request_options
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def get_permissions(
        self,
        organization_name: str,
        name: str,
        *,
        organization_id: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[PackageResourcePermissions]:
        data = await AsyncPackagesClient.get_permissions(
            self._client,
            organization_name,
            name,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"organization_id": organization_id}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def list_versions(
        self,
        organization_name: str,
        name: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        include_yanked: PackagesListVersionsRequestIncludeYanked = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[AsyncPager[RegistryPackageVersion]]:
        data = AsyncPackagesClient.list_versions(
            self._client,
            organization_name,
            name,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "page_size": page_size,
                        "cursor": cursor,
                        "include_yanked": include_yanked,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response_source=lambda: data.last_response)

    async def download_archive(
        self,
        version_id: str,
        *,
        transfer_id: str = SENTINEL,
        dataset_version_id: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[StorageDownload]:
        data = await AsyncPackagesClient.download_archive(
            self._client,
            version_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "transfer_id": transfer_id,
                        "dataset_version_id": dataset_version_id,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def download_file(
        self,
        version_id: str,
        file: str,
        *,
        transfer_id: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[StorageDownload]:
        data = await AsyncPackagesClient.download_file(
            self._client,
            version_id,
            file,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"transfer_id": transfer_id}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)
