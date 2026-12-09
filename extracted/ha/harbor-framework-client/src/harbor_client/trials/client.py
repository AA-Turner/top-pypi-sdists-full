from typing import Any, Optional, Generator, List, Union
from ..services.utils.validator import Validator
from ..services.utils.base_service import BaseService
from ..types.utils.sentinel import SENTINEL
from ..types.utils.cast_models import cast_models
from ..types.utils.base_model import construct_lenient
from ..types.trials_resume_response import TrialsResumeResponse_adapter
from ..types.trials_pause_response import TrialsPauseResponse_adapter
from ..types.trials_list_bad_request_response import (
    TrialsListBadRequestResponse_adapter,
)
from ..types import (
    BadGatewayEncoded,
    BadRequestEncoded,
    CancelTrialRequest,
    ConflictEncoded,
    CreatedResultTrial,
    ForbiddenEncoded,
    GatewayTimeoutEncoded,
    GoneEncoded,
    InternalServerErrorEncoded,
    NotFoundEncoded,
    ResultModelUsage,
    ResultTrialCreate,
    ResultTrialCreateAgent,
    RetryTrialResponse,
    RunState,
    ServiceUnavailableEncoded,
    StorageCopyResult,
    StorageDownload,
    TooManyRequestsEncoded,
    TrialArtifactType,
    TrialFilterValuesResponse,
    TrialOptionsResponse,
    TrialPage,
    TrialResponse,
    TrialsCopyRequest,
    TrialsGetFiltersRequestAttempts,
    TrialsGetFiltersRequestFailedOnly,
    TrialsGetFiltersRequestField,
    TrialsGetFiltersRequestOutcome,
    TrialsGetFiltersRequestRetried,
    TrialsGetFiltersRequestTerminal,
    TrialsGetOptionsRequestAttempts,
    TrialsGetOptionsRequestFailedOnly,
    TrialsGetOptionsRequestOutcome,
    TrialsGetOptionsRequestRetried,
    TrialsGetOptionsRequestTerminal,
    TrialsListBadRequestResponse,
    TrialsListRequestAttempts,
    TrialsListRequestFailedOnly,
    TrialsListRequestOutcome,
    TrialsListRequestRetried,
    TrialsListRequestSort,
    TrialsListRequestTerminal,
    TrialsPauseResponse,
    TrialsResumeResponse,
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


class TrialsClient(BaseService):
    """
    Fern-style resource client for TrialsClient.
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
        self._create_config: SdkConfig = {}
        self._get_filters_config: SdkConfig = {}
        self._get_options_config: SdkConfig = {}
        self._pause_config: SdkConfig = {}
        self._resume_config: SdkConfig = {}
        self._cancel_config: SdkConfig = {}
        self._retry_config: SdkConfig = {}
        self._get_artifact_download_config: SdkConfig = {}
        self._copy_config: SdkConfig = {}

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

    def set_create_config(self, config: SdkConfig):
        """
        Sets method-level configuration for create.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._create_config = config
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

    def set_get_artifact_download_config(self, config: SdkConfig):
        """
        Sets method-level configuration for get_artifact_download.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._get_artifact_download_config = config
        return self

    def set_copy_config(self, config: SdkConfig):
        """
        Sets method-level configuration for copy.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._copy_config = config
        return self

    @property
    def with_raw_response(self) -> "RawTrialsClient":
        """
        Returns a raw-response client whose methods mirror this resource but return
        ``HttpResponse[T]`` (parsed body plus the raw status code and headers) instead of
        the bare deserialized body.
        """
        return RawTrialsClient(self)

    @cast_models
    def get(
        self, trial_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> TrialResponse:
        """get

        :param trial_id: trial_id
        :type trial_id: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: TrialResponse
        """

        Validator(str).validate(trial_id, "trial_id")

        resolved_config = self._get_resolved_config(self._get_config, request_options)

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/trials/{{trial_id}}",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("trial_id", trial_id)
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
                TrialResponse.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(TrialResponse, response)
            )
        )

    @cast_models
    def list(
        self,
        *,
        task: List[str] = SENTINEL,
        state: List[RunState] = SENTINEL,
        outcome: TrialsListRequestOutcome = SENTINEL,
        option: List[str] = SENTINEL,
        retried: TrialsListRequestRetried = SENTINEL,
        attempts: TrialsListRequestAttempts = SENTINEL,
        error_type: List[str] = SENTINEL,
        failed_only: TrialsListRequestFailedOnly = SENTINEL,
        terminal: TrialsListRequestTerminal = SENTINEL,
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
        sort: TrialsListRequestSort = SENTINEL,
        reward_key: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> SyncPager[TrialSummary]:
        """list

        :param task: task, defaults to None
        :type task: List[str], optional
        :param state: state, defaults to None
        :type state: List[RunState], optional
        :param outcome: outcome, defaults to None
        :type outcome: TrialsListRequestOutcome, optional
        :param option: option, defaults to None
        :type option: List[str], optional
        :param retried: retried, defaults to None
        :type retried: TrialsListRequestRetried, optional
        :param attempts: attempts, defaults to None
        :type attempts: TrialsListRequestAttempts, optional
        :param error_type: error_type, defaults to None
        :type error_type: List[str], optional
        :param failed_only: failed_only, defaults to None
        :type failed_only: TrialsListRequestFailedOnly, optional
        :param terminal: terminal, defaults to None
        :type terminal: TrialsListRequestTerminal, optional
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
        :type sort: TrialsListRequestSort, optional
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
        Validator(TrialsListRequestOutcome).is_optional().validate(outcome, "outcome")
        Validator(str).is_array().is_optional().validate(option, "option")
        Validator(TrialsListRequestRetried).is_optional().validate(retried, "retried")
        Validator(TrialsListRequestAttempts).is_optional().validate(
            attempts, "attempts"
        )
        Validator(str).is_array().is_optional().validate(error_type, "error_type")
        Validator(TrialsListRequestFailedOnly).is_optional().validate(
            failed_only, "failed_only"
        )
        Validator(TrialsListRequestTerminal).is_optional().validate(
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
        Validator(TrialsListRequestSort).is_optional().validate(sort, "sort")
        Validator(str).is_optional().validate(reward_key, "reward_key")

        resolved_config = self._get_resolved_config(self._list_config, request_options)

        def _paginate() -> Generator[List[TrialSummary], None, None]:
            nonlocal cursor
            while True:
                serialized_request = (
                    Serializer(
                        f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/trials",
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
    def create(
        self,
        *,
        trial_id: str,
        job_id: str,
        trial_name: str,
        task_name: str,
        task_content_hash: str,
        agent: ResultTrialCreateAgent,
        config: dict,
        lock: dict,
        started_at: Union[str, None] = SENTINEL,
        finished_at: Union[str, None] = SENTINEL,
        rewards: Union[dict, None] = SENTINEL,
        exception_type: Union[str, None] = SENTINEL,
        models: List[ResultModelUsage] = SENTINEL,
        environment_setup_started_at: Union[str, None] = SENTINEL,
        environment_setup_finished_at: Union[str, None] = SENTINEL,
        agent_setup_started_at: Union[str, None] = SENTINEL,
        agent_setup_finished_at: Union[str, None] = SENTINEL,
        agent_execution_started_at: Union[str, None] = SENTINEL,
        agent_execution_finished_at: Union[str, None] = SENTINEL,
        verifier_started_at: Union[str, None] = SENTINEL,
        verifier_finished_at: Union[str, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> CreatedResultTrial:
        """create

        :param request_body: The request body.
        :type request_body: ResultTrialCreate
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: CreatedResultTrial
        """

        resolved_config = self._get_resolved_config(
            self._create_config, request_options
        )

        request_body = ResultTrialCreate(
            trial_id=trial_id,
            job_id=job_id,
            trial_name=trial_name,
            task_name=task_name,
            task_content_hash=task_content_hash,
            agent=agent,
            config=config,
            lock=lock,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "started_at": started_at,
                        "finished_at": finished_at,
                        "rewards": rewards,
                        "exception_type": exception_type,
                        "models": models,
                        "environment_setup_started_at": environment_setup_started_at,
                        "environment_setup_finished_at": environment_setup_finished_at,
                        "agent_setup_started_at": agent_setup_started_at,
                        "agent_setup_finished_at": agent_setup_finished_at,
                        "agent_execution_started_at": agent_execution_started_at,
                        "agent_execution_finished_at": agent_execution_finished_at,
                        "verifier_started_at": verifier_started_at,
                        "verifier_finished_at": verifier_finished_at,
                    }.items()
                    if v is not SENTINEL
                }
            ),
        )
        Validator(ResultTrialCreate).validate(request_body, "request_body")
        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/trials",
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
                CreatedResultTrial.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(CreatedResultTrial, response)
            )
        )

    @cast_models
    def get_filters(
        self,
        *,
        field: TrialsGetFiltersRequestField,
        task: List[str] = SENTINEL,
        state: List[RunState] = SENTINEL,
        outcome: TrialsGetFiltersRequestOutcome = SENTINEL,
        option: List[str] = SENTINEL,
        retried: TrialsGetFiltersRequestRetried = SENTINEL,
        attempts: TrialsGetFiltersRequestAttempts = SENTINEL,
        error_type: List[str] = SENTINEL,
        failed_only: TrialsGetFiltersRequestFailedOnly = SENTINEL,
        terminal: TrialsGetFiltersRequestTerminal = SENTINEL,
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
        :type field: TrialsGetFiltersRequestField
        :param task: task, defaults to None
        :type task: List[str], optional
        :param state: state, defaults to None
        :type state: List[RunState], optional
        :param outcome: outcome, defaults to None
        :type outcome: TrialsGetFiltersRequestOutcome, optional
        :param option: option, defaults to None
        :type option: List[str], optional
        :param retried: retried, defaults to None
        :type retried: TrialsGetFiltersRequestRetried, optional
        :param attempts: attempts, defaults to None
        :type attempts: TrialsGetFiltersRequestAttempts, optional
        :param error_type: error_type, defaults to None
        :type error_type: List[str], optional
        :param failed_only: failed_only, defaults to None
        :type failed_only: TrialsGetFiltersRequestFailedOnly, optional
        :param terminal: terminal, defaults to None
        :type terminal: TrialsGetFiltersRequestTerminal, optional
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

        Validator(TrialsGetFiltersRequestField).validate(field, "field")
        Validator(str).is_array().is_optional().validate(task, "task")
        Validator(RunState).is_array().is_optional().validate(state, "state")
        Validator(TrialsGetFiltersRequestOutcome).is_optional().validate(
            outcome, "outcome"
        )
        Validator(str).is_array().is_optional().validate(option, "option")
        Validator(TrialsGetFiltersRequestRetried).is_optional().validate(
            retried, "retried"
        )
        Validator(TrialsGetFiltersRequestAttempts).is_optional().validate(
            attempts, "attempts"
        )
        Validator(str).is_array().is_optional().validate(error_type, "error_type")
        Validator(TrialsGetFiltersRequestFailedOnly).is_optional().validate(
            failed_only, "failed_only"
        )
        Validator(TrialsGetFiltersRequestTerminal).is_optional().validate(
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
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/trials/filters",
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
        outcome: TrialsGetOptionsRequestOutcome = SENTINEL,
        option: List[str] = SENTINEL,
        retried: TrialsGetOptionsRequestRetried = SENTINEL,
        attempts: TrialsGetOptionsRequestAttempts = SENTINEL,
        error_type: List[str] = SENTINEL,
        failed_only: TrialsGetOptionsRequestFailedOnly = SENTINEL,
        terminal: TrialsGetOptionsRequestTerminal = SENTINEL,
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
        """The agent option paths the matching trials set and how many trials have each value. Each path's values are counted under every filter except that path's own option selection. Requires job_id, job_ids or collection_ids.

        :param task: task, defaults to None
        :type task: List[str], optional
        :param state: state, defaults to None
        :type state: List[RunState], optional
        :param outcome: outcome, defaults to None
        :type outcome: TrialsGetOptionsRequestOutcome, optional
        :param option: option, defaults to None
        :type option: List[str], optional
        :param retried: retried, defaults to None
        :type retried: TrialsGetOptionsRequestRetried, optional
        :param attempts: attempts, defaults to None
        :type attempts: TrialsGetOptionsRequestAttempts, optional
        :param error_type: error_type, defaults to None
        :type error_type: List[str], optional
        :param failed_only: failed_only, defaults to None
        :type failed_only: TrialsGetOptionsRequestFailedOnly, optional
        :param terminal: terminal, defaults to None
        :type terminal: TrialsGetOptionsRequestTerminal, optional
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
        Validator(TrialsGetOptionsRequestOutcome).is_optional().validate(
            outcome, "outcome"
        )
        Validator(str).is_array().is_optional().validate(option, "option")
        Validator(TrialsGetOptionsRequestRetried).is_optional().validate(
            retried, "retried"
        )
        Validator(TrialsGetOptionsRequestAttempts).is_optional().validate(
            attempts, "attempts"
        )
        Validator(str).is_array().is_optional().validate(error_type, "error_type")
        Validator(TrialsGetOptionsRequestFailedOnly).is_optional().validate(
            failed_only, "failed_only"
        )
        Validator(TrialsGetOptionsRequestTerminal).is_optional().validate(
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
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/trials/options",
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
        trial_id: str,
        *,
        idempotency_key: str,
        request_options: Optional[RequestOptions] = None,
    ) -> TrialsPauseResponse:
        """Pause this trial. For an experimental snapshot trial, save a checkpoint and park the trial. Reuse the Idempotency-Key to retry the same operation.

        :param trial_id: trial_id
        :type trial_id: str
        :param idempotency_key: idempotency_key
        :type idempotency_key: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: TrialsPauseResponse
        """

        Validator(str).validate(trial_id, "trial_id")
        Validator(str).validate(idempotency_key, "idempotency_key")

        resolved_config = self._get_resolved_config(self._pause_config, request_options)

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/trials/{{trial_id}}/pause",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_header("idempotency-key", idempotency_key)
            .add_path("trial_id", trial_id)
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
                TrialsPauseResponse_adapter.validate_python(response)
                if should_validate_response(resolved_config)
                else construct_lenient(TrialsPauseResponse, response)
            )
        )

    @cast_models
    def resume(
        self,
        trial_id: str,
        *,
        idempotency_key: str,
        request_options: Optional[RequestOptions] = None,
    ) -> TrialsResumeResponse:
        """Resume this trial. For an experimental snapshot trial, restore its durable pause checkpoint. Reuse the Idempotency-Key to retry the same operation.

        :param trial_id: trial_id
        :type trial_id: str
        :param idempotency_key: idempotency_key
        :type idempotency_key: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: TrialsResumeResponse
        """

        Validator(str).validate(trial_id, "trial_id")
        Validator(str).validate(idempotency_key, "idempotency_key")

        resolved_config = self._get_resolved_config(
            self._resume_config, request_options
        )

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/trials/{{trial_id}}/resume",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_header("idempotency-key", idempotency_key)
            .add_path("trial_id", trial_id)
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
                TrialsResumeResponse_adapter.validate_python(response)
                if should_validate_response(resolved_config)
                else construct_lenient(TrialsResumeResponse, response)
            )
        )

    @cast_models
    def cancel(
        self,
        trial_id: str,
        *,
        idempotency_key: str,
        force: bool = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> TrialResponse:
        """Cancel this physical trial. Reusing the same Idempotency-Key does not reapply the command. force defaults to true; false lets a running attempt finish.

        :param request_body: The request body.
        :type request_body: CancelTrialRequest
        :param trial_id: trial_id
        :type trial_id: str
        :param idempotency_key: idempotency_key
        :type idempotency_key: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: TrialResponse
        """

        Validator(str).validate(trial_id, "trial_id")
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
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/trials/{{trial_id}}/cancel",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_header("idempotency-key", idempotency_key)
            .add_path("trial_id", trial_id)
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
                TrialResponse.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(TrialResponse, response)
            )
        )

    @cast_models
    def retry(
        self,
        trial_id: str,
        *,
        idempotency_key: str,
        request_options: Optional[RequestOptions] = None,
    ) -> RetryTrialResponse:
        """Retry this physical trial. Reusing the same Idempotency-Key does not reapply the command. The latest terminal attempt is required; replays return the originally created attempt ID.

        :param trial_id: trial_id
        :type trial_id: str
        :param idempotency_key: idempotency_key
        :type idempotency_key: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: RetryTrialResponse
        """

        Validator(str).validate(trial_id, "trial_id")
        Validator(str).validate(idempotency_key, "idempotency_key")

        resolved_config = self._get_resolved_config(self._retry_config, request_options)

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/trials/{{trial_id}}/retry",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_header("idempotency-key", idempotency_key)
            .add_path("trial_id", trial_id)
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
                RetryTrialResponse.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(RetryTrialResponse, response)
            )
        )

    @cast_models
    def get_artifact_download(
        self,
        trial_id: str,
        *,
        artifact_type: TrialArtifactType,
        request_options: Optional[RequestOptions] = None,
    ) -> StorageDownload:
        """get_artifact_download

        :param trial_id: trial_id
        :type trial_id: str
        :param artifact_type: artifact_type
        :type artifact_type: TrialArtifactType
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: StorageDownload
        """

        Validator(str).validate(trial_id, "trial_id")
        Validator(TrialArtifactType).validate(artifact_type, "artifact_type")

        resolved_config = self._get_resolved_config(
            self._get_artifact_download_config, request_options
        )

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/trials/{{trial_id}}/artifacts",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("trial_id", trial_id)
            .add_query("artifact_type", artifact_type)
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
    def copy(
        self,
        source_trial_id: str,
        *,
        new_name: Union[str, None] = SENTINEL,
        overwrite: Union[bool, None] = SENTINEL,
        target_organization_id: Union[str, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> StorageCopyResult:
        """copy

        :param request_body: The request body.
        :type request_body: TrialsCopyRequest
        :param source_trial_id: source_trial_id
        :type source_trial_id: str
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: StorageCopyResult
        """

        Validator(str).validate(source_trial_id, "source_trial_id")

        resolved_config = self._get_resolved_config(self._copy_config, request_options)

        request_body = TrialsCopyRequest(
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "new_name": new_name,
                        "overwrite": overwrite,
                        "target_organization_id": target_organization_id,
                    }.items()
                    if v is not SENTINEL
                }
            )
        )
        Validator(TrialsCopyRequest).validate(request_body, "request_body")
        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/trials/{{source_trial_id}}/copy",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_path("source_trial_id", source_trial_id)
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
                StorageCopyResult.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(StorageCopyResult, response)
            )
        )


class RawTrialsClient:
    """
    Raw-response client for TrialsClient.

    Each method delegates to the matching :class:`TrialsClient` method and wraps the result in
    an ``HttpResponse[T]`` so callers can read ``.data`` alongside ``.status_code`` and
    ``.headers``.
    """

    def __init__(self, client: TrialsClient):
        self._client = client
        self._client_wrapper = client._client_wrapper

    def get(
        self, trial_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> HttpResponse[TrialResponse]:
        data = TrialsClient.get(self._client, trial_id, request_options=request_options)
        return HttpResponse(data=data, response=self._client._last_response)

    def list(
        self,
        *,
        task: List[str] = SENTINEL,
        state: List[RunState] = SENTINEL,
        outcome: TrialsListRequestOutcome = SENTINEL,
        option: List[str] = SENTINEL,
        retried: TrialsListRequestRetried = SENTINEL,
        attempts: TrialsListRequestAttempts = SENTINEL,
        error_type: List[str] = SENTINEL,
        failed_only: TrialsListRequestFailedOnly = SENTINEL,
        terminal: TrialsListRequestTerminal = SENTINEL,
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
        sort: TrialsListRequestSort = SENTINEL,
        reward_key: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[SyncPager[TrialSummary]]:
        data = TrialsClient.list(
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

    def create(
        self,
        *,
        trial_id: str,
        job_id: str,
        trial_name: str,
        task_name: str,
        task_content_hash: str,
        agent: ResultTrialCreateAgent,
        config: dict,
        lock: dict,
        started_at: Union[str, None] = SENTINEL,
        finished_at: Union[str, None] = SENTINEL,
        rewards: Union[dict, None] = SENTINEL,
        exception_type: Union[str, None] = SENTINEL,
        models: List[ResultModelUsage] = SENTINEL,
        environment_setup_started_at: Union[str, None] = SENTINEL,
        environment_setup_finished_at: Union[str, None] = SENTINEL,
        agent_setup_started_at: Union[str, None] = SENTINEL,
        agent_setup_finished_at: Union[str, None] = SENTINEL,
        agent_execution_started_at: Union[str, None] = SENTINEL,
        agent_execution_finished_at: Union[str, None] = SENTINEL,
        verifier_started_at: Union[str, None] = SENTINEL,
        verifier_finished_at: Union[str, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[CreatedResultTrial]:
        data = TrialsClient.create(
            self._client,
            trial_id=trial_id,
            job_id=job_id,
            trial_name=trial_name,
            task_name=task_name,
            task_content_hash=task_content_hash,
            agent=agent,
            config=config,
            lock=lock,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "started_at": started_at,
                        "finished_at": finished_at,
                        "rewards": rewards,
                        "exception_type": exception_type,
                        "models": models,
                        "environment_setup_started_at": environment_setup_started_at,
                        "environment_setup_finished_at": environment_setup_finished_at,
                        "agent_setup_started_at": agent_setup_started_at,
                        "agent_setup_finished_at": agent_setup_finished_at,
                        "agent_execution_started_at": agent_execution_started_at,
                        "agent_execution_finished_at": agent_execution_finished_at,
                        "verifier_started_at": verifier_started_at,
                        "verifier_finished_at": verifier_finished_at,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def get_filters(
        self,
        *,
        field: TrialsGetFiltersRequestField,
        task: List[str] = SENTINEL,
        state: List[RunState] = SENTINEL,
        outcome: TrialsGetFiltersRequestOutcome = SENTINEL,
        option: List[str] = SENTINEL,
        retried: TrialsGetFiltersRequestRetried = SENTINEL,
        attempts: TrialsGetFiltersRequestAttempts = SENTINEL,
        error_type: List[str] = SENTINEL,
        failed_only: TrialsGetFiltersRequestFailedOnly = SENTINEL,
        terminal: TrialsGetFiltersRequestTerminal = SENTINEL,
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
        data = TrialsClient.get_filters(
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
        outcome: TrialsGetOptionsRequestOutcome = SENTINEL,
        option: List[str] = SENTINEL,
        retried: TrialsGetOptionsRequestRetried = SENTINEL,
        attempts: TrialsGetOptionsRequestAttempts = SENTINEL,
        error_type: List[str] = SENTINEL,
        failed_only: TrialsGetOptionsRequestFailedOnly = SENTINEL,
        terminal: TrialsGetOptionsRequestTerminal = SENTINEL,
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
        data = TrialsClient.get_options(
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
        trial_id: str,
        *,
        idempotency_key: str,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[TrialsPauseResponse]:
        data = TrialsClient.pause(
            self._client,
            trial_id,
            idempotency_key=idempotency_key,
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def resume(
        self,
        trial_id: str,
        *,
        idempotency_key: str,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[TrialsResumeResponse]:
        data = TrialsClient.resume(
            self._client,
            trial_id,
            idempotency_key=idempotency_key,
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def cancel(
        self,
        trial_id: str,
        *,
        idempotency_key: str,
        force: bool = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[TrialResponse]:
        data = TrialsClient.cancel(
            self._client,
            trial_id,
            idempotency_key=idempotency_key,
            **dict[str, Any](
                {k: v for k, v in {"force": force}.items() if v is not SENTINEL}
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def retry(
        self,
        trial_id: str,
        *,
        idempotency_key: str,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[RetryTrialResponse]:
        data = TrialsClient.retry(
            self._client,
            trial_id,
            idempotency_key=idempotency_key,
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def get_artifact_download(
        self,
        trial_id: str,
        *,
        artifact_type: TrialArtifactType,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[StorageDownload]:
        data = TrialsClient.get_artifact_download(
            self._client,
            trial_id,
            artifact_type=artifact_type,
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def copy(
        self,
        source_trial_id: str,
        *,
        new_name: Union[str, None] = SENTINEL,
        overwrite: Union[bool, None] = SENTINEL,
        target_organization_id: Union[str, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[StorageCopyResult]:
        data = TrialsClient.copy(
            self._client,
            source_trial_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "new_name": new_name,
                        "overwrite": overwrite,
                        "target_organization_id": target_organization_id,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)


class AsyncTrialsClient(TrialsClient):
    """
    Async wrapper for TrialsClient. Mirrors the sync client's endpoints (awaitable) and, for a
    resource with sub-resources, its lazy child accessors (returning the async child clients).
    """

    @property
    def with_raw_response(self) -> "AsyncRawTrialsClient":  # type: ignore[override]
        """
        Returns an async raw-response client whose methods mirror this resource but return
        ``HttpResponse[T]`` (parsed body plus the raw status code and headers).
        """
        return AsyncRawTrialsClient(self)

    def get(
        self, trial_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> Awaitable[TrialResponse]:  # type: ignore[override]
        return to_async(super().get)(trial_id, request_options=request_options)

    def list(
        self,
        *,
        task: List[str] = SENTINEL,
        state: List[RunState] = SENTINEL,
        outcome: TrialsListRequestOutcome = SENTINEL,
        option: List[str] = SENTINEL,
        retried: TrialsListRequestRetried = SENTINEL,
        attempts: TrialsListRequestAttempts = SENTINEL,
        error_type: List[str] = SENTINEL,
        failed_only: TrialsListRequestFailedOnly = SENTINEL,
        terminal: TrialsListRequestTerminal = SENTINEL,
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
        sort: TrialsListRequestSort = SENTINEL,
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

    def create(
        self,
        *,
        trial_id: str,
        job_id: str,
        trial_name: str,
        task_name: str,
        task_content_hash: str,
        agent: ResultTrialCreateAgent,
        config: dict,
        lock: dict,
        started_at: Union[str, None] = SENTINEL,
        finished_at: Union[str, None] = SENTINEL,
        rewards: Union[dict, None] = SENTINEL,
        exception_type: Union[str, None] = SENTINEL,
        models: List[ResultModelUsage] = SENTINEL,
        environment_setup_started_at: Union[str, None] = SENTINEL,
        environment_setup_finished_at: Union[str, None] = SENTINEL,
        agent_setup_started_at: Union[str, None] = SENTINEL,
        agent_setup_finished_at: Union[str, None] = SENTINEL,
        agent_execution_started_at: Union[str, None] = SENTINEL,
        agent_execution_finished_at: Union[str, None] = SENTINEL,
        verifier_started_at: Union[str, None] = SENTINEL,
        verifier_finished_at: Union[str, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[CreatedResultTrial]:  # type: ignore[override]
        return to_async(super().create)(
            trial_id=trial_id,
            job_id=job_id,
            trial_name=trial_name,
            task_name=task_name,
            task_content_hash=task_content_hash,
            agent=agent,
            config=config,
            lock=lock,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "started_at": started_at,
                        "finished_at": finished_at,
                        "rewards": rewards,
                        "exception_type": exception_type,
                        "models": models,
                        "environment_setup_started_at": environment_setup_started_at,
                        "environment_setup_finished_at": environment_setup_finished_at,
                        "agent_setup_started_at": agent_setup_started_at,
                        "agent_setup_finished_at": agent_setup_finished_at,
                        "agent_execution_started_at": agent_execution_started_at,
                        "agent_execution_finished_at": agent_execution_finished_at,
                        "verifier_started_at": verifier_started_at,
                        "verifier_finished_at": verifier_finished_at,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

    def get_filters(
        self,
        *,
        field: TrialsGetFiltersRequestField,
        task: List[str] = SENTINEL,
        state: List[RunState] = SENTINEL,
        outcome: TrialsGetFiltersRequestOutcome = SENTINEL,
        option: List[str] = SENTINEL,
        retried: TrialsGetFiltersRequestRetried = SENTINEL,
        attempts: TrialsGetFiltersRequestAttempts = SENTINEL,
        error_type: List[str] = SENTINEL,
        failed_only: TrialsGetFiltersRequestFailedOnly = SENTINEL,
        terminal: TrialsGetFiltersRequestTerminal = SENTINEL,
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
        outcome: TrialsGetOptionsRequestOutcome = SENTINEL,
        option: List[str] = SENTINEL,
        retried: TrialsGetOptionsRequestRetried = SENTINEL,
        attempts: TrialsGetOptionsRequestAttempts = SENTINEL,
        error_type: List[str] = SENTINEL,
        failed_only: TrialsGetOptionsRequestFailedOnly = SENTINEL,
        terminal: TrialsGetOptionsRequestTerminal = SENTINEL,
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
        trial_id: str,
        *,
        idempotency_key: str,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[TrialsPauseResponse]:  # type: ignore[override]
        return to_async(super().pause)(
            trial_id, idempotency_key=idempotency_key, request_options=request_options
        )

    def resume(
        self,
        trial_id: str,
        *,
        idempotency_key: str,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[TrialsResumeResponse]:  # type: ignore[override]
        return to_async(super().resume)(
            trial_id, idempotency_key=idempotency_key, request_options=request_options
        )

    def cancel(
        self,
        trial_id: str,
        *,
        idempotency_key: str,
        force: bool = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[TrialResponse]:  # type: ignore[override]
        return to_async(super().cancel)(
            trial_id,
            idempotency_key=idempotency_key,
            **dict[str, Any](
                {k: v for k, v in {"force": force}.items() if v is not SENTINEL}
            ),
            request_options=request_options,
        )

    def retry(
        self,
        trial_id: str,
        *,
        idempotency_key: str,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[RetryTrialResponse]:  # type: ignore[override]
        return to_async(super().retry)(
            trial_id, idempotency_key=idempotency_key, request_options=request_options
        )

    def get_artifact_download(
        self,
        trial_id: str,
        *,
        artifact_type: TrialArtifactType,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[StorageDownload]:  # type: ignore[override]
        return to_async(super().get_artifact_download)(
            trial_id, artifact_type=artifact_type, request_options=request_options
        )

    def copy(
        self,
        source_trial_id: str,
        *,
        new_name: Union[str, None] = SENTINEL,
        overwrite: Union[bool, None] = SENTINEL,
        target_organization_id: Union[str, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[StorageCopyResult]:  # type: ignore[override]
        return to_async(super().copy)(
            source_trial_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "new_name": new_name,
                        "overwrite": overwrite,
                        "target_organization_id": target_organization_id,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )


class AsyncRawTrialsClient:
    """
    Async raw-response client for AsyncTrialsClient.
    """

    def __init__(self, client: AsyncTrialsClient):
        self._client = client
        self._client_wrapper = client._client_wrapper

    async def get(
        self, trial_id: str, *, request_options: Optional[RequestOptions] = None
    ) -> HttpResponse[TrialResponse]:
        data = await AsyncTrialsClient.get(
            self._client, trial_id, request_options=request_options
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def list(
        self,
        *,
        task: List[str] = SENTINEL,
        state: List[RunState] = SENTINEL,
        outcome: TrialsListRequestOutcome = SENTINEL,
        option: List[str] = SENTINEL,
        retried: TrialsListRequestRetried = SENTINEL,
        attempts: TrialsListRequestAttempts = SENTINEL,
        error_type: List[str] = SENTINEL,
        failed_only: TrialsListRequestFailedOnly = SENTINEL,
        terminal: TrialsListRequestTerminal = SENTINEL,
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
        sort: TrialsListRequestSort = SENTINEL,
        reward_key: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[AsyncPager[TrialSummary]]:
        data = AsyncTrialsClient.list(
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

    async def create(
        self,
        *,
        trial_id: str,
        job_id: str,
        trial_name: str,
        task_name: str,
        task_content_hash: str,
        agent: ResultTrialCreateAgent,
        config: dict,
        lock: dict,
        started_at: Union[str, None] = SENTINEL,
        finished_at: Union[str, None] = SENTINEL,
        rewards: Union[dict, None] = SENTINEL,
        exception_type: Union[str, None] = SENTINEL,
        models: List[ResultModelUsage] = SENTINEL,
        environment_setup_started_at: Union[str, None] = SENTINEL,
        environment_setup_finished_at: Union[str, None] = SENTINEL,
        agent_setup_started_at: Union[str, None] = SENTINEL,
        agent_setup_finished_at: Union[str, None] = SENTINEL,
        agent_execution_started_at: Union[str, None] = SENTINEL,
        agent_execution_finished_at: Union[str, None] = SENTINEL,
        verifier_started_at: Union[str, None] = SENTINEL,
        verifier_finished_at: Union[str, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[CreatedResultTrial]:
        data = await AsyncTrialsClient.create(
            self._client,
            trial_id=trial_id,
            job_id=job_id,
            trial_name=trial_name,
            task_name=task_name,
            task_content_hash=task_content_hash,
            agent=agent,
            config=config,
            lock=lock,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "started_at": started_at,
                        "finished_at": finished_at,
                        "rewards": rewards,
                        "exception_type": exception_type,
                        "models": models,
                        "environment_setup_started_at": environment_setup_started_at,
                        "environment_setup_finished_at": environment_setup_finished_at,
                        "agent_setup_started_at": agent_setup_started_at,
                        "agent_setup_finished_at": agent_setup_finished_at,
                        "agent_execution_started_at": agent_execution_started_at,
                        "agent_execution_finished_at": agent_execution_finished_at,
                        "verifier_started_at": verifier_started_at,
                        "verifier_finished_at": verifier_finished_at,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def get_filters(
        self,
        *,
        field: TrialsGetFiltersRequestField,
        task: List[str] = SENTINEL,
        state: List[RunState] = SENTINEL,
        outcome: TrialsGetFiltersRequestOutcome = SENTINEL,
        option: List[str] = SENTINEL,
        retried: TrialsGetFiltersRequestRetried = SENTINEL,
        attempts: TrialsGetFiltersRequestAttempts = SENTINEL,
        error_type: List[str] = SENTINEL,
        failed_only: TrialsGetFiltersRequestFailedOnly = SENTINEL,
        terminal: TrialsGetFiltersRequestTerminal = SENTINEL,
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
        data = await AsyncTrialsClient.get_filters(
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
        outcome: TrialsGetOptionsRequestOutcome = SENTINEL,
        option: List[str] = SENTINEL,
        retried: TrialsGetOptionsRequestRetried = SENTINEL,
        attempts: TrialsGetOptionsRequestAttempts = SENTINEL,
        error_type: List[str] = SENTINEL,
        failed_only: TrialsGetOptionsRequestFailedOnly = SENTINEL,
        terminal: TrialsGetOptionsRequestTerminal = SENTINEL,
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
        data = await AsyncTrialsClient.get_options(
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
        trial_id: str,
        *,
        idempotency_key: str,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[TrialsPauseResponse]:
        data = await AsyncTrialsClient.pause(
            self._client,
            trial_id,
            idempotency_key=idempotency_key,
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def resume(
        self,
        trial_id: str,
        *,
        idempotency_key: str,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[TrialsResumeResponse]:
        data = await AsyncTrialsClient.resume(
            self._client,
            trial_id,
            idempotency_key=idempotency_key,
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def cancel(
        self,
        trial_id: str,
        *,
        idempotency_key: str,
        force: bool = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[TrialResponse]:
        data = await AsyncTrialsClient.cancel(
            self._client,
            trial_id,
            idempotency_key=idempotency_key,
            **dict[str, Any](
                {k: v for k, v in {"force": force}.items() if v is not SENTINEL}
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def retry(
        self,
        trial_id: str,
        *,
        idempotency_key: str,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[RetryTrialResponse]:
        data = await AsyncTrialsClient.retry(
            self._client,
            trial_id,
            idempotency_key=idempotency_key,
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def get_artifact_download(
        self,
        trial_id: str,
        *,
        artifact_type: TrialArtifactType,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[StorageDownload]:
        data = await AsyncTrialsClient.get_artifact_download(
            self._client,
            trial_id,
            artifact_type=artifact_type,
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)

    async def copy(
        self,
        source_trial_id: str,
        *,
        new_name: Union[str, None] = SENTINEL,
        overwrite: Union[bool, None] = SENTINEL,
        target_organization_id: Union[str, None] = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[StorageCopyResult]:
        data = await AsyncTrialsClient.copy(
            self._client,
            source_trial_id,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {
                        "new_name": new_name,
                        "overwrite": overwrite,
                        "target_organization_id": target_organization_id,
                    }.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)
