from typing import Any, Optional, Generator, List, Union
from ..services.utils.validator import Validator
from ..services.utils.base_service import BaseService
from ..types.utils.sentinel import SENTINEL
from ..types.utils.cast_models import cast_models
from ..types.utils.base_model import construct_lenient
from ..types.rollouts_list_bad_request_response import (
    RolloutsListBadRequestResponse_adapter,
)
from ..types import (
    BadGatewayEncoded,
    BadRequestEncoded,
    CancelTrialRequest,
    ConflictEncoded,
    ForbiddenEncoded,
    GatewayTimeoutEncoded,
    GoneEncoded,
    InternalServerErrorEncoded,
    NotFoundEncoded,
    RetryRolloutResponse,
    RolloutResponse,
    RolloutsGetFiltersRequestAttempts,
    RolloutsGetFiltersRequestFailedOnly,
    RolloutsGetFiltersRequestField,
    RolloutsGetFiltersRequestOutcome,
    RolloutsGetFiltersRequestRetried,
    RolloutsGetFiltersRequestTerminal,
    RolloutsGetOptionsRequestAttempts,
    RolloutsGetOptionsRequestFailedOnly,
    RolloutsGetOptionsRequestOutcome,
    RolloutsGetOptionsRequestRetried,
    RolloutsGetOptionsRequestTerminal,
    RolloutsListBadRequestResponse,
    RolloutsListRequestAttempts,
    RolloutsListRequestFailedOnly,
    RolloutsListRequestOutcome,
    RolloutsListRequestRetried,
    RolloutsListRequestSort,
    RolloutsListRequestTerminal,
    RunState,
    ServiceUnavailableEncoded,
    TooManyRequestsEncoded,
    TrialFilterValuesResponse,
    TrialOptionsResponse,
    TrialPage,
    TrialSummary,
    UnauthorizedEncoded,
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


class RolloutsClient(BaseService):
    """
    Fern-style resource client for RolloutsClient.
    Exposes this resource's endpoints and, when the resource has sub-resources, lazy
    accessors to its child clients (`client.<parent>.<child>.method(...)`).
    Inherits authentication, base-url and request handling from BaseService.
    """

    def __init__(self, *args, **kwargs):
        """Initialize the resource client, its child clients and method-level configs."""
        super().__init__(*args, **kwargs)
        self._raw_client = self.with_raw_response
        self._get_config: SdkConfig = {}
        self._list_config: SdkConfig = {}
        self._get_filters_config: SdkConfig = {}
        self._get_options_config: SdkConfig = {}
        self._pause_config: SdkConfig = {}
        self._resume_config: SdkConfig = {}
        self._cancel_config: SdkConfig = {}
        self._retry_config: SdkConfig = {}

    def set_get_config(self, config: SdkConfig):
        """
        Sets method-level configuration for get.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._get_config = config
        return self

    def set_list_config(self, config: SdkConfig):
        """
        Sets method-level configuration for list.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._list_config = config
        return self

    def set_get_filters_config(self, config: SdkConfig):
        """
        Sets method-level configuration for get_filters.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._get_filters_config = config
        return self

    def set_get_options_config(self, config: SdkConfig):
        """
        Sets method-level configuration for get_options.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._get_options_config = config
        return self

    def set_pause_config(self, config: SdkConfig):
        """
        Sets method-level configuration for pause.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._pause_config = config
        return self

    def set_resume_config(self, config: SdkConfig):
        """
        Sets method-level configuration for resume.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._resume_config = config
        return self

    def set_cancel_config(self, config: SdkConfig):
        """
        Sets method-level configuration for cancel.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._cancel_config = config
        return self

    def set_retry_config(self, config: SdkConfig):
        """
        Sets method-level configuration for retry.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._retry_config = config
        return self

    @property
    def with_raw_response(self) -> "RawRolloutsClient":
        """
        Returns a raw-response client whose methods mirror this resource but return
        ``HttpResponse[T]`` (parsed body plus the raw status code and headers) instead of
        the bare deserialized body.
        """
        return RawRolloutsClient(self)

    @cast_models
    def get(
        self, rollout_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> RolloutResponse:
        """get

        :param rollout_id: rollout_id
        :type rollout_id: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: RolloutResponse
        """

        Validator(str).validate(rollout_id, "rollout_id")

        resolved_config = self._get_resolved_config(self._get_config, request_options)

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/rollouts/{{rollout_id}}",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("rollout_id", rollout_id)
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
                RolloutResponse.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(RolloutResponse, response)
            )
        )

    @cast_models
    def list(
        self,
        *,
        task: List[str] = SENTINEL,
        state: List[RunState] = SENTINEL,
        outcome: RolloutsListRequestOutcome = SENTINEL,
        option: List[str] = SENTINEL,
        retried: RolloutsListRequestRetried = SENTINEL,
        attempts: RolloutsListRequestAttempts = SENTINEL,
        error_type: List[str] = SENTINEL,
        failed_only: RolloutsListRequestFailedOnly = SENTINEL,
        terminal: RolloutsListRequestTerminal = SENTINEL,
        name: str = SENTINEL,
        q: str = SENTINEL,
        agent_name: List[str] = SENTINEL,
        agent_version: List[str] = SENTINEL,
        model_name: List[str] = SENTINEL,
        model_provider: List[str] = SENTINEL,
        reasoning_effort: List[str] = SENTINEL,
        source: List[str] = SENTINEL,
        created_after: str = SENTINEL,
        created_before: str = SENTINEL,
        job_id: str = SENTINEL,
        job_ids: List[str] = SENTINEL,
        collection_ids: List[str] = SENTINEL,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        sort: RolloutsListRequestSort = SENTINEL,
        reward_key: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> SyncPager[TrialSummary]:
        """list

        :param task: task, defaults to None
        :type task: List[str], optional
        :param state: state, defaults to None
        :type state: List[RunState], optional
        :param outcome: outcome, defaults to None
        :type outcome: RolloutsListRequestOutcome, optional
        :param option: option, defaults to None
        :type option: List[str], optional
        :param retried: retried, defaults to None
        :type retried: RolloutsListRequestRetried, optional
        :param attempts: attempts, defaults to None
        :type attempts: RolloutsListRequestAttempts, optional
        :param error_type: error_type, defaults to None
        :type error_type: List[str], optional
        :param failed_only: failed_only, defaults to None
        :type failed_only: RolloutsListRequestFailedOnly, optional
        :param terminal: terminal, defaults to None
        :type terminal: RolloutsListRequestTerminal, optional
        :param name: name, defaults to None
        :type name: str, optional
        :param q: q, defaults to None
        :type q: str, optional
        :param agent_name: agent_name, defaults to None
        :type agent_name: List[str], optional
        :param agent_version: agent_version, defaults to None
        :type agent_version: List[str], optional
        :param model_name: model_name, defaults to None
        :type model_name: List[str], optional
        :param model_provider: model_provider, defaults to None
        :type model_provider: List[str], optional
        :param reasoning_effort: reasoning_effort, defaults to None
        :type reasoning_effort: List[str], optional
        :param source: source, defaults to None
        :type source: List[str], optional
        :param created_after: created_after, defaults to None
        :type created_after: str, optional
        :param created_before: created_before, defaults to None
        :type created_before: str, optional
        :param job_id: job_id, defaults to None
        :type job_id: str, optional
        :param job_ids: job_ids, defaults to None
        :type job_ids: List[str], optional
        :param collection_ids: collection_ids, defaults to None
        :type collection_ids: List[str], optional
        :param page_size: page_size, defaults to None
        :type page_size: str, optional
        :param cursor: cursor, defaults to None
        :type cursor: str, optional
        :param sort: sort, defaults to None
        :type sort: RolloutsListRequestSort, optional
        :param reward_key: reward_key, defaults to None
        :type reward_key: str, optional
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: SyncPager[TrialSummary]
        """
        self = self._for_one_call()

        Validator(str).is_array().is_optional().validate(task, "task")
        Validator(RunState).is_array().is_optional().validate(state, "state")
        Validator(RolloutsListRequestOutcome).is_optional().validate(outcome, "outcome")
        Validator(str).is_array().is_optional().validate(option, "option")
        Validator(RolloutsListRequestRetried).is_optional().validate(retried, "retried")
        Validator(RolloutsListRequestAttempts).is_optional().validate(
            attempts, "attempts"
        )
        Validator(str).is_array().is_optional().validate(error_type, "error_type")
        Validator(RolloutsListRequestFailedOnly).is_optional().validate(
            failed_only, "failed_only"
        )
        Validator(RolloutsListRequestTerminal).is_optional().validate(
            terminal, "terminal"
        )
        Validator(str).is_optional().validate(name, "name")
        Validator(str).is_optional().validate(q, "q")
        Validator(str).is_array().is_optional().validate(agent_name, "agent_name")
        Validator(str).is_array().is_optional().validate(agent_version, "agent_version")
        Validator(str).is_array().is_optional().validate(model_name, "model_name")
        Validator(str).is_array().is_optional().validate(
            model_provider, "model_provider"
        )
        Validator(str).is_array().is_optional().validate(
            reasoning_effort, "reasoning_effort"
        )
        Validator(str).is_array().is_optional().validate(source, "source")
        Validator(str).is_optional().validate(created_after, "created_after")
        Validator(str).is_optional().validate(created_before, "created_before")
        Validator(str).is_optional().validate(job_id, "job_id")
        Validator(str).is_array().is_optional().validate(job_ids, "job_ids")
        Validator(str).is_array().is_optional().validate(
            collection_ids, "collection_ids"
        )
        Validator(str).is_optional().validate(page_size, "page_size")
        Validator(str).is_optional().validate(cursor, "cursor")
        Validator(RolloutsListRequestSort).is_optional().validate(sort, "sort")
        Validator(str).is_optional().validate(reward_key, "reward_key")

        resolved_config = self._get_resolved_config(self._list_config, request_options)

        def _paginate() -> Generator[List[TrialSummary], None, None]:
            nonlocal cursor
            while True:
                serialized_request = (
                    Serializer(
                        f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/rollouts",
                        [self.get_access_token(resolved_config)],
                        resolved_config,
                    )
                    .add_header(
                        "Harbor-API-Version",
                        self._global_headers.get("Harbor-API-Version"),
                    )
                    .add_query("task", task)
                    .add_query("state", state)
                    .add_query("outcome", outcome)
                    .add_query("option", option)
                    .add_query("retried", retried)
                    .add_query("attempts", attempts)
                    .add_query("error_type", error_type)
                    .add_query("failed_only", failed_only)
                    .add_query("terminal", terminal)
                    .add_query("name", name)
                    .add_query("q", q)
                    .add_query("agent_name", agent_name)
                    .add_query("agent_version", agent_version)
                    .add_query("model_name", model_name)
                    .add_query("model_provider", model_provider)
                    .add_query("reasoning_effort", reasoning_effort)
                    .add_query("source", source)
                    .add_query("created_after", created_after)
                    .add_query("created_before", created_before)
                    .add_query("job_id", job_id)
                    .add_query("job_ids", job_ids)
                    .add_query("collection_ids", collection_ids)
                    .add_query("page_size", page_size)
                    .add_query("cursor", cursor)
                    .add_query("sort", sort)
                    .add_query("reward_key", reward_key)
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
                    TrialPage.model_validate(response)
                    if should_validate_response(resolved_config)
                    else construct_lenient(TrialPage, response)
                )
                current_page = parsed_response.items

                yield current_page

                next_cursor = parsed_response.next_cursor
                if not next_cursor:
                    break

                cursor = next_cursor

        return SyncPager(_paginate(), lambda: self._last_response)

    @cast_models
    def get_filters(
        self,
        *,
        field: RolloutsGetFiltersRequestField,
        task: List[str] = SENTINEL,
        state: List[RunState] = SENTINEL,
        outcome: RolloutsGetFiltersRequestOutcome = SENTINEL,
        option: List[str] = SENTINEL,
        retried: RolloutsGetFiltersRequestRetried = SENTINEL,
        attempts: RolloutsGetFiltersRequestAttempts = SENTINEL,
        error_type: List[str] = SENTINEL,
        failed_only: RolloutsGetFiltersRequestFailedOnly = SENTINEL,
        terminal: RolloutsGetFiltersRequestTerminal = SENTINEL,
        name: str = SENTINEL,
        q: str = SENTINEL,
        agent_name: List[str] = SENTINEL,
        agent_version: List[str] = SENTINEL,
        model_name: List[str] = SENTINEL,
        model_provider: List[str] = SENTINEL,
        reasoning_effort: List[str] = SENTINEL,
        source: List[str] = SENTINEL,
        created_after: str = SENTINEL,
        created_before: str = SENTINEL,
        job_id: str = SENTINEL,
        job_ids: List[str] = SENTINEL,
        collection_ids: List[str] = SENTINEL,
        limit: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> TrialFilterValuesResponse:
        """get_filters

        :param field: field
        :type field: RolloutsGetFiltersRequestField
        :param task: task, defaults to None
        :type task: List[str], optional
        :param state: state, defaults to None
        :type state: List[RunState], optional
        :param outcome: outcome, defaults to None
        :type outcome: RolloutsGetFiltersRequestOutcome, optional
        :param option: option, defaults to None
        :type option: List[str], optional
        :param retried: retried, defaults to None
        :type retried: RolloutsGetFiltersRequestRetried, optional
        :param attempts: attempts, defaults to None
        :type attempts: RolloutsGetFiltersRequestAttempts, optional
        :param error_type: error_type, defaults to None
        :type error_type: List[str], optional
        :param failed_only: failed_only, defaults to None
        :type failed_only: RolloutsGetFiltersRequestFailedOnly, optional
        :param terminal: terminal, defaults to None
        :type terminal: RolloutsGetFiltersRequestTerminal, optional
        :param name: name, defaults to None
        :type name: str, optional
        :param q: q, defaults to None
        :type q: str, optional
        :param agent_name: agent_name, defaults to None
        :type agent_name: List[str], optional
        :param agent_version: agent_version, defaults to None
        :type agent_version: List[str], optional
        :param model_name: model_name, defaults to None
        :type model_name: List[str], optional
        :param model_provider: model_provider, defaults to None
        :type model_provider: List[str], optional
        :param reasoning_effort: reasoning_effort, defaults to None
        :type reasoning_effort: List[str], optional
        :param source: source, defaults to None
        :type source: List[str], optional
        :param created_after: created_after, defaults to None
        :type created_after: str, optional
        :param created_before: created_before, defaults to None
        :type created_before: str, optional
        :param job_id: job_id, defaults to None
        :type job_id: str, optional
        :param job_ids: job_ids, defaults to None
        :type job_ids: List[str], optional
        :param collection_ids: collection_ids, defaults to None
        :type collection_ids: List[str], optional
        :param limit: limit, defaults to None
        :type limit: str, optional
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: TrialFilterValuesResponse
        """

        Validator(RolloutsGetFiltersRequestField).validate(field, "field")
        Validator(str).is_array().is_optional().validate(task, "task")
        Validator(RunState).is_array().is_optional().validate(state, "state")
        Validator(RolloutsGetFiltersRequestOutcome).is_optional().validate(
            outcome, "outcome"
        )
        Validator(str).is_array().is_optional().validate(option, "option")
        Validator(RolloutsGetFiltersRequestRetried).is_optional().validate(
            retried, "retried"
        )
        Validator(RolloutsGetFiltersRequestAttempts).is_optional().validate(
            attempts, "attempts"
        )
        Validator(str).is_array().is_optional().validate(error_type, "error_type")
        Validator(RolloutsGetFiltersRequestFailedOnly).is_optional().validate(
            failed_only, "failed_only"
        )
        Validator(RolloutsGetFiltersRequestTerminal).is_optional().validate(
            terminal, "terminal"
        )
        Validator(str).is_optional().validate(name, "name")
        Validator(str).is_optional().validate(q, "q")
        Validator(str).is_array().is_optional().validate(agent_name, "agent_name")
        Validator(str).is_array().is_optional().validate(agent_version, "agent_version")
        Validator(str).is_array().is_optional().validate(model_name, "model_name")
        Validator(str).is_array().is_optional().validate(
            model_provider, "model_provider"
        )
        Validator(str).is_array().is_optional().validate(
            reasoning_effort, "reasoning_effort"
        )
        Validator(str).is_array().is_optional().validate(source, "source")
        Validator(str).is_optional().validate(created_after, "created_after")
        Validator(str).is_optional().validate(created_before, "created_before")
        Validator(str).is_optional().validate(job_id, "job_id")
        Validator(str).is_array().is_optional().validate(job_ids, "job_ids")
        Validator(str).is_array().is_optional().validate(
            collection_ids, "collection_ids"
        )
        Validator(str).is_optional().validate(limit, "limit")

        resolved_config = self._get_resolved_config(
            self._get_filters_config, request_options
        )

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/rollouts/filters",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_query("task", task)
            .add_query("state", state)
            .add_query("outcome", outcome)
            .add_query("option", option)
            .add_query("retried", retried)
            .add_query("attempts", attempts)
            .add_query("error_type", error_type)
            .add_query("failed_only", failed_only)
            .add_query("terminal", terminal)
            .add_query("name", name)
            .add_query("q", q)
            .add_query("agent_name", agent_name)
            .add_query("agent_version", agent_version)
            .add_query("model_name", model_name)
            .add_query("model_provider", model_provider)
            .add_query("reasoning_effort", reasoning_effort)
            .add_query("source", source)
            .add_query("created_after", created_after)
            .add_query("created_before", created_before)
            .add_query("job_id", job_id)
            .add_query("job_ids", job_ids)
            .add_query("collection_ids", collection_ids)
            .add_query("field", field)
            .add_query("limit", limit)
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
                TrialFilterValuesResponse.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(TrialFilterValuesResponse, response)
            )
        )

    @cast_models
    def get_options(
        self,
        *,
        task: List[str] = SENTINEL,
        state: List[RunState] = SENTINEL,
        outcome: RolloutsGetOptionsRequestOutcome = SENTINEL,
        option: List[str] = SENTINEL,
        retried: RolloutsGetOptionsRequestRetried = SENTINEL,
        attempts: RolloutsGetOptionsRequestAttempts = SENTINEL,
        error_type: List[str] = SENTINEL,
        failed_only: RolloutsGetOptionsRequestFailedOnly = SENTINEL,
        terminal: RolloutsGetOptionsRequestTerminal = SENTINEL,
        name: str = SENTINEL,
        q: str = SENTINEL,
        agent_name: List[str] = SENTINEL,
        agent_version: List[str] = SENTINEL,
        model_name: List[str] = SENTINEL,
        model_provider: List[str] = SENTINEL,
        reasoning_effort: List[str] = SENTINEL,
        source: List[str] = SENTINEL,
        created_after: str = SENTINEL,
        created_before: str = SENTINEL,
        job_id: str = SENTINEL,
        job_ids: List[str] = SENTINEL,
        collection_ids: List[str] = SENTINEL,
        limit: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> TrialOptionsResponse:
        """get_options

        :param task: task, defaults to None
        :type task: List[str], optional
        :param state: state, defaults to None
        :type state: List[RunState], optional
        :param outcome: outcome, defaults to None
        :type outcome: RolloutsGetOptionsRequestOutcome, optional
        :param option: option, defaults to None
        :type option: List[str], optional
        :param retried: retried, defaults to None
        :type retried: RolloutsGetOptionsRequestRetried, optional
        :param attempts: attempts, defaults to None
        :type attempts: RolloutsGetOptionsRequestAttempts, optional
        :param error_type: error_type, defaults to None
        :type error_type: List[str], optional
        :param failed_only: failed_only, defaults to None
        :type failed_only: RolloutsGetOptionsRequestFailedOnly, optional
        :param terminal: terminal, defaults to None
        :type terminal: RolloutsGetOptionsRequestTerminal, optional
        :param name: name, defaults to None
        :type name: str, optional
        :param q: q, defaults to None
        :type q: str, optional
        :param agent_name: agent_name, defaults to None
        :type agent_name: List[str], optional
        :param agent_version: agent_version, defaults to None
        :type agent_version: List[str], optional
        :param model_name: model_name, defaults to None
        :type model_name: List[str], optional
        :param model_provider: model_provider, defaults to None
        :type model_provider: List[str], optional
        :param reasoning_effort: reasoning_effort, defaults to None
        :type reasoning_effort: List[str], optional
        :param source: source, defaults to None
        :type source: List[str], optional
        :param created_after: created_after, defaults to None
        :type created_after: str, optional
        :param created_before: created_before, defaults to None
        :type created_before: str, optional
        :param job_id: job_id, defaults to None
        :type job_id: str, optional
        :param job_ids: job_ids, defaults to None
        :type job_ids: List[str], optional
        :param collection_ids: collection_ids, defaults to None
        :type collection_ids: List[str], optional
        :param limit: limit, defaults to None
        :type limit: str, optional
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: TrialOptionsResponse
        """

        Validator(str).is_array().is_optional().validate(task, "task")
        Validator(RunState).is_array().is_optional().validate(state, "state")
        Validator(RolloutsGetOptionsRequestOutcome).is_optional().validate(
            outcome, "outcome"
        )
        Validator(str).is_array().is_optional().validate(option, "option")
        Validator(RolloutsGetOptionsRequestRetried).is_optional().validate(
            retried, "retried"
        )
        Validator(RolloutsGetOptionsRequestAttempts).is_optional().validate(
            attempts, "attempts"
        )
        Validator(str).is_array().is_optional().validate(error_type, "error_type")
        Validator(RolloutsGetOptionsRequestFailedOnly).is_optional().validate(
            failed_only, "failed_only"
        )
        Validator(RolloutsGetOptionsRequestTerminal).is_optional().validate(
            terminal, "terminal"
        )
        Validator(str).is_optional().validate(name, "name")
        Validator(str).is_optional().validate(q, "q")
        Validator(str).is_array().is_optional().validate(agent_name, "agent_name")
        Validator(str).is_array().is_optional().validate(agent_version, "agent_version")
        Validator(str).is_array().is_optional().validate(model_name, "model_name")
        Validator(str).is_array().is_optional().validate(
            model_provider, "model_provider"
        )
        Validator(str).is_array().is_optional().validate(
            reasoning_effort, "reasoning_effort"
        )
        Validator(str).is_array().is_optional().validate(source, "source")
        Validator(str).is_optional().validate(created_after, "created_after")
        Validator(str).is_optional().validate(created_before, "created_before")
        Validator(str).is_optional().validate(job_id, "job_id")
        Validator(str).is_array().is_optional().validate(job_ids, "job_ids")
        Validator(str).is_array().is_optional().validate(
            collection_ids, "collection_ids"
        )
        Validator(str).is_optional().validate(limit, "limit")

        resolved_config = self._get_resolved_config(
            self._get_options_config, request_options
        )

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/rollouts/options",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_query("task", task)
            .add_query("state", state)
            .add_query("outcome", outcome)
            .add_query("option", option)
            .add_query("retried", retried)
            .add_query("attempts", attempts)
            .add_query("error_type", error_type)
            .add_query("failed_only", failed_only)
            .add_query("terminal", terminal)
            .add_query("name", name)
            .add_query("q", q)
            .add_query("agent_name", agent_name)
            .add_query("agent_version", agent_version)
            .add_query("model_name", model_name)
            .add_query("model_provider", model_provider)
            .add_query("reasoning_effort", reasoning_effort)
            .add_query("source", source)
            .add_query("created_after", created_after)
            .add_query("created_before", created_before)
            .add_query("job_id", job_id)
            .add_query("job_ids", job_ids)
            .add_query("collection_ids", collection_ids)
            .add_query("limit", limit)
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
                TrialOptionsResponse.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(TrialOptionsResponse, response)
            )
        )

    @cast_models
    def pause(
        self,
        rollout_id: str,
        *,
        idempotency_key: str,
        request_options: Optional[RequestOptions] = None,
    ) -> RolloutResponse:
        """Pause this physical rollout. Reusing the same Idempotency-Key does not reapply the command.

        :param rollout_id: rollout_id
        :type rollout_id: str
        :param idempotency_key: idempotency_key
        :type idempotency_key: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: RolloutResponse
        """

        Validator(str).validate(rollout_id, "rollout_id")
        Validator(str).validate(idempotency_key, "idempotency_key")

        resolved_config = self._get_resolved_config(self._pause_config, request_options)

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/rollouts/{{rollout_id}}/pause",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_header("idempotency-key", idempotency_key)
            .add_path("rollout_id", rollout_id)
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
        )

        response, status, content = self.send_request(serialized_request)
        return (
            None
            if response in (b"", "")
            else (
                RolloutResponse.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(RolloutResponse, response)
            )
        )

    @cast_models
    def resume(
        self,
        rollout_id: str,
        *,
        idempotency_key: str,
        request_options: Optional[RequestOptions] = None,
    ) -> RolloutResponse:
        """Resume this physical rollout. Reusing the same Idempotency-Key does not reapply the command.

        :param rollout_id: rollout_id
        :type rollout_id: str
        :param idempotency_key: idempotency_key
        :type idempotency_key: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: RolloutResponse
        """

        Validator(str).validate(rollout_id, "rollout_id")
        Validator(str).validate(idempotency_key, "idempotency_key")

        resolved_config = self._get_resolved_config(
            self._resume_config, request_options
        )

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/rollouts/{{rollout_id}}/resume",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_header("idempotency-key", idempotency_key)
            .add_path("rollout_id", rollout_id)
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
        )

        response, status, content = self.send_request(serialized_request)
        return (
            None
            if response in (b"", "")
            else (
                RolloutResponse.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(RolloutResponse, response)
            )
        )

    @cast_models
    def cancel(
        self,
        rollout_id: str,
        *,
        idempotency_key: str,
        force: bool = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> RolloutResponse:
        """Cancel this physical rollout. Reusing the same Idempotency-Key does not reapply the command. force defaults to true; false lets a running attempt finish.

        :param request_body: The request body.
        :type request_body: CancelTrialRequest
        :param rollout_id: rollout_id
        :type rollout_id: str
        :param idempotency_key: idempotency_key
        :type idempotency_key: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: RolloutResponse
        """

        Validator(str).validate(rollout_id, "rollout_id")
        Validator(str).validate(idempotency_key, "idempotency_key")

        resolved_config = self._get_resolved_config(
            self._cancel_config, request_options
        )

        request_body = CancelTrialRequest(
            **dict[str, Any](
                {k: v for k, v in {"force": force}.items() if v is not SENTINEL}
            )
        )
        Validator(CancelTrialRequest).validate(request_body, "request_body")
        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/rollouts/{{rollout_id}}/cancel",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_header("idempotency-key", idempotency_key)
            .add_path("rollout_id", rollout_id)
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
                RolloutResponse.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(RolloutResponse, response)
            )
        )

    @cast_models
    def retry(
        self,
        rollout_id: str,
        *,
        idempotency_key: str,
        request_options: Optional[RequestOptions] = None,
    ) -> RetryRolloutResponse:
        """Retry this physical rollout. Reusing the same Idempotency-Key does not reapply the command. The latest terminal attempt is required; replays return the originally created attempt ID.

        :param rollout_id: rollout_id
        :type rollout_id: str
        :param idempotency_key: idempotency_key
        :type idempotency_key: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: RetryRolloutResponse
        """

        Validator(str).validate(rollout_id, "rollout_id")
        Validator(str).validate(idempotency_key, "idempotency_key")

        resolved_config = self._get_resolved_config(self._retry_config, request_options)

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/rollouts/{{rollout_id}}/retry",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_header("idempotency-key", idempotency_key)
            .add_path("rollout_id", rollout_id)
            .add_error(401, UnauthorizedEncoded)
            .add_error(403, ForbiddenEncoded)
            .add_error(404, NotFoundEncoded)
            .add_error(410, GoneEncoded)
            .add_error(429, TooManyRequestsEncoded)
            .add_error(500, InternalServerErrorEncoded)
            .add_error(502, BadGatewayEncoded)
            .add_error(503, ServiceUnavailableEncoded)
            .add_error(504, GatewayTimeoutEncoded)
            .serialize()
            .set_method("POST")
        )

        response, status, content = self.send_request(serialized_request)
        return (
            None
            if response in (b"", "")
            else (
                RetryRolloutResponse.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(RetryRolloutResponse, response)
            )
        )


class RawRolloutsClient:
    """
    Raw-response client for RolloutsClient.

    Each method delegates to the matching :class:`RolloutsClient` method and wraps the result in
    an ``HttpResponse[T]`` so callers can read ``.data`` alongside ``.status_code`` and
    ``.headers``.
    """

    def __init__(self, client: RolloutsClient):
        self._client = client
        self._client_wrapper = client._client_wrapper

    def get(
        self, rollout_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> HttpResponse[RolloutResponse]:
        data = RolloutsClient.get(
            self._client, rollout_id, request_options=request_options
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def list(
        self,
        *,
        task: List[str] = SENTINEL,
        state: List[RunState] = SENTINEL,
        outcome: RolloutsListRequestOutcome = SENTINEL,
        option: List[str] = SENTINEL,
        retried: RolloutsListRequestRetried = SENTINEL,
        attempts: RolloutsListRequestAttempts = SENTINEL,
        error_type: List[str] = SENTINEL,
        failed_only: RolloutsListRequestFailedOnly = SENTINEL,
        terminal: RolloutsListRequestTerminal = SENTINEL,
        name: str = SENTINEL,
        q: str = SENTINEL,
        agent_name: List[str] = SENTINEL,
        agent_version: List[str] = SENTINEL,
        model_name: List[str] = SENTINEL,
        model_provider: List[str] = SENTINEL,
        reasoning_effort: List[str] = SENTINEL,
        source: List[str] = SENTINEL,
        created_after: str = SENTINEL,
        created_before: str = SENTINEL,
        job_id: str = SENTINEL,
        job_ids: List[str] = SENTINEL,
        collection_ids: List[str] = SENTINEL,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        sort: RolloutsListRequestSort = SENTINEL,
        reward_key: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[SyncPager[TrialSummary]]:
        data = RolloutsClient.list(
            self._client,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "task": task,
                        "state": state,
                        "outcome": outcome,
                        "option": option,
                        "retried": retried,
                        "attempts": attempts,
                        "error_type": error_type,
                        "failed_only": failed_only,
                        "terminal": terminal,
                        "name": name,
                        "q": q,
                        "agent_name": agent_name,
                        "agent_version": agent_version,
                        "model_name": model_name,
                        "model_provider": model_provider,
                        "reasoning_effort": reasoning_effort,
                        "source": source,
                        "created_after": created_after,
                        "created_before": created_before,
                        "job_id": job_id,
                        "job_ids": job_ids,
                        "collection_ids": collection_ids,
                        "page_size": page_size,
                        "cursor": cursor,
                        "sort": sort,
                        "reward_key": reward_key,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response_source=lambda: data.last_response)

    def get_filters(
        self,
        *,
        field: RolloutsGetFiltersRequestField,
        task: List[str] = SENTINEL,
        state: List[RunState] = SENTINEL,
        outcome: RolloutsGetFiltersRequestOutcome = SENTINEL,
        option: List[str] = SENTINEL,
        retried: RolloutsGetFiltersRequestRetried = SENTINEL,
        attempts: RolloutsGetFiltersRequestAttempts = SENTINEL,
        error_type: List[str] = SENTINEL,
        failed_only: RolloutsGetFiltersRequestFailedOnly = SENTINEL,
        terminal: RolloutsGetFiltersRequestTerminal = SENTINEL,
        name: str = SENTINEL,
        q: str = SENTINEL,
        agent_name: List[str] = SENTINEL,
        agent_version: List[str] = SENTINEL,
        model_name: List[str] = SENTINEL,
        model_provider: List[str] = SENTINEL,
        reasoning_effort: List[str] = SENTINEL,
        source: List[str] = SENTINEL,
        created_after: str = SENTINEL,
        created_before: str = SENTINEL,
        job_id: str = SENTINEL,
        job_ids: List[str] = SENTINEL,
        collection_ids: List[str] = SENTINEL,
        limit: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[TrialFilterValuesResponse]:
        data = RolloutsClient.get_filters(
            self._client,
            field=field,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "task": task,
                        "state": state,
                        "outcome": outcome,
                        "option": option,
                        "retried": retried,
                        "attempts": attempts,
                        "error_type": error_type,
                        "failed_only": failed_only,
                        "terminal": terminal,
                        "name": name,
                        "q": q,
                        "agent_name": agent_name,
                        "agent_version": agent_version,
                        "model_name": model_name,
                        "model_provider": model_provider,
                        "reasoning_effort": reasoning_effort,
                        "source": source,
                        "created_after": created_after,
                        "created_before": created_before,
                        "job_id": job_id,
                        "job_ids": job_ids,
                        "collection_ids": collection_ids,
                        "limit": limit,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def get_options(
        self,
        *,
        task: List[str] = SENTINEL,
        state: List[RunState] = SENTINEL,
        outcome: RolloutsGetOptionsRequestOutcome = SENTINEL,
        option: List[str] = SENTINEL,
        retried: RolloutsGetOptionsRequestRetried = SENTINEL,
        attempts: RolloutsGetOptionsRequestAttempts = SENTINEL,
        error_type: List[str] = SENTINEL,
        failed_only: RolloutsGetOptionsRequestFailedOnly = SENTINEL,
        terminal: RolloutsGetOptionsRequestTerminal = SENTINEL,
        name: str = SENTINEL,
        q: str = SENTINEL,
        agent_name: List[str] = SENTINEL,
        agent_version: List[str] = SENTINEL,
        model_name: List[str] = SENTINEL,
        model_provider: List[str] = SENTINEL,
        reasoning_effort: List[str] = SENTINEL,
        source: List[str] = SENTINEL,
        created_after: str = SENTINEL,
        created_before: str = SENTINEL,
        job_id: str = SENTINEL,
        job_ids: List[str] = SENTINEL,
        collection_ids: List[str] = SENTINEL,
        limit: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[TrialOptionsResponse]:
        data = RolloutsClient.get_options(
            self._client,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "task": task,
                        "state": state,
                        "outcome": outcome,
                        "option": option,
                        "retried": retried,
                        "attempts": attempts,
                        "error_type": error_type,
                        "failed_only": failed_only,
                        "terminal": terminal,
                        "name": name,
                        "q": q,
                        "agent_name": agent_name,
                        "agent_version": agent_version,
                        "model_name": model_name,
                        "model_provider": model_provider,
                        "reasoning_effort": reasoning_effort,
                        "source": source,
                        "created_after": created_after,
                        "created_before": created_before,
                        "job_id": job_id,
                        "job_ids": job_ids,
                        "collection_ids": collection_ids,
                        "limit": limit,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def pause(
        self,
        rollout_id: str,
        *,
        idempotency_key: str,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[RolloutResponse]:
        data = RolloutsClient.pause(
            self._client,
            rollout_id,
            idempotency_key=idempotency_key,
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def resume(
        self,
        rollout_id: str,
        *,
        idempotency_key: str,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[RolloutResponse]:
        data = RolloutsClient.resume(
            self._client,
            rollout_id,
            idempotency_key=idempotency_key,
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def cancel(
        self,
        rollout_id: str,
        *,
        idempotency_key: str,
        force: bool = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[RolloutResponse]:
        data = RolloutsClient.cancel(
            self._client,
            rollout_id,
            idempotency_key=idempotency_key,
            **dict[str, Any](
                {k: v for k, v in {"force": force}.items() if v is not SENTINEL}
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def retry(
        self,
        rollout_id: str,
        *,
        idempotency_key: str,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[RetryRolloutResponse]:
        data = RolloutsClient.retry(
            self._client,
            rollout_id,
            idempotency_key=idempotency_key,
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)


class AsyncRolloutsClient(RolloutsClient):
    """
    Async wrapper for RolloutsClient. Mirrors the sync client's endpoints (awaitable) and, for a
    resource with sub-resources, its lazy child accessors (returning the async child clients).
    """

    @property
    def with_raw_response(self) -> "AsyncRawRolloutsClient":  # type: ignore[override]
        """
        Returns an async raw-response client whose methods mirror this resource but return
        ``HttpResponse[T]`` (parsed body plus the raw status code and headers).
        """
        return AsyncRawRolloutsClient(self)

    def get(
        self, rollout_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> Awaitable[RolloutResponse]:  # type: ignore[override]
        return to_async(super().get)(rollout_id, request_options=request_options)

    def list(
        self,
        *,
        task: List[str] = SENTINEL,
        state: List[RunState] = SENTINEL,
        outcome: RolloutsListRequestOutcome = SENTINEL,
        option: List[str] = SENTINEL,
        retried: RolloutsListRequestRetried = SENTINEL,
        attempts: RolloutsListRequestAttempts = SENTINEL,
        error_type: List[str] = SENTINEL,
        failed_only: RolloutsListRequestFailedOnly = SENTINEL,
        terminal: RolloutsListRequestTerminal = SENTINEL,
        name: str = SENTINEL,
        q: str = SENTINEL,
        agent_name: List[str] = SENTINEL,
        agent_version: List[str] = SENTINEL,
        model_name: List[str] = SENTINEL,
        model_provider: List[str] = SENTINEL,
        reasoning_effort: List[str] = SENTINEL,
        source: List[str] = SENTINEL,
        created_after: str = SENTINEL,
        created_before: str = SENTINEL,
        job_id: str = SENTINEL,
        job_ids: List[str] = SENTINEL,
        collection_ids: List[str] = SENTINEL,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        sort: RolloutsListRequestSort = SENTINEL,
        reward_key: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> AsyncPager[TrialSummary]:  # type: ignore[override]
        sync_pager = super().list(
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "task": task,
                        "state": state,
                        "outcome": outcome,
                        "option": option,
                        "retried": retried,
                        "attempts": attempts,
                        "error_type": error_type,
                        "failed_only": failed_only,
                        "terminal": terminal,
                        "name": name,
                        "q": q,
                        "agent_name": agent_name,
                        "agent_version": agent_version,
                        "model_name": model_name,
                        "model_provider": model_provider,
                        "reasoning_effort": reasoning_effort,
                        "source": source,
                        "created_after": created_after,
                        "created_before": created_before,
                        "job_id": job_id,
                        "job_ids": job_ids,
                        "collection_ids": collection_ids,
                        "page_size": page_size,
                        "cursor": cursor,
                        "sort": sort,
                        "reward_key": reward_key,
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

    def get_filters(
        self,
        *,
        field: RolloutsGetFiltersRequestField,
        task: List[str] = SENTINEL,
        state: List[RunState] = SENTINEL,
        outcome: RolloutsGetFiltersRequestOutcome = SENTINEL,
        option: List[str] = SENTINEL,
        retried: RolloutsGetFiltersRequestRetried = SENTINEL,
        attempts: RolloutsGetFiltersRequestAttempts = SENTINEL,
        error_type: List[str] = SENTINEL,
        failed_only: RolloutsGetFiltersRequestFailedOnly = SENTINEL,
        terminal: RolloutsGetFiltersRequestTerminal = SENTINEL,
        name: str = SENTINEL,
        q: str = SENTINEL,
        agent_name: List[str] = SENTINEL,
        agent_version: List[str] = SENTINEL,
        model_name: List[str] = SENTINEL,
        model_provider: List[str] = SENTINEL,
        reasoning_effort: List[str] = SENTINEL,
        source: List[str] = SENTINEL,
        created_after: str = SENTINEL,
        created_before: str = SENTINEL,
        job_id: str = SENTINEL,
        job_ids: List[str] = SENTINEL,
        collection_ids: List[str] = SENTINEL,
        limit: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[TrialFilterValuesResponse]:  # type: ignore[override]
        return to_async(super().get_filters)(
            field=field,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "task": task,
                        "state": state,
                        "outcome": outcome,
                        "option": option,
                        "retried": retried,
                        "attempts": attempts,
                        "error_type": error_type,
                        "failed_only": failed_only,
                        "terminal": terminal,
                        "name": name,
                        "q": q,
                        "agent_name": agent_name,
                        "agent_version": agent_version,
                        "model_name": model_name,
                        "model_provider": model_provider,
                        "reasoning_effort": reasoning_effort,
                        "source": source,
                        "created_after": created_after,
                        "created_before": created_before,
                        "job_id": job_id,
                        "job_ids": job_ids,
                        "collection_ids": collection_ids,
                        "limit": limit,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

    def get_options(
        self,
        *,
        task: List[str] = SENTINEL,
        state: List[RunState] = SENTINEL,
        outcome: RolloutsGetOptionsRequestOutcome = SENTINEL,
        option: List[str] = SENTINEL,
        retried: RolloutsGetOptionsRequestRetried = SENTINEL,
        attempts: RolloutsGetOptionsRequestAttempts = SENTINEL,
        error_type: List[str] = SENTINEL,
        failed_only: RolloutsGetOptionsRequestFailedOnly = SENTINEL,
        terminal: RolloutsGetOptionsRequestTerminal = SENTINEL,
        name: str = SENTINEL,
        q: str = SENTINEL,
        agent_name: List[str] = SENTINEL,
        agent_version: List[str] = SENTINEL,
        model_name: List[str] = SENTINEL,
        model_provider: List[str] = SENTINEL,
        reasoning_effort: List[str] = SENTINEL,
        source: List[str] = SENTINEL,
        created_after: str = SENTINEL,
        created_before: str = SENTINEL,
        job_id: str = SENTINEL,
        job_ids: List[str] = SENTINEL,
        collection_ids: List[str] = SENTINEL,
        limit: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[TrialOptionsResponse]:  # type: ignore[override]
        return to_async(super().get_options)(
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "task": task,
                        "state": state,
                        "outcome": outcome,
                        "option": option,
                        "retried": retried,
                        "attempts": attempts,
                        "error_type": error_type,
                        "failed_only": failed_only,
                        "terminal": terminal,
                        "name": name,
                        "q": q,
                        "agent_name": agent_name,
                        "agent_version": agent_version,
                        "model_name": model_name,
                        "model_provider": model_provider,
                        "reasoning_effort": reasoning_effort,
                        "source": source,
                        "created_after": created_after,
                        "created_before": created_before,
                        "job_id": job_id,
                        "job_ids": job_ids,
                        "collection_ids": collection_ids,
                        "limit": limit,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

    def pause(
        self,
        rollout_id: str,
        *,
        idempotency_key: str,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[RolloutResponse]:  # type: ignore[override]
        return to_async(super().pause)(
            rollout_id, idempotency_key=idempotency_key, request_options=request_options
        )

    def resume(
        self,
        rollout_id: str,
        *,
        idempotency_key: str,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[RolloutResponse]:  # type: ignore[override]
        return to_async(super().resume)(
            rollout_id, idempotency_key=idempotency_key, request_options=request_options
        )

    def cancel(
        self,
        rollout_id: str,
        *,
        idempotency_key: str,
        force: bool = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[RolloutResponse]:  # type: ignore[override]
        return to_async(super().cancel)(
            rollout_id,
            idempotency_key=idempotency_key,
            **dict[str, Any](
                {k: v for k, v in {"force": force}.items() if v is not SENTINEL}
            ),
            request_options=request_options,
        )

    def retry(
        self,
        rollout_id: str,
        *,
        idempotency_key: str,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[RetryRolloutResponse]:  # type: ignore[override]
        return to_async(super().retry)(
            rollout_id, idempotency_key=idempotency_key, request_options=request_options
        )


class AsyncRawRolloutsClient:
    """
    Async raw-response client for AsyncRolloutsClient.
    """

    def __init__(self, client: AsyncRolloutsClient):
        self._client = client
        self._client_wrapper = client._client_wrapper

    async def get(
        self, rollout_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> HttpResponse[RolloutResponse]:
        data = await AsyncRolloutsClient.get(
            self._client, rollout_id, request_options=request_options
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def list(
        self,
        *,
        task: List[str] = SENTINEL,
        state: List[RunState] = SENTINEL,
        outcome: RolloutsListRequestOutcome = SENTINEL,
        option: List[str] = SENTINEL,
        retried: RolloutsListRequestRetried = SENTINEL,
        attempts: RolloutsListRequestAttempts = SENTINEL,
        error_type: List[str] = SENTINEL,
        failed_only: RolloutsListRequestFailedOnly = SENTINEL,
        terminal: RolloutsListRequestTerminal = SENTINEL,
        name: str = SENTINEL,
        q: str = SENTINEL,
        agent_name: List[str] = SENTINEL,
        agent_version: List[str] = SENTINEL,
        model_name: List[str] = SENTINEL,
        model_provider: List[str] = SENTINEL,
        reasoning_effort: List[str] = SENTINEL,
        source: List[str] = SENTINEL,
        created_after: str = SENTINEL,
        created_before: str = SENTINEL,
        job_id: str = SENTINEL,
        job_ids: List[str] = SENTINEL,
        collection_ids: List[str] = SENTINEL,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        sort: RolloutsListRequestSort = SENTINEL,
        reward_key: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[AsyncPager[TrialSummary]]:
        data = AsyncRolloutsClient.list(
            self._client,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "task": task,
                        "state": state,
                        "outcome": outcome,
                        "option": option,
                        "retried": retried,
                        "attempts": attempts,
                        "error_type": error_type,
                        "failed_only": failed_only,
                        "terminal": terminal,
                        "name": name,
                        "q": q,
                        "agent_name": agent_name,
                        "agent_version": agent_version,
                        "model_name": model_name,
                        "model_provider": model_provider,
                        "reasoning_effort": reasoning_effort,
                        "source": source,
                        "created_after": created_after,
                        "created_before": created_before,
                        "job_id": job_id,
                        "job_ids": job_ids,
                        "collection_ids": collection_ids,
                        "page_size": page_size,
                        "cursor": cursor,
                        "sort": sort,
                        "reward_key": reward_key,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response_source=lambda: data.last_response)

    async def get_filters(
        self,
        *,
        field: RolloutsGetFiltersRequestField,
        task: List[str] = SENTINEL,
        state: List[RunState] = SENTINEL,
        outcome: RolloutsGetFiltersRequestOutcome = SENTINEL,
        option: List[str] = SENTINEL,
        retried: RolloutsGetFiltersRequestRetried = SENTINEL,
        attempts: RolloutsGetFiltersRequestAttempts = SENTINEL,
        error_type: List[str] = SENTINEL,
        failed_only: RolloutsGetFiltersRequestFailedOnly = SENTINEL,
        terminal: RolloutsGetFiltersRequestTerminal = SENTINEL,
        name: str = SENTINEL,
        q: str = SENTINEL,
        agent_name: List[str] = SENTINEL,
        agent_version: List[str] = SENTINEL,
        model_name: List[str] = SENTINEL,
        model_provider: List[str] = SENTINEL,
        reasoning_effort: List[str] = SENTINEL,
        source: List[str] = SENTINEL,
        created_after: str = SENTINEL,
        created_before: str = SENTINEL,
        job_id: str = SENTINEL,
        job_ids: List[str] = SENTINEL,
        collection_ids: List[str] = SENTINEL,
        limit: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[TrialFilterValuesResponse]:
        data = await AsyncRolloutsClient.get_filters(
            self._client,
            field=field,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "task": task,
                        "state": state,
                        "outcome": outcome,
                        "option": option,
                        "retried": retried,
                        "attempts": attempts,
                        "error_type": error_type,
                        "failed_only": failed_only,
                        "terminal": terminal,
                        "name": name,
                        "q": q,
                        "agent_name": agent_name,
                        "agent_version": agent_version,
                        "model_name": model_name,
                        "model_provider": model_provider,
                        "reasoning_effort": reasoning_effort,
                        "source": source,
                        "created_after": created_after,
                        "created_before": created_before,
                        "job_id": job_id,
                        "job_ids": job_ids,
                        "collection_ids": collection_ids,
                        "limit": limit,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def get_options(
        self,
        *,
        task: List[str] = SENTINEL,
        state: List[RunState] = SENTINEL,
        outcome: RolloutsGetOptionsRequestOutcome = SENTINEL,
        option: List[str] = SENTINEL,
        retried: RolloutsGetOptionsRequestRetried = SENTINEL,
        attempts: RolloutsGetOptionsRequestAttempts = SENTINEL,
        error_type: List[str] = SENTINEL,
        failed_only: RolloutsGetOptionsRequestFailedOnly = SENTINEL,
        terminal: RolloutsGetOptionsRequestTerminal = SENTINEL,
        name: str = SENTINEL,
        q: str = SENTINEL,
        agent_name: List[str] = SENTINEL,
        agent_version: List[str] = SENTINEL,
        model_name: List[str] = SENTINEL,
        model_provider: List[str] = SENTINEL,
        reasoning_effort: List[str] = SENTINEL,
        source: List[str] = SENTINEL,
        created_after: str = SENTINEL,
        created_before: str = SENTINEL,
        job_id: str = SENTINEL,
        job_ids: List[str] = SENTINEL,
        collection_ids: List[str] = SENTINEL,
        limit: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[TrialOptionsResponse]:
        data = await AsyncRolloutsClient.get_options(
            self._client,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "task": task,
                        "state": state,
                        "outcome": outcome,
                        "option": option,
                        "retried": retried,
                        "attempts": attempts,
                        "error_type": error_type,
                        "failed_only": failed_only,
                        "terminal": terminal,
                        "name": name,
                        "q": q,
                        "agent_name": agent_name,
                        "agent_version": agent_version,
                        "model_name": model_name,
                        "model_provider": model_provider,
                        "reasoning_effort": reasoning_effort,
                        "source": source,
                        "created_after": created_after,
                        "created_before": created_before,
                        "job_id": job_id,
                        "job_ids": job_ids,
                        "collection_ids": collection_ids,
                        "limit": limit,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def pause(
        self,
        rollout_id: str,
        *,
        idempotency_key: str,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[RolloutResponse]:
        data = await AsyncRolloutsClient.pause(
            self._client,
            rollout_id,
            idempotency_key=idempotency_key,
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def resume(
        self,
        rollout_id: str,
        *,
        idempotency_key: str,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[RolloutResponse]:
        data = await AsyncRolloutsClient.resume(
            self._client,
            rollout_id,
            idempotency_key=idempotency_key,
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def cancel(
        self,
        rollout_id: str,
        *,
        idempotency_key: str,
        force: bool = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[RolloutResponse]:
        data = await AsyncRolloutsClient.cancel(
            self._client,
            rollout_id,
            idempotency_key=idempotency_key,
            **dict[str, Any](
                {k: v for k, v in {"force": force}.items() if v is not SENTINEL}
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def retry(
        self,
        rollout_id: str,
        *,
        idempotency_key: str,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[RetryRolloutResponse]:
        data = await AsyncRolloutsClient.retry(
            self._client,
            rollout_id,
            idempotency_key=idempotency_key,
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)
