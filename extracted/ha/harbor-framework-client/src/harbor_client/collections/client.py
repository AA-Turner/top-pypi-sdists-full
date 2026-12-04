from typing import Any, Optional, Generator, List, Union
from ..services.utils.validator import Validator
from ..services.utils.base_service import BaseService
from ..types.utils.sentinel import SENTINEL
from ..types.utils.cast_models import cast_models
from ..types.utils.base_model import construct_lenient
from ..types.collections_list_trials_bad_request_response import (
    CollectionsListTrialsBadRequestResponse_adapter,
)
from ..types.collections_list_outcomes_bad_request_response import (
    CollectionsListOutcomesBadRequestResponse_adapter,
)
from ..types.collections_list_manifest_entries_bad_request_response import (
    CollectionsListManifestEntriesBadRequestResponse_adapter,
)
from ..types.collections_list_following_bad_request_response import (
    CollectionsListFollowingBadRequestResponse_adapter,
)
from ..types.collections_list_bad_request_response import (
    CollectionsListBadRequestResponse_adapter,
)
from ..types import (
    BadGatewayEncoded,
    BadRequestEncoded,
    CollectionAccess,
    CollectionDetail,
    CollectionFollowingMember,
    CollectionFollowingMemberPage,
    CollectionManifestFile,
    CollectionManifestPage,
    CollectionOverview,
    CollectionPage,
    CollectionsGetOverviewRequestScoring,
    CollectionsGetSummaryRequestScoring,
    CollectionsListBadRequestResponse,
    CollectionsListFollowingBadRequestResponse,
    CollectionsListManifestEntriesBadRequestResponse,
    CollectionsListOutcomesBadRequestResponse,
    CollectionsListOutcomesRequestMetric,
    CollectionsListOutcomesResponse,
    CollectionsListOutcomesResponseItemsItem,
    CollectionsListRequestSortBy,
    CollectionsListRequestSortOrder,
    CollectionsListTrialsBadRequestResponse,
    CollectionsListTrialsRequestScoring,
    CollectionsListTrialsRequestSortBy,
    CollectionsListTrialsRequestSortOrder,
    CollectionsShareRequest,
    CollectionsShareRequestVisibility,
    CollectionSummary,
    CollectionsUnfollowRequest,
    CollectionsUpdateAccessRequest,
    CollectionsUpdateAccessRequestVisibility,
    CollectionsUpdateRequest,
    CollectionsUpdateTrialsRequest,
    CollectionsUpdateTrialsRequestAddItem,
    CollectionsUpdateTrialsRequestRemoveItem,
    CollectionTrialPage,
    CollectionTrialSummary,
    ConflictEncoded,
    CreateCollectionRequest,
    CreateCollectionRequestExcludeItem,
    CreateCollectionRequestIncludeItem,
    CreateCollectionRequestMembershipMode,
    ForbiddenEncoded,
    GatewayTimeoutEncoded,
    InternalServerErrorEncoded,
    NotFoundEncoded,
    RemoveCollectionFollowingResponse,
    ServiceUnavailableEncoded,
    TooManyRequestsEncoded,
    UnauthorizedEncoded,
    UpdateCollectionTrialsResponse,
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


class CollectionsClient(BaseService):
    """
    Fern-style resource client for CollectionsClient.
    Exposes this resource's endpoints and, when the resource has sub-resources, lazy
    accessors to its child clients (`client.<parent>.<child>.method(...)`).
    Inherits authentication, base-url and request handling from BaseService.
    """

    def __init__(self, *args, **kwargs):
        """Initialize the resource client, its child clients and method-level configs."""
        super().__init__(*args, **kwargs)
        self._raw_client = self.with_raw_response
        self._list_config: SdkConfig = {}
        self._create_config: SdkConfig = {}
        self._list_trials_config: SdkConfig = {}
        self._update_trials_config: SdkConfig = {}
        self._get_config: SdkConfig = {}
        self._update_config: SdkConfig = {}
        self._delete_config: SdkConfig = {}
        self._unfollow_config: SdkConfig = {}
        self._share_config: SdkConfig = {}
        self._get_access_config: SdkConfig = {}
        self._update_access_config: SdkConfig = {}
        self._list_following_config: SdkConfig = {}
        self._get_overview_config: SdkConfig = {}
        self._get_summary_config: SdkConfig = {}
        self._list_manifest_entries_config: SdkConfig = {}
        self._list_outcomes_config: SdkConfig = {}

    def set_list_config(self, config: SdkConfig):
        """
        Sets method-level configuration for list.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._list_config = config
        return self

    def set_create_config(self, config: SdkConfig):
        """
        Sets method-level configuration for create.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._create_config = config
        return self

    def set_list_trials_config(self, config: SdkConfig):
        """
        Sets method-level configuration for list_trials.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._list_trials_config = config
        return self

    def set_update_trials_config(self, config: SdkConfig):
        """
        Sets method-level configuration for update_trials.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._update_trials_config = config
        return self

    def set_get_config(self, config: SdkConfig):
        """
        Sets method-level configuration for get.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._get_config = config
        return self

    def set_update_config(self, config: SdkConfig):
        """
        Sets method-level configuration for update.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._update_config = config
        return self

    def set_delete_config(self, config: SdkConfig):
        """
        Sets method-level configuration for delete.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._delete_config = config
        return self

    def set_unfollow_config(self, config: SdkConfig):
        """
        Sets method-level configuration for unfollow.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._unfollow_config = config
        return self

    def set_share_config(self, config: SdkConfig):
        """
        Sets method-level configuration for share.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._share_config = config
        return self

    def set_get_access_config(self, config: SdkConfig):
        """
        Sets method-level configuration for get_access.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._get_access_config = config
        return self

    def set_update_access_config(self, config: SdkConfig):
        """
        Sets method-level configuration for update_access.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._update_access_config = config
        return self

    def set_list_following_config(self, config: SdkConfig):
        """
        Sets method-level configuration for list_following.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._list_following_config = config
        return self

    def set_get_overview_config(self, config: SdkConfig):
        """
        Sets method-level configuration for get_overview.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._get_overview_config = config
        return self

    def set_get_summary_config(self, config: SdkConfig):
        """
        Sets method-level configuration for get_summary.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._get_summary_config = config
        return self

    def set_list_manifest_entries_config(self, config: SdkConfig):
        """
        Sets method-level configuration for list_manifest_entries.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._list_manifest_entries_config = config
        return self

    def set_list_outcomes_config(self, config: SdkConfig):
        """
        Sets method-level configuration for list_outcomes.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._list_outcomes_config = config
        return self

    @property
    def with_raw_response(self) -> "RawCollectionsClient":
        """
        Returns a raw-response client whose methods mirror this resource but return
        ``HttpResponse[T]`` (parsed body plus the raw status code and headers) instead of
        the bare deserialized body.
        """
        return RawCollectionsClient(self)

    @cast_models
    def list(
        self,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        organization_id: str = SENTINEL,
        search: str = SENTINEL,
        sort_by: CollectionsListRequestSortBy = SENTINEL,
        sort_order: CollectionsListRequestSortOrder = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> SyncPager[CollectionDetail]:
        """list

        :param page_size: page_size, defaults to None
        :type page_size: str, optional
        :param cursor: cursor, defaults to None
        :type cursor: str, optional
        :param organization_id: organization_id, defaults to None
        :type organization_id: str, optional
        :param search: search, defaults to None
        :type search: str, optional
        :param sort_by: sort_by, defaults to None
        :type sort_by: CollectionsListRequestSortBy, optional
        :param sort_order: sort_order, defaults to None
        :type sort_order: CollectionsListRequestSortOrder, optional
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: SyncPager[CollectionDetail]
        """
        self = self._for_one_call()

        Validator(str).is_optional().validate(page_size, "page_size")
        Validator(str).is_optional().validate(cursor, "cursor")
        Validator(str).is_optional().validate(organization_id, "organization_id")
        Validator(str).is_optional().validate(search, "search")
        Validator(CollectionsListRequestSortBy).is_optional().validate(
            sort_by, "sort_by"
        )
        Validator(CollectionsListRequestSortOrder).is_optional().validate(
            sort_order, "sort_order"
        )

        resolved_config = self._get_resolved_config(self._list_config, request_options)

        def _paginate() -> Generator[List[CollectionDetail], None, None]:
            nonlocal cursor
            while True:
                serialized_request = (
                    Serializer(
                        f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/collections",
                        [self.get_access_token(resolved_config)],
                        resolved_config,
                    )
                    .add_header(
                        "Harbor-API-Version",
                        self._global_headers.get("Harbor-API-Version"),
                    )
                    .add_query("page_size", page_size)
                    .add_query("cursor", cursor)
                    .add_query("organization_id", organization_id)
                    .add_query("search", search)
                    .add_query("sort_by", sort_by)
                    .add_query("sort_order", sort_order)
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
                    CollectionPage.model_validate(response)
                    if should_validate_response(resolved_config)
                    else construct_lenient(CollectionPage, response)
                )
                current_page = parsed_response.items

                yield current_page

                next_cursor = parsed_response.next_cursor
                if not next_cursor:
                    break

                cursor = next_cursor

        return SyncPager(_paginate(), lambda: self._last_response)

    @cast_models
    def create(
        self,
        *,
        organization_id: str,
        name: str,
        description: str = SENTINEL,
        include: List[CreateCollectionRequestIncludeItem] = SENTINEL,
        exclude: List[CreateCollectionRequestExcludeItem] = SENTINEL,
        membership_mode: CreateCollectionRequestMembershipMode = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> CollectionDetail:
        """create

        :param request_body: The request body.
        :type request_body: CreateCollectionRequest
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: CollectionDetail
        """

        resolved_config = self._get_resolved_config(
            self._create_config, request_options
        )

        request_body = CreateCollectionRequest(
            organization_id=organization_id,
            name=name,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "description": description,
                        "include": include,
                        "exclude": exclude,
                        "membership_mode": membership_mode,
                    }.items()
                    if v is not SENTINEL
                }
            ),
        )
        Validator(CreateCollectionRequest).validate(request_body, "request_body")
        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/collections",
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
                CollectionDetail.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(CollectionDetail, response)
            )
        )

    @cast_models
    def list_trials(
        self,
        collection_id: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        search: str = SENTINEL,
        statuses: str = SENTINEL,
        sort_by: CollectionsListTrialsRequestSortBy = SENTINEL,
        sort_order: CollectionsListTrialsRequestSortOrder = SENTINEL,
        scoring: CollectionsListTrialsRequestScoring = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> SyncPager[CollectionTrialSummary]:
        """list_trials

        :param collection_id: collection_id
        :type collection_id: str
        :param page_size: page_size, defaults to None
        :type page_size: str, optional
        :param cursor: cursor, defaults to None
        :type cursor: str, optional
        :param search: search, defaults to None
        :type search: str, optional
        :param statuses: statuses, defaults to None
        :type statuses: str, optional
        :param sort_by: sort_by, defaults to None
        :type sort_by: CollectionsListTrialsRequestSortBy, optional
        :param sort_order: sort_order, defaults to None
        :type sort_order: CollectionsListTrialsRequestSortOrder, optional
        :param scoring: scoring, defaults to None
        :type scoring: CollectionsListTrialsRequestScoring, optional
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: SyncPager[CollectionTrialSummary]
        """
        self = self._for_one_call()

        Validator(str).validate(collection_id, "collection_id")
        Validator(str).is_optional().validate(page_size, "page_size")
        Validator(str).is_optional().validate(cursor, "cursor")
        Validator(str).is_optional().validate(search, "search")
        Validator(str).is_optional().validate(statuses, "statuses")
        Validator(CollectionsListTrialsRequestSortBy).is_optional().validate(
            sort_by, "sort_by"
        )
        Validator(CollectionsListTrialsRequestSortOrder).is_optional().validate(
            sort_order, "sort_order"
        )
        Validator(CollectionsListTrialsRequestScoring).is_optional().validate(
            scoring, "scoring"
        )

        resolved_config = self._get_resolved_config(
            self._list_trials_config, request_options
        )

        def _paginate() -> Generator[List[CollectionTrialSummary], None, None]:
            nonlocal cursor
            while True:
                serialized_request = (
                    Serializer(
                        f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/collections/{{collection_id}}/trials",
                        [self.get_access_token(resolved_config)],
                        resolved_config,
                    )
                    .add_header(
                        "Harbor-API-Version",
                        self._global_headers.get("Harbor-API-Version"),
                    )
                    .add_path("collection_id", collection_id)
                    .add_query("page_size", page_size)
                    .add_query("cursor", cursor)
                    .add_query("search", search)
                    .add_query("statuses", statuses)
                    .add_query("sort_by", sort_by)
                    .add_query("sort_order", sort_order)
                    .add_query("scoring", scoring)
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
                    CollectionTrialPage.model_validate(response)
                    if should_validate_response(resolved_config)
                    else construct_lenient(CollectionTrialPage, response)
                )
                current_page = parsed_response.items

                yield current_page

                next_cursor = parsed_response.next_cursor
                if not next_cursor:
                    break

                cursor = next_cursor

        return SyncPager(_paginate(), lambda: self._last_response)

    @cast_models
    def update_trials(
        self,
        collection_id: str,
        *,
        add: List[CollectionsUpdateTrialsRequestAddItem] = SENTINEL,
        remove: List[CollectionsUpdateTrialsRequestRemoveItem] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> UpdateCollectionTrialsResponse:
        """update_trials

        :param request_body: The request body.
        :type request_body: CollectionsUpdateTrialsRequest
        :param collection_id: collection_id
        :type collection_id: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: UpdateCollectionTrialsResponse
        """

        Validator(str).validate(collection_id, "collection_id")

        resolved_config = self._get_resolved_config(
            self._update_trials_config, request_options
        )

        request_body = CollectionsUpdateTrialsRequest(
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"add": add, "remove": remove}.items()
                    if v is not SENTINEL
                }
            )
        )
        Validator(CollectionsUpdateTrialsRequest).validate(request_body, "request_body")
        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/collections/{{collection_id}}/trials",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("collection_id", collection_id)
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
                UpdateCollectionTrialsResponse.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(UpdateCollectionTrialsResponse, response)
            )
        )

    @cast_models
    def get(
        self, collection_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> CollectionDetail:
        """get

        :param collection_id: collection_id
        :type collection_id: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: CollectionDetail
        """

        Validator(str).validate(collection_id, "collection_id")

        resolved_config = self._get_resolved_config(self._get_config, request_options)

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/collections/{{collection_id}}",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("collection_id", collection_id)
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
                CollectionDetail.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(CollectionDetail, response)
            )
        )

    @cast_models
    def update(
        self,
        collection_id: str,
        *,
        name: Union[str, None] = SENTINEL,
        description: Union[str, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> CollectionDetail:
        """update

        :param request_body: The request body.
        :type request_body: CollectionsUpdateRequest
        :param collection_id: collection_id
        :type collection_id: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: CollectionDetail
        """

        Validator(str).validate(collection_id, "collection_id")

        resolved_config = self._get_resolved_config(
            self._update_config, request_options
        )

        request_body = CollectionsUpdateRequest(
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"name": name, "description": description}.items()
                    if v is not SENTINEL
                }
            )
        )
        Validator(CollectionsUpdateRequest).validate(request_body, "request_body")
        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/collections/{{collection_id}}",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("collection_id", collection_id)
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
                CollectionDetail.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(CollectionDetail, response)
            )
        )

    @cast_models
    def delete(
        self, collection_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> Optional[Any]:
        """delete

        :param collection_id: collection_id
        :type collection_id: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: Any
        """

        Validator(str).validate(collection_id, "collection_id")

        resolved_config = self._get_resolved_config(
            self._delete_config, request_options
        )

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/collections/{{collection_id}}",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("collection_id", collection_id)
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
        return response

    @cast_models
    def unfollow(
        self,
        collection_id: str,
        *,
        member_ids: List[str],
        request_options: Optional[RequestOptions] = None,
    ) -> RemoveCollectionFollowingResponse:
        """unfollow

        :param request_body: The request body.
        :type request_body: CollectionsUnfollowRequest
        :param collection_id: collection_id
        :type collection_id: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: RemoveCollectionFollowingResponse
        """

        Validator(str).validate(collection_id, "collection_id")

        resolved_config = self._get_resolved_config(
            self._unfollow_config, request_options
        )

        request_body = CollectionsUnfollowRequest(member_ids=member_ids)
        Validator(CollectionsUnfollowRequest).validate(request_body, "request_body")
        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/collections/{{collection_id}}/following/remove",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("collection_id", collection_id)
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
                RemoveCollectionFollowingResponse.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(RemoveCollectionFollowingResponse, response)
            )
        )

    @cast_models
    def share(
        self,
        collection_id: str,
        *,
        visibility: CollectionsShareRequestVisibility,
        organization_ids: List[str] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> CollectionAccess:
        """share

        :param request_body: The request body.
        :type request_body: CollectionsShareRequest
        :param collection_id: collection_id
        :type collection_id: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: CollectionAccess
        """

        Validator(str).validate(collection_id, "collection_id")

        resolved_config = self._get_resolved_config(self._share_config, request_options)

        request_body = CollectionsShareRequest(
            visibility=visibility,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"organization_ids": organization_ids}.items()
                    if v is not SENTINEL
                }
            ),
        )
        Validator(CollectionsShareRequest).validate(request_body, "request_body")
        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/collections/{{collection_id}}/shares",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("collection_id", collection_id)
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
                CollectionAccess.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(CollectionAccess, response)
            )
        )

    @cast_models
    def get_access(
        self, collection_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> CollectionAccess:
        """get_access

        :param collection_id: collection_id
        :type collection_id: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: CollectionAccess
        """

        Validator(str).validate(collection_id, "collection_id")

        resolved_config = self._get_resolved_config(
            self._get_access_config, request_options
        )

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/collections/{{collection_id}}/access",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("collection_id", collection_id)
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
                CollectionAccess.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(CollectionAccess, response)
            )
        )

    @cast_models
    def update_access(
        self,
        collection_id: str,
        *,
        visibility: Union[CollectionsUpdateAccessRequestVisibility, None] = SENTINEL,
        add_organization_ids: Union[List[str], None] = SENTINEL,
        remove_organization_ids: Union[List[str], None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> CollectionAccess:
        """update_access

        :param request_body: The request body.
        :type request_body: CollectionsUpdateAccessRequest
        :param collection_id: collection_id
        :type collection_id: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: CollectionAccess
        """

        Validator(str).validate(collection_id, "collection_id")

        resolved_config = self._get_resolved_config(
            self._update_access_config, request_options
        )

        request_body = CollectionsUpdateAccessRequest(
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "visibility": visibility,
                        "add_organization_ids": add_organization_ids,
                        "remove_organization_ids": remove_organization_ids,
                    }.items()
                    if v is not SENTINEL
                }
            )
        )
        Validator(CollectionsUpdateAccessRequest).validate(request_body, "request_body")
        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/collections/{{collection_id}}/access",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("collection_id", collection_id)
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
                CollectionAccess.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(CollectionAccess, response)
            )
        )

    @cast_models
    def list_following(
        self,
        collection_id: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        search: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> SyncPager[CollectionFollowingMember]:
        """list_following

        :param collection_id: collection_id
        :type collection_id: str
        :param page_size: page_size, defaults to None
        :type page_size: str, optional
        :param cursor: cursor, defaults to None
        :type cursor: str, optional
        :param search: search, defaults to None
        :type search: str, optional
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: SyncPager[CollectionFollowingMember]
        """
        self = self._for_one_call()

        Validator(str).validate(collection_id, "collection_id")
        Validator(str).is_optional().validate(page_size, "page_size")
        Validator(str).is_optional().validate(cursor, "cursor")
        Validator(str).is_optional().validate(search, "search")

        resolved_config = self._get_resolved_config(
            self._list_following_config, request_options
        )

        def _paginate() -> Generator[List[CollectionFollowingMember], None, None]:
            nonlocal cursor
            while True:
                serialized_request = (
                    Serializer(
                        f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/collections/{{collection_id}}/following",
                        [self.get_access_token(resolved_config)],
                        resolved_config,
                    )
                    .add_header(
                        "Harbor-API-Version",
                        self._global_headers.get("Harbor-API-Version"),
                    )
                    .add_path("collection_id", collection_id)
                    .add_query("page_size", page_size)
                    .add_query("cursor", cursor)
                    .add_query("search", search)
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
                    CollectionFollowingMemberPage.model_validate(response)
                    if should_validate_response(resolved_config)
                    else construct_lenient(CollectionFollowingMemberPage, response)
                )
                current_page = parsed_response.items

                yield current_page

                next_cursor = parsed_response.next_cursor
                if not next_cursor:
                    break

                cursor = next_cursor

        return SyncPager(_paginate(), lambda: self._last_response)

    @cast_models
    def get_overview(
        self,
        collection_id: str,
        *,
        group_by: str = SENTINEL,
        scoring: CollectionsGetOverviewRequestScoring = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> CollectionOverview:
        """get_overview

        :param collection_id: collection_id
        :type collection_id: str
        :param group_by: group_by, defaults to None
        :type group_by: str, optional
        :param scoring: scoring, defaults to None
        :type scoring: CollectionsGetOverviewRequestScoring, optional
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: CollectionOverview
        """

        Validator(str).validate(collection_id, "collection_id")
        Validator(str).is_optional().validate(group_by, "group_by")
        Validator(CollectionsGetOverviewRequestScoring).is_optional().validate(
            scoring, "scoring"
        )

        resolved_config = self._get_resolved_config(
            self._get_overview_config, request_options
        )

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/collections/{{collection_id}}/overview",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("collection_id", collection_id)
            .add_query("group_by", group_by)
            .add_query("scoring", scoring)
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
                CollectionOverview.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(CollectionOverview, response)
            )
        )

    @cast_models
    def get_summary(
        self,
        collection_id: str,
        *,
        scoring: CollectionsGetSummaryRequestScoring = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> CollectionSummary:
        """get_summary

        :param collection_id: collection_id
        :type collection_id: str
        :param scoring: scoring, defaults to None
        :type scoring: CollectionsGetSummaryRequestScoring, optional
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: CollectionSummary
        """

        Validator(str).validate(collection_id, "collection_id")
        Validator(CollectionsGetSummaryRequestScoring).is_optional().validate(
            scoring, "scoring"
        )

        resolved_config = self._get_resolved_config(
            self._get_summary_config, request_options
        )

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/collections/{{collection_id}}/summary",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("collection_id", collection_id)
            .add_query("scoring", scoring)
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
                CollectionSummary.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(CollectionSummary, response)
            )
        )

    @cast_models
    def list_manifest_entries(
        self,
        collection_id: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> SyncPager[CollectionManifestFile]:
        """list_manifest_entries

        :param collection_id: collection_id
        :type collection_id: str
        :param page_size: page_size, defaults to None
        :type page_size: str, optional
        :param cursor: cursor, defaults to None
        :type cursor: str, optional
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: SyncPager[CollectionManifestFile]
        """
        self = self._for_one_call()

        Validator(str).validate(collection_id, "collection_id")
        Validator(str).is_optional().validate(page_size, "page_size")
        Validator(str).is_optional().validate(cursor, "cursor")

        resolved_config = self._get_resolved_config(
            self._list_manifest_entries_config, request_options
        )

        def _paginate() -> Generator[List[CollectionManifestFile], None, None]:
            nonlocal cursor
            while True:
                serialized_request = (
                    Serializer(
                        f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/collections/{{collection_id}}/manifest",
                        [self.get_access_token(resolved_config)],
                        resolved_config,
                    )
                    .add_header(
                        "Harbor-API-Version",
                        self._global_headers.get("Harbor-API-Version"),
                    )
                    .add_path("collection_id", collection_id)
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
                    CollectionManifestPage.model_validate(response)
                    if should_validate_response(resolved_config)
                    else construct_lenient(CollectionManifestPage, response)
                )
                current_page = parsed_response.items

                yield current_page

                next_cursor = parsed_response.next_cursor
                if not next_cursor:
                    break

                cursor = next_cursor

        return SyncPager(_paginate(), lambda: self._last_response)

    @cast_models
    def list_outcomes(
        self,
        collection_id: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        row_groups: str = SENTINEL,
        metric: CollectionsListOutcomesRequestMetric = SENTINEL,
        reward: str = SENTINEL,
        legend: str = SENTINEL,
        values: str = SENTINEL,
        min: str = SENTINEL,
        max: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> SyncPager[CollectionsListOutcomesResponseItemsItem]:
        """The Outcomes grid over a collection, with the same selection, cursor paging and response as jobs.listOutcomes. A numbered page is accepted on the HTTP request and cannot be combined with cursor; omit it when following next_cursor. Each logical trial contributes its newest member the caller can read (the summary's scoring=latest): attempt is 1 and n_attempts counts the caller's readable members of that trial. Fixed collections contribute their chosen attempts; live collections every eligible attempt of a followed trial. Members the caller cannot read contribute nothing; the collection summary reports how many are hidden. Not found when the collection is missing or not visible to the caller. The database read has an eight-second execution budget.

        :param collection_id: collection_id
        :type collection_id: str
        :param page_size: page_size, defaults to None
        :type page_size: str, optional
        :param cursor: cursor, defaults to None
        :type cursor: str, optional
        :param row_groups: row_groups, defaults to None
        :type row_groups: str, optional
        :param metric: metric, defaults to None
        :type metric: CollectionsListOutcomesRequestMetric, optional
        :param reward: reward, defaults to None
        :type reward: str, optional
        :param legend: legend, defaults to None
        :type legend: str, optional
        :param values: values, defaults to None
        :type values: str, optional
        :param min: min, defaults to None
        :type min: str, optional
        :param max: max, defaults to None
        :type max: str, optional
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: SyncPager[CollectionsListOutcomesResponseItemsItem]
        """
        self = self._for_one_call()

        Validator(str).validate(collection_id, "collection_id")
        Validator(str).is_optional().validate(page_size, "page_size")
        Validator(str).is_optional().validate(cursor, "cursor")
        Validator(str).is_optional().validate(row_groups, "row_groups")
        Validator(CollectionsListOutcomesRequestMetric).is_optional().validate(
            metric, "metric"
        )
        Validator(str).is_optional().validate(reward, "reward")
        Validator(str).is_optional().validate(legend, "legend")
        Validator(str).is_optional().validate(values, "values")
        Validator(str).is_optional().validate(min, "min")
        Validator(str).is_optional().validate(max, "max")

        resolved_config = self._get_resolved_config(
            self._list_outcomes_config, request_options
        )

        def _paginate() -> Generator[
            List[CollectionsListOutcomesResponseItemsItem], None, None
        ]:
            nonlocal cursor
            while True:
                serialized_request = (
                    Serializer(
                        f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/collections/{{collection_id}}/outcomes",
                        [self.get_access_token(resolved_config)],
                        resolved_config,
                    )
                    .add_header(
                        "Harbor-API-Version",
                        self._global_headers.get("Harbor-API-Version"),
                    )
                    .add_path("collection_id", collection_id)
                    .add_query("page_size", page_size)
                    .add_query("cursor", cursor)
                    .add_query("row_groups", row_groups)
                    .add_query("metric", metric)
                    .add_query("reward", reward)
                    .add_query("legend", legend)
                    .add_query("values", values)
                    .add_query("min", min)
                    .add_query("max", max)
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
                    CollectionsListOutcomesResponse.model_validate(response)
                    if should_validate_response(resolved_config)
                    else construct_lenient(CollectionsListOutcomesResponse, response)
                )
                current_page = parsed_response.items

                yield current_page

                next_cursor = parsed_response.next_cursor
                if not next_cursor:
                    break

                cursor = next_cursor

        return SyncPager(_paginate(), lambda: self._last_response)


class RawCollectionsClient:
    """
    Raw-response client for CollectionsClient.

    Each method delegates to the matching :class:`CollectionsClient` method and wraps the result in
    an ``HttpResponse[T]`` so callers can read ``.data`` alongside ``.status_code`` and
    ``.headers``.
    """

    def __init__(self, client: CollectionsClient):
        self._client = client
        self._client_wrapper = client._client_wrapper

    def list(
        self,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        organization_id: str = SENTINEL,
        search: str = SENTINEL,
        sort_by: CollectionsListRequestSortBy = SENTINEL,
        sort_order: CollectionsListRequestSortOrder = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[SyncPager[CollectionDetail]]:
        data = CollectionsClient.list(
            self._client,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "page_size": page_size,
                        "cursor": cursor,
                        "organization_id": organization_id,
                        "search": search,
                        "sort_by": sort_by,
                        "sort_order": sort_order,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response_source=lambda: data.last_response)

    def create(
        self,
        *,
        organization_id: str,
        name: str,
        description: str = SENTINEL,
        include: List[CreateCollectionRequestIncludeItem] = SENTINEL,
        exclude: List[CreateCollectionRequestExcludeItem] = SENTINEL,
        membership_mode: CreateCollectionRequestMembershipMode = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[CollectionDetail]:
        data = CollectionsClient.create(
            self._client,
            organization_id=organization_id,
            name=name,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "description": description,
                        "include": include,
                        "exclude": exclude,
                        "membership_mode": membership_mode,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def list_trials(
        self,
        collection_id: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        search: str = SENTINEL,
        statuses: str = SENTINEL,
        sort_by: CollectionsListTrialsRequestSortBy = SENTINEL,
        sort_order: CollectionsListTrialsRequestSortOrder = SENTINEL,
        scoring: CollectionsListTrialsRequestScoring = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[SyncPager[CollectionTrialSummary]]:
        data = CollectionsClient.list_trials(
            self._client,
            collection_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "page_size": page_size,
                        "cursor": cursor,
                        "search": search,
                        "statuses": statuses,
                        "sort_by": sort_by,
                        "sort_order": sort_order,
                        "scoring": scoring,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response_source=lambda: data.last_response)

    def update_trials(
        self,
        collection_id: str,
        *,
        add: List[CollectionsUpdateTrialsRequestAddItem] = SENTINEL,
        remove: List[CollectionsUpdateTrialsRequestRemoveItem] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[UpdateCollectionTrialsResponse]:
        data = CollectionsClient.update_trials(
            self._client,
            collection_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"add": add, "remove": remove}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def get(
        self, collection_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> HttpResponse[CollectionDetail]:
        data = CollectionsClient.get(
            self._client, collection_id, request_options=request_options
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def update(
        self,
        collection_id: str,
        *,
        name: Union[str, None] = SENTINEL,
        description: Union[str, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[CollectionDetail]:
        data = CollectionsClient.update(
            self._client,
            collection_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"name": name, "description": description}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def delete(
        self, collection_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> HttpResponse[Optional[Any]]:
        data = CollectionsClient.delete(
            self._client, collection_id, request_options=request_options
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def unfollow(
        self,
        collection_id: str,
        *,
        member_ids: List[str],
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[RemoveCollectionFollowingResponse]:
        data = CollectionsClient.unfollow(
            self._client,
            collection_id,
            member_ids=member_ids,
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def share(
        self,
        collection_id: str,
        *,
        visibility: CollectionsShareRequestVisibility,
        organization_ids: List[str] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[CollectionAccess]:
        data = CollectionsClient.share(
            self._client,
            collection_id,
            visibility=visibility,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"organization_ids": organization_ids}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def get_access(
        self, collection_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> HttpResponse[CollectionAccess]:
        data = CollectionsClient.get_access(
            self._client, collection_id, request_options=request_options
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def update_access(
        self,
        collection_id: str,
        *,
        visibility: Union[CollectionsUpdateAccessRequestVisibility, None] = SENTINEL,
        add_organization_ids: Union[List[str], None] = SENTINEL,
        remove_organization_ids: Union[List[str], None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[CollectionAccess]:
        data = CollectionsClient.update_access(
            self._client,
            collection_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "visibility": visibility,
                        "add_organization_ids": add_organization_ids,
                        "remove_organization_ids": remove_organization_ids,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def list_following(
        self,
        collection_id: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        search: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[SyncPager[CollectionFollowingMember]]:
        data = CollectionsClient.list_following(
            self._client,
            collection_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "page_size": page_size,
                        "cursor": cursor,
                        "search": search,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response_source=lambda: data.last_response)

    def get_overview(
        self,
        collection_id: str,
        *,
        group_by: str = SENTINEL,
        scoring: CollectionsGetOverviewRequestScoring = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[CollectionOverview]:
        data = CollectionsClient.get_overview(
            self._client,
            collection_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"group_by": group_by, "scoring": scoring}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def get_summary(
        self,
        collection_id: str,
        *,
        scoring: CollectionsGetSummaryRequestScoring = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[CollectionSummary]:
        data = CollectionsClient.get_summary(
            self._client,
            collection_id,
            **dict[str, Any](
                {k: v for k, v in {"scoring": scoring}.items() if v is not SENTINEL}
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def list_manifest_entries(
        self,
        collection_id: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[SyncPager[CollectionManifestFile]]:
        data = CollectionsClient.list_manifest_entries(
            self._client,
            collection_id,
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

    def list_outcomes(
        self,
        collection_id: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        row_groups: str = SENTINEL,
        metric: CollectionsListOutcomesRequestMetric = SENTINEL,
        reward: str = SENTINEL,
        legend: str = SENTINEL,
        values: str = SENTINEL,
        min: str = SENTINEL,
        max: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[SyncPager[CollectionsListOutcomesResponseItemsItem]]:
        data = CollectionsClient.list_outcomes(
            self._client,
            collection_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "page_size": page_size,
                        "cursor": cursor,
                        "row_groups": row_groups,
                        "metric": metric,
                        "reward": reward,
                        "legend": legend,
                        "values": values,
                        "min": min,
                        "max": max,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response_source=lambda: data.last_response)


class AsyncCollectionsClient(CollectionsClient):
    """
    Async wrapper for CollectionsClient. Mirrors the sync client's endpoints (awaitable) and, for a
    resource with sub-resources, its lazy child accessors (returning the async child clients).
    """

    @property
    def with_raw_response(self) -> "AsyncRawCollectionsClient":  # type: ignore[override]
        """
        Returns an async raw-response client whose methods mirror this resource but return
        ``HttpResponse[T]`` (parsed body plus the raw status code and headers).
        """
        return AsyncRawCollectionsClient(self)

    def list(
        self,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        organization_id: str = SENTINEL,
        search: str = SENTINEL,
        sort_by: CollectionsListRequestSortBy = SENTINEL,
        sort_order: CollectionsListRequestSortOrder = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> AsyncPager[CollectionDetail]:  # type: ignore[override]
        sync_pager = super().list(
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "page_size": page_size,
                        "cursor": cursor,
                        "organization_id": organization_id,
                        "search": search,
                        "sort_by": sort_by,
                        "sort_order": sort_order,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

        async def _paginate():
            pages = iter(sync_pager.iter_pages())
            while True:
                page = await to_async(next)(pages, None)
                if page is None:
                    break
                yield page

        return AsyncPager(_paginate(), lambda: sync_pager.last_response)

    def create(
        self,
        *,
        organization_id: str,
        name: str,
        description: str = SENTINEL,
        include: List[CreateCollectionRequestIncludeItem] = SENTINEL,
        exclude: List[CreateCollectionRequestExcludeItem] = SENTINEL,
        membership_mode: CreateCollectionRequestMembershipMode = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[CollectionDetail]:  # type: ignore[override]
        return to_async(super().create)(
            organization_id=organization_id,
            name=name,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "description": description,
                        "include": include,
                        "exclude": exclude,
                        "membership_mode": membership_mode,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

    def list_trials(
        self,
        collection_id: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        search: str = SENTINEL,
        statuses: str = SENTINEL,
        sort_by: CollectionsListTrialsRequestSortBy = SENTINEL,
        sort_order: CollectionsListTrialsRequestSortOrder = SENTINEL,
        scoring: CollectionsListTrialsRequestScoring = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> AsyncPager[CollectionTrialSummary]:  # type: ignore[override]
        sync_pager = super().list_trials(
            collection_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "page_size": page_size,
                        "cursor": cursor,
                        "search": search,
                        "statuses": statuses,
                        "sort_by": sort_by,
                        "sort_order": sort_order,
                        "scoring": scoring,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

        async def _paginate():
            pages = iter(sync_pager.iter_pages())
            while True:
                page = await to_async(next)(pages, None)
                if page is None:
                    break
                yield page

        return AsyncPager(_paginate(), lambda: sync_pager.last_response)

    def update_trials(
        self,
        collection_id: str,
        *,
        add: List[CollectionsUpdateTrialsRequestAddItem] = SENTINEL,
        remove: List[CollectionsUpdateTrialsRequestRemoveItem] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[UpdateCollectionTrialsResponse]:  # type: ignore[override]
        return to_async(super().update_trials)(
            collection_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"add": add, "remove": remove}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

    def get(
        self, collection_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> Awaitable[CollectionDetail]:  # type: ignore[override]
        return to_async(super().get)(collection_id, request_options=request_options)

    def update(
        self,
        collection_id: str,
        *,
        name: Union[str, None] = SENTINEL,
        description: Union[str, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[CollectionDetail]:  # type: ignore[override]
        return to_async(super().update)(
            collection_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"name": name, "description": description}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

    def delete(
        self, collection_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> Awaitable[Optional[Any]]:  # type: ignore[override]
        return to_async(super().delete)(collection_id, request_options=request_options)

    def unfollow(
        self,
        collection_id: str,
        *,
        member_ids: List[str],
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[RemoveCollectionFollowingResponse]:  # type: ignore[override]
        return to_async(super().unfollow)(
            collection_id, member_ids=member_ids, request_options=request_options
        )

    def share(
        self,
        collection_id: str,
        *,
        visibility: CollectionsShareRequestVisibility,
        organization_ids: List[str] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[CollectionAccess]:  # type: ignore[override]
        return to_async(super().share)(
            collection_id,
            visibility=visibility,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"organization_ids": organization_ids}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

    def get_access(
        self, collection_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> Awaitable[CollectionAccess]:  # type: ignore[override]
        return to_async(super().get_access)(
            collection_id, request_options=request_options
        )

    def update_access(
        self,
        collection_id: str,
        *,
        visibility: Union[CollectionsUpdateAccessRequestVisibility, None] = SENTINEL,
        add_organization_ids: Union[List[str], None] = SENTINEL,
        remove_organization_ids: Union[List[str], None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[CollectionAccess]:  # type: ignore[override]
        return to_async(super().update_access)(
            collection_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "visibility": visibility,
                        "add_organization_ids": add_organization_ids,
                        "remove_organization_ids": remove_organization_ids,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

    def list_following(
        self,
        collection_id: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        search: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> AsyncPager[CollectionFollowingMember]:  # type: ignore[override]
        sync_pager = super().list_following(
            collection_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "page_size": page_size,
                        "cursor": cursor,
                        "search": search,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

        async def _paginate():
            pages = iter(sync_pager.iter_pages())
            while True:
                page = await to_async(next)(pages, None)
                if page is None:
                    break
                yield page

        return AsyncPager(_paginate(), lambda: sync_pager.last_response)

    def get_overview(
        self,
        collection_id: str,
        *,
        group_by: str = SENTINEL,
        scoring: CollectionsGetOverviewRequestScoring = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[CollectionOverview]:  # type: ignore[override]
        return to_async(super().get_overview)(
            collection_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"group_by": group_by, "scoring": scoring}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

    def get_summary(
        self,
        collection_id: str,
        *,
        scoring: CollectionsGetSummaryRequestScoring = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[CollectionSummary]:  # type: ignore[override]
        return to_async(super().get_summary)(
            collection_id,
            **dict[str, Any](
                {k: v for k, v in {"scoring": scoring}.items() if v is not SENTINEL}
            ),
            request_options=request_options,
        )

    def list_manifest_entries(
        self,
        collection_id: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> AsyncPager[CollectionManifestFile]:  # type: ignore[override]
        sync_pager = super().list_manifest_entries(
            collection_id,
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
            pages = iter(sync_pager.iter_pages())
            while True:
                page = await to_async(next)(pages, None)
                if page is None:
                    break
                yield page

        return AsyncPager(_paginate(), lambda: sync_pager.last_response)

    def list_outcomes(
        self,
        collection_id: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        row_groups: str = SENTINEL,
        metric: CollectionsListOutcomesRequestMetric = SENTINEL,
        reward: str = SENTINEL,
        legend: str = SENTINEL,
        values: str = SENTINEL,
        min: str = SENTINEL,
        max: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> AsyncPager[CollectionsListOutcomesResponseItemsItem]:  # type: ignore[override]
        sync_pager = super().list_outcomes(
            collection_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "page_size": page_size,
                        "cursor": cursor,
                        "row_groups": row_groups,
                        "metric": metric,
                        "reward": reward,
                        "legend": legend,
                        "values": values,
                        "min": min,
                        "max": max,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

        async def _paginate():
            pages = iter(sync_pager.iter_pages())
            while True:
                page = await to_async(next)(pages, None)
                if page is None:
                    break
                yield page

        return AsyncPager(_paginate(), lambda: sync_pager.last_response)


class AsyncRawCollectionsClient:
    """
    Async raw-response client for AsyncCollectionsClient.
    """

    def __init__(self, client: AsyncCollectionsClient):
        self._client = client
        self._client_wrapper = client._client_wrapper

    def list(
        self,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        organization_id: str = SENTINEL,
        search: str = SENTINEL,
        sort_by: CollectionsListRequestSortBy = SENTINEL,
        sort_order: CollectionsListRequestSortOrder = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[AsyncPager[CollectionDetail]]:
        data = AsyncCollectionsClient.list(
            self._client,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "page_size": page_size,
                        "cursor": cursor,
                        "organization_id": organization_id,
                        "search": search,
                        "sort_by": sort_by,
                        "sort_order": sort_order,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response_source=lambda: data.last_response)

    async def create(
        self,
        *,
        organization_id: str,
        name: str,
        description: str = SENTINEL,
        include: List[CreateCollectionRequestIncludeItem] = SENTINEL,
        exclude: List[CreateCollectionRequestExcludeItem] = SENTINEL,
        membership_mode: CreateCollectionRequestMembershipMode = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[CollectionDetail]:
        data = await AsyncCollectionsClient.create(
            self._client,
            organization_id=organization_id,
            name=name,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "description": description,
                        "include": include,
                        "exclude": exclude,
                        "membership_mode": membership_mode,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def list_trials(
        self,
        collection_id: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        search: str = SENTINEL,
        statuses: str = SENTINEL,
        sort_by: CollectionsListTrialsRequestSortBy = SENTINEL,
        sort_order: CollectionsListTrialsRequestSortOrder = SENTINEL,
        scoring: CollectionsListTrialsRequestScoring = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[AsyncPager[CollectionTrialSummary]]:
        data = AsyncCollectionsClient.list_trials(
            self._client,
            collection_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "page_size": page_size,
                        "cursor": cursor,
                        "search": search,
                        "statuses": statuses,
                        "sort_by": sort_by,
                        "sort_order": sort_order,
                        "scoring": scoring,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response_source=lambda: data.last_response)

    async def update_trials(
        self,
        collection_id: str,
        *,
        add: List[CollectionsUpdateTrialsRequestAddItem] = SENTINEL,
        remove: List[CollectionsUpdateTrialsRequestRemoveItem] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[UpdateCollectionTrialsResponse]:
        data = await AsyncCollectionsClient.update_trials(
            self._client,
            collection_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"add": add, "remove": remove}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def get(
        self, collection_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> HttpResponse[CollectionDetail]:
        data = await AsyncCollectionsClient.get(
            self._client, collection_id, request_options=request_options
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def update(
        self,
        collection_id: str,
        *,
        name: Union[str, None] = SENTINEL,
        description: Union[str, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[CollectionDetail]:
        data = await AsyncCollectionsClient.update(
            self._client,
            collection_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"name": name, "description": description}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def delete(
        self, collection_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> HttpResponse[Optional[Any]]:
        data = await AsyncCollectionsClient.delete(
            self._client, collection_id, request_options=request_options
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def unfollow(
        self,
        collection_id: str,
        *,
        member_ids: List[str],
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[RemoveCollectionFollowingResponse]:
        data = await AsyncCollectionsClient.unfollow(
            self._client,
            collection_id,
            member_ids=member_ids,
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def share(
        self,
        collection_id: str,
        *,
        visibility: CollectionsShareRequestVisibility,
        organization_ids: List[str] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[CollectionAccess]:
        data = await AsyncCollectionsClient.share(
            self._client,
            collection_id,
            visibility=visibility,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"organization_ids": organization_ids}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def get_access(
        self, collection_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> HttpResponse[CollectionAccess]:
        data = await AsyncCollectionsClient.get_access(
            self._client, collection_id, request_options=request_options
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def update_access(
        self,
        collection_id: str,
        *,
        visibility: Union[CollectionsUpdateAccessRequestVisibility, None] = SENTINEL,
        add_organization_ids: Union[List[str], None] = SENTINEL,
        remove_organization_ids: Union[List[str], None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[CollectionAccess]:
        data = await AsyncCollectionsClient.update_access(
            self._client,
            collection_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "visibility": visibility,
                        "add_organization_ids": add_organization_ids,
                        "remove_organization_ids": remove_organization_ids,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def list_following(
        self,
        collection_id: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        search: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[AsyncPager[CollectionFollowingMember]]:
        data = AsyncCollectionsClient.list_following(
            self._client,
            collection_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "page_size": page_size,
                        "cursor": cursor,
                        "search": search,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response_source=lambda: data.last_response)

    async def get_overview(
        self,
        collection_id: str,
        *,
        group_by: str = SENTINEL,
        scoring: CollectionsGetOverviewRequestScoring = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[CollectionOverview]:
        data = await AsyncCollectionsClient.get_overview(
            self._client,
            collection_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"group_by": group_by, "scoring": scoring}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def get_summary(
        self,
        collection_id: str,
        *,
        scoring: CollectionsGetSummaryRequestScoring = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[CollectionSummary]:
        data = await AsyncCollectionsClient.get_summary(
            self._client,
            collection_id,
            **dict[str, Any](
                {k: v for k, v in {"scoring": scoring}.items() if v is not SENTINEL}
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def list_manifest_entries(
        self,
        collection_id: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[AsyncPager[CollectionManifestFile]]:
        data = AsyncCollectionsClient.list_manifest_entries(
            self._client,
            collection_id,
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

    def list_outcomes(
        self,
        collection_id: str,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        row_groups: str = SENTINEL,
        metric: CollectionsListOutcomesRequestMetric = SENTINEL,
        reward: str = SENTINEL,
        legend: str = SENTINEL,
        values: str = SENTINEL,
        min: str = SENTINEL,
        max: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[AsyncPager[CollectionsListOutcomesResponseItemsItem]]:
        data = AsyncCollectionsClient.list_outcomes(
            self._client,
            collection_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "page_size": page_size,
                        "cursor": cursor,
                        "row_groups": row_groups,
                        "metric": metric,
                        "reward": reward,
                        "legend": legend,
                        "values": values,
                        "min": min,
                        "max": max,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response_source=lambda: data.last_response)
