from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, Union, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.list_linked_drafts_json_body_flow_value_modules_item_debouncing import (
        ListLinkedDraftsJsonBodyFlowValueModulesItemDebouncing,
    )
    from ..models.list_linked_drafts_json_body_flow_value_modules_item_mock import (
        ListLinkedDraftsJsonBodyFlowValueModulesItemMock,
    )
    from ..models.list_linked_drafts_json_body_flow_value_modules_item_retry import (
        ListLinkedDraftsJsonBodyFlowValueModulesItemRetry,
    )
    from ..models.list_linked_drafts_json_body_flow_value_modules_item_skip_if import (
        ListLinkedDraftsJsonBodyFlowValueModulesItemSkipIf,
    )
    from ..models.list_linked_drafts_json_body_flow_value_modules_item_sleep_type_0 import (
        ListLinkedDraftsJsonBodyFlowValueModulesItemSleepType0,
    )
    from ..models.list_linked_drafts_json_body_flow_value_modules_item_sleep_type_1 import (
        ListLinkedDraftsJsonBodyFlowValueModulesItemSleepType1,
    )
    from ..models.list_linked_drafts_json_body_flow_value_modules_item_sleep_type_2 import (
        ListLinkedDraftsJsonBodyFlowValueModulesItemSleepType2,
    )
    from ..models.list_linked_drafts_json_body_flow_value_modules_item_stop_after_all_iters_if import (
        ListLinkedDraftsJsonBodyFlowValueModulesItemStopAfterAllItersIf,
    )
    from ..models.list_linked_drafts_json_body_flow_value_modules_item_stop_after_if import (
        ListLinkedDraftsJsonBodyFlowValueModulesItemStopAfterIf,
    )
    from ..models.list_linked_drafts_json_body_flow_value_modules_item_suspend import (
        ListLinkedDraftsJsonBodyFlowValueModulesItemSuspend,
    )
    from ..models.list_linked_drafts_json_body_flow_value_modules_item_timeout_type_0 import (
        ListLinkedDraftsJsonBodyFlowValueModulesItemTimeoutType0,
    )
    from ..models.list_linked_drafts_json_body_flow_value_modules_item_timeout_type_1 import (
        ListLinkedDraftsJsonBodyFlowValueModulesItemTimeoutType1,
    )
    from ..models.list_linked_drafts_json_body_flow_value_modules_item_timeout_type_2 import (
        ListLinkedDraftsJsonBodyFlowValueModulesItemTimeoutType2,
    )


T = TypeVar("T", bound="ListLinkedDraftsJsonBodyFlowValueModulesItem")


@_attrs_define
class ListLinkedDraftsJsonBodyFlowValueModulesItem:
    """A single step in a flow. Can be a script, subflow, loop, or branch

    Attributes:
        id (str): Unique identifier for this step. Used to reference results via 'results.step_id'. Must be a valid
            identifier (alphanumeric, underscore, hyphen)
        value (Any):
        stop_after_if (Union[Unset, ListLinkedDraftsJsonBodyFlowValueModulesItemStopAfterIf]): Early termination
            condition for a module
        stop_after_all_iters_if (Union[Unset, ListLinkedDraftsJsonBodyFlowValueModulesItemStopAfterAllItersIf]): Early
            termination condition for a module
        skip_if (Union[Unset, ListLinkedDraftsJsonBodyFlowValueModulesItemSkipIf]): Conditionally skip this step based
            on previous results or flow inputs
        sleep (Union['ListLinkedDraftsJsonBodyFlowValueModulesItemSleepType0',
            'ListLinkedDraftsJsonBodyFlowValueModulesItemSleepType1',
            'ListLinkedDraftsJsonBodyFlowValueModulesItemSleepType2', Unset]): Maps input parameters for a step. Can be a
            static value or a JavaScript expression that references previous results or flow inputs
        cache_ttl (Union[Unset, float]): Cache duration in seconds for this step's results
        cache_ignore_s3_path (Union[Unset, bool]):
        timeout (Union['ListLinkedDraftsJsonBodyFlowValueModulesItemTimeoutType0',
            'ListLinkedDraftsJsonBodyFlowValueModulesItemTimeoutType1',
            'ListLinkedDraftsJsonBodyFlowValueModulesItemTimeoutType2', Unset]): Maps input parameters for a step. Can be a
            static value or a JavaScript expression that references previous results or flow inputs
        delete_after_secs (Union[Unset, int]): If set, delete the step's args, result and logs after this many seconds
            following job completion
        summary (Union[Unset, str]): Short description of what this step does
        mock (Union[Unset, ListLinkedDraftsJsonBodyFlowValueModulesItemMock]): Mock configuration for testing without
            executing the actual step
        suspend (Union[Unset, ListLinkedDraftsJsonBodyFlowValueModulesItemSuspend]): Configuration for approval/resume
            steps that wait for user input
        priority (Union[Unset, float]): Execution priority for this step (higher numbers run first)
        continue_on_error (Union[Unset, bool]): If true, flow continues even if this step fails
        job_token_scopes (Union[Unset, None, List[str]]): Scopes the token of this step's jobs is restricted to
            (domain:action[:resource], e.g. oidc:write), on top of the flow's own restriction: a step can only narrow it.
            Applies to everything the step runs (loop and branch bodies, AI agent tools).
        retry (Union[Unset, ListLinkedDraftsJsonBodyFlowValueModulesItemRetry]): Retry configuration for failed module
            executions
        debouncing (Union[Unset, ListLinkedDraftsJsonBodyFlowValueModulesItemDebouncing]): Debounce configuration for
            this step (EE only)
    """

    id: str
    value: Any
    stop_after_if: Union[Unset, "ListLinkedDraftsJsonBodyFlowValueModulesItemStopAfterIf"] = UNSET
    stop_after_all_iters_if: Union[Unset, "ListLinkedDraftsJsonBodyFlowValueModulesItemStopAfterAllItersIf"] = UNSET
    skip_if: Union[Unset, "ListLinkedDraftsJsonBodyFlowValueModulesItemSkipIf"] = UNSET
    sleep: Union[
        "ListLinkedDraftsJsonBodyFlowValueModulesItemSleepType0",
        "ListLinkedDraftsJsonBodyFlowValueModulesItemSleepType1",
        "ListLinkedDraftsJsonBodyFlowValueModulesItemSleepType2",
        Unset,
    ] = UNSET
    cache_ttl: Union[Unset, float] = UNSET
    cache_ignore_s3_path: Union[Unset, bool] = UNSET
    timeout: Union[
        "ListLinkedDraftsJsonBodyFlowValueModulesItemTimeoutType0",
        "ListLinkedDraftsJsonBodyFlowValueModulesItemTimeoutType1",
        "ListLinkedDraftsJsonBodyFlowValueModulesItemTimeoutType2",
        Unset,
    ] = UNSET
    delete_after_secs: Union[Unset, int] = UNSET
    summary: Union[Unset, str] = UNSET
    mock: Union[Unset, "ListLinkedDraftsJsonBodyFlowValueModulesItemMock"] = UNSET
    suspend: Union[Unset, "ListLinkedDraftsJsonBodyFlowValueModulesItemSuspend"] = UNSET
    priority: Union[Unset, float] = UNSET
    continue_on_error: Union[Unset, bool] = UNSET
    job_token_scopes: Union[Unset, None, List[str]] = UNSET
    retry: Union[Unset, "ListLinkedDraftsJsonBodyFlowValueModulesItemRetry"] = UNSET
    debouncing: Union[Unset, "ListLinkedDraftsJsonBodyFlowValueModulesItemDebouncing"] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        from ..models.list_linked_drafts_json_body_flow_value_modules_item_sleep_type_0 import (
            ListLinkedDraftsJsonBodyFlowValueModulesItemSleepType0,
        )
        from ..models.list_linked_drafts_json_body_flow_value_modules_item_sleep_type_1 import (
            ListLinkedDraftsJsonBodyFlowValueModulesItemSleepType1,
        )
        from ..models.list_linked_drafts_json_body_flow_value_modules_item_timeout_type_0 import (
            ListLinkedDraftsJsonBodyFlowValueModulesItemTimeoutType0,
        )
        from ..models.list_linked_drafts_json_body_flow_value_modules_item_timeout_type_1 import (
            ListLinkedDraftsJsonBodyFlowValueModulesItemTimeoutType1,
        )

        id = self.id
        value = self.value
        stop_after_if: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.stop_after_if, Unset):
            stop_after_if = self.stop_after_if.to_dict()

        stop_after_all_iters_if: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.stop_after_all_iters_if, Unset):
            stop_after_all_iters_if = self.stop_after_all_iters_if.to_dict()

        skip_if: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.skip_if, Unset):
            skip_if = self.skip_if.to_dict()

        sleep: Union[Dict[str, Any], Unset]
        if isinstance(self.sleep, Unset):
            sleep = UNSET

        elif isinstance(self.sleep, ListLinkedDraftsJsonBodyFlowValueModulesItemSleepType0):
            sleep = UNSET
            if not isinstance(self.sleep, Unset):
                sleep = self.sleep.to_dict()

        elif isinstance(self.sleep, ListLinkedDraftsJsonBodyFlowValueModulesItemSleepType1):
            sleep = UNSET
            if not isinstance(self.sleep, Unset):
                sleep = self.sleep.to_dict()

        else:
            sleep = UNSET
            if not isinstance(self.sleep, Unset):
                sleep = self.sleep.to_dict()

        cache_ttl = self.cache_ttl
        cache_ignore_s3_path = self.cache_ignore_s3_path
        timeout: Union[Dict[str, Any], Unset]
        if isinstance(self.timeout, Unset):
            timeout = UNSET

        elif isinstance(self.timeout, ListLinkedDraftsJsonBodyFlowValueModulesItemTimeoutType0):
            timeout = UNSET
            if not isinstance(self.timeout, Unset):
                timeout = self.timeout.to_dict()

        elif isinstance(self.timeout, ListLinkedDraftsJsonBodyFlowValueModulesItemTimeoutType1):
            timeout = UNSET
            if not isinstance(self.timeout, Unset):
                timeout = self.timeout.to_dict()

        else:
            timeout = UNSET
            if not isinstance(self.timeout, Unset):
                timeout = self.timeout.to_dict()

        delete_after_secs = self.delete_after_secs
        summary = self.summary
        mock: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.mock, Unset):
            mock = self.mock.to_dict()

        suspend: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.suspend, Unset):
            suspend = self.suspend.to_dict()

        priority = self.priority
        continue_on_error = self.continue_on_error
        job_token_scopes: Union[Unset, None, List[str]] = UNSET
        if not isinstance(self.job_token_scopes, Unset):
            if self.job_token_scopes is None:
                job_token_scopes = None
            else:
                job_token_scopes = self.job_token_scopes

        retry: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.retry, Unset):
            retry = self.retry.to_dict()

        debouncing: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.debouncing, Unset):
            debouncing = self.debouncing.to_dict()

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "value": value,
            }
        )
        if stop_after_if is not UNSET:
            field_dict["stop_after_if"] = stop_after_if
        if stop_after_all_iters_if is not UNSET:
            field_dict["stop_after_all_iters_if"] = stop_after_all_iters_if
        if skip_if is not UNSET:
            field_dict["skip_if"] = skip_if
        if sleep is not UNSET:
            field_dict["sleep"] = sleep
        if cache_ttl is not UNSET:
            field_dict["cache_ttl"] = cache_ttl
        if cache_ignore_s3_path is not UNSET:
            field_dict["cache_ignore_s3_path"] = cache_ignore_s3_path
        if timeout is not UNSET:
            field_dict["timeout"] = timeout
        if delete_after_secs is not UNSET:
            field_dict["delete_after_secs"] = delete_after_secs
        if summary is not UNSET:
            field_dict["summary"] = summary
        if mock is not UNSET:
            field_dict["mock"] = mock
        if suspend is not UNSET:
            field_dict["suspend"] = suspend
        if priority is not UNSET:
            field_dict["priority"] = priority
        if continue_on_error is not UNSET:
            field_dict["continue_on_error"] = continue_on_error
        if job_token_scopes is not UNSET:
            field_dict["job_token_scopes"] = job_token_scopes
        if retry is not UNSET:
            field_dict["retry"] = retry
        if debouncing is not UNSET:
            field_dict["debouncing"] = debouncing

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.list_linked_drafts_json_body_flow_value_modules_item_debouncing import (
            ListLinkedDraftsJsonBodyFlowValueModulesItemDebouncing,
        )
        from ..models.list_linked_drafts_json_body_flow_value_modules_item_mock import (
            ListLinkedDraftsJsonBodyFlowValueModulesItemMock,
        )
        from ..models.list_linked_drafts_json_body_flow_value_modules_item_retry import (
            ListLinkedDraftsJsonBodyFlowValueModulesItemRetry,
        )
        from ..models.list_linked_drafts_json_body_flow_value_modules_item_skip_if import (
            ListLinkedDraftsJsonBodyFlowValueModulesItemSkipIf,
        )
        from ..models.list_linked_drafts_json_body_flow_value_modules_item_sleep_type_0 import (
            ListLinkedDraftsJsonBodyFlowValueModulesItemSleepType0,
        )
        from ..models.list_linked_drafts_json_body_flow_value_modules_item_sleep_type_1 import (
            ListLinkedDraftsJsonBodyFlowValueModulesItemSleepType1,
        )
        from ..models.list_linked_drafts_json_body_flow_value_modules_item_sleep_type_2 import (
            ListLinkedDraftsJsonBodyFlowValueModulesItemSleepType2,
        )
        from ..models.list_linked_drafts_json_body_flow_value_modules_item_stop_after_all_iters_if import (
            ListLinkedDraftsJsonBodyFlowValueModulesItemStopAfterAllItersIf,
        )
        from ..models.list_linked_drafts_json_body_flow_value_modules_item_stop_after_if import (
            ListLinkedDraftsJsonBodyFlowValueModulesItemStopAfterIf,
        )
        from ..models.list_linked_drafts_json_body_flow_value_modules_item_suspend import (
            ListLinkedDraftsJsonBodyFlowValueModulesItemSuspend,
        )
        from ..models.list_linked_drafts_json_body_flow_value_modules_item_timeout_type_0 import (
            ListLinkedDraftsJsonBodyFlowValueModulesItemTimeoutType0,
        )
        from ..models.list_linked_drafts_json_body_flow_value_modules_item_timeout_type_1 import (
            ListLinkedDraftsJsonBodyFlowValueModulesItemTimeoutType1,
        )
        from ..models.list_linked_drafts_json_body_flow_value_modules_item_timeout_type_2 import (
            ListLinkedDraftsJsonBodyFlowValueModulesItemTimeoutType2,
        )

        d = src_dict.copy()
        id = d.pop("id")

        value = d.pop("value")

        _stop_after_if = d.pop("stop_after_if", UNSET)
        stop_after_if: Union[Unset, ListLinkedDraftsJsonBodyFlowValueModulesItemStopAfterIf]
        if isinstance(_stop_after_if, Unset):
            stop_after_if = UNSET
        else:
            stop_after_if = ListLinkedDraftsJsonBodyFlowValueModulesItemStopAfterIf.from_dict(_stop_after_if)

        _stop_after_all_iters_if = d.pop("stop_after_all_iters_if", UNSET)
        stop_after_all_iters_if: Union[Unset, ListLinkedDraftsJsonBodyFlowValueModulesItemStopAfterAllItersIf]
        if isinstance(_stop_after_all_iters_if, Unset):
            stop_after_all_iters_if = UNSET
        else:
            stop_after_all_iters_if = ListLinkedDraftsJsonBodyFlowValueModulesItemStopAfterAllItersIf.from_dict(
                _stop_after_all_iters_if
            )

        _skip_if = d.pop("skip_if", UNSET)
        skip_if: Union[Unset, ListLinkedDraftsJsonBodyFlowValueModulesItemSkipIf]
        if isinstance(_skip_if, Unset):
            skip_if = UNSET
        else:
            skip_if = ListLinkedDraftsJsonBodyFlowValueModulesItemSkipIf.from_dict(_skip_if)

        def _parse_sleep(
            data: object,
        ) -> Union[
            "ListLinkedDraftsJsonBodyFlowValueModulesItemSleepType0",
            "ListLinkedDraftsJsonBodyFlowValueModulesItemSleepType1",
            "ListLinkedDraftsJsonBodyFlowValueModulesItemSleepType2",
            Unset,
        ]:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                _sleep_type_0 = data
                sleep_type_0: Union[Unset, ListLinkedDraftsJsonBodyFlowValueModulesItemSleepType0]
                if isinstance(_sleep_type_0, Unset):
                    sleep_type_0 = UNSET
                else:
                    sleep_type_0 = ListLinkedDraftsJsonBodyFlowValueModulesItemSleepType0.from_dict(_sleep_type_0)

                return sleep_type_0
            except:  # noqa: E722
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                _sleep_type_1 = data
                sleep_type_1: Union[Unset, ListLinkedDraftsJsonBodyFlowValueModulesItemSleepType1]
                if isinstance(_sleep_type_1, Unset):
                    sleep_type_1 = UNSET
                else:
                    sleep_type_1 = ListLinkedDraftsJsonBodyFlowValueModulesItemSleepType1.from_dict(_sleep_type_1)

                return sleep_type_1
            except:  # noqa: E722
                pass
            if not isinstance(data, dict):
                raise TypeError()
            _sleep_type_2 = data
            sleep_type_2: Union[Unset, ListLinkedDraftsJsonBodyFlowValueModulesItemSleepType2]
            if isinstance(_sleep_type_2, Unset):
                sleep_type_2 = UNSET
            else:
                sleep_type_2 = ListLinkedDraftsJsonBodyFlowValueModulesItemSleepType2.from_dict(_sleep_type_2)

            return sleep_type_2

        sleep = _parse_sleep(d.pop("sleep", UNSET))

        cache_ttl = d.pop("cache_ttl", UNSET)

        cache_ignore_s3_path = d.pop("cache_ignore_s3_path", UNSET)

        def _parse_timeout(
            data: object,
        ) -> Union[
            "ListLinkedDraftsJsonBodyFlowValueModulesItemTimeoutType0",
            "ListLinkedDraftsJsonBodyFlowValueModulesItemTimeoutType1",
            "ListLinkedDraftsJsonBodyFlowValueModulesItemTimeoutType2",
            Unset,
        ]:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                _timeout_type_0 = data
                timeout_type_0: Union[Unset, ListLinkedDraftsJsonBodyFlowValueModulesItemTimeoutType0]
                if isinstance(_timeout_type_0, Unset):
                    timeout_type_0 = UNSET
                else:
                    timeout_type_0 = ListLinkedDraftsJsonBodyFlowValueModulesItemTimeoutType0.from_dict(_timeout_type_0)

                return timeout_type_0
            except:  # noqa: E722
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                _timeout_type_1 = data
                timeout_type_1: Union[Unset, ListLinkedDraftsJsonBodyFlowValueModulesItemTimeoutType1]
                if isinstance(_timeout_type_1, Unset):
                    timeout_type_1 = UNSET
                else:
                    timeout_type_1 = ListLinkedDraftsJsonBodyFlowValueModulesItemTimeoutType1.from_dict(_timeout_type_1)

                return timeout_type_1
            except:  # noqa: E722
                pass
            if not isinstance(data, dict):
                raise TypeError()
            _timeout_type_2 = data
            timeout_type_2: Union[Unset, ListLinkedDraftsJsonBodyFlowValueModulesItemTimeoutType2]
            if isinstance(_timeout_type_2, Unset):
                timeout_type_2 = UNSET
            else:
                timeout_type_2 = ListLinkedDraftsJsonBodyFlowValueModulesItemTimeoutType2.from_dict(_timeout_type_2)

            return timeout_type_2

        timeout = _parse_timeout(d.pop("timeout", UNSET))

        delete_after_secs = d.pop("delete_after_secs", UNSET)

        summary = d.pop("summary", UNSET)

        _mock = d.pop("mock", UNSET)
        mock: Union[Unset, ListLinkedDraftsJsonBodyFlowValueModulesItemMock]
        if isinstance(_mock, Unset):
            mock = UNSET
        else:
            mock = ListLinkedDraftsJsonBodyFlowValueModulesItemMock.from_dict(_mock)

        _suspend = d.pop("suspend", UNSET)
        suspend: Union[Unset, ListLinkedDraftsJsonBodyFlowValueModulesItemSuspend]
        if isinstance(_suspend, Unset):
            suspend = UNSET
        else:
            suspend = ListLinkedDraftsJsonBodyFlowValueModulesItemSuspend.from_dict(_suspend)

        priority = d.pop("priority", UNSET)

        continue_on_error = d.pop("continue_on_error", UNSET)

        job_token_scopes = cast(List[str], d.pop("job_token_scopes", UNSET))

        _retry = d.pop("retry", UNSET)
        retry: Union[Unset, ListLinkedDraftsJsonBodyFlowValueModulesItemRetry]
        if isinstance(_retry, Unset):
            retry = UNSET
        else:
            retry = ListLinkedDraftsJsonBodyFlowValueModulesItemRetry.from_dict(_retry)

        _debouncing = d.pop("debouncing", UNSET)
        debouncing: Union[Unset, ListLinkedDraftsJsonBodyFlowValueModulesItemDebouncing]
        if isinstance(_debouncing, Unset):
            debouncing = UNSET
        else:
            debouncing = ListLinkedDraftsJsonBodyFlowValueModulesItemDebouncing.from_dict(_debouncing)

        list_linked_drafts_json_body_flow_value_modules_item = cls(
            id=id,
            value=value,
            stop_after_if=stop_after_if,
            stop_after_all_iters_if=stop_after_all_iters_if,
            skip_if=skip_if,
            sleep=sleep,
            cache_ttl=cache_ttl,
            cache_ignore_s3_path=cache_ignore_s3_path,
            timeout=timeout,
            delete_after_secs=delete_after_secs,
            summary=summary,
            mock=mock,
            suspend=suspend,
            priority=priority,
            continue_on_error=continue_on_error,
            job_token_scopes=job_token_scopes,
            retry=retry,
            debouncing=debouncing,
        )

        list_linked_drafts_json_body_flow_value_modules_item.additional_properties = d
        return list_linked_drafts_json_body_flow_value_modules_item

    @property
    def additional_keys(self) -> List[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
