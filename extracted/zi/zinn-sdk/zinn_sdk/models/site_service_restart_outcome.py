from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_service_restart_outcome_result import SiteServiceRestartOutcomeResult
from ..models.site_service_restart_outcome_service import SiteServiceRestartOutcomeService
from ..models.site_service_restart_outcome_state_after import SiteServiceRestartOutcomeStateAfter
from ..models.site_service_restart_outcome_state_before import SiteServiceRestartOutcomeStateBefore

T = TypeVar("T", bound="SiteServiceRestartOutcome")


@_attrs_define
class SiteServiceRestartOutcome:
    """What one restart did.

    Attributes:
        service (SiteServiceRestartOutcomeService):
        result (SiteServiceRestartOutcomeResult): Decided by the state read back off the machine, never by the vendor
            accepting the call. `suppressed` means the loop guard's budget was spent and nothing was asked.
        unit (str):
        state_before (SiteServiceRestartOutcomeStateBefore):
        state_after (SiteServiceRestartOutcomeStateAfter):
        detail (str):
    """

    service: SiteServiceRestartOutcomeService
    result: SiteServiceRestartOutcomeResult
    unit: str
    state_before: SiteServiceRestartOutcomeStateBefore
    state_after: SiteServiceRestartOutcomeStateAfter
    detail: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        service = self.service.value

        result = self.result.value

        unit = self.unit

        state_before = self.state_before.value

        state_after = self.state_after.value

        detail = self.detail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "service": service,
                "result": result,
                "unit": unit,
                "stateBefore": state_before,
                "stateAfter": state_after,
                "detail": detail,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        service = SiteServiceRestartOutcomeService(d.pop("service"))

        result = SiteServiceRestartOutcomeResult(d.pop("result"))

        unit = d.pop("unit")

        state_before = SiteServiceRestartOutcomeStateBefore(d.pop("stateBefore"))

        state_after = SiteServiceRestartOutcomeStateAfter(d.pop("stateAfter"))

        detail = d.pop("detail")

        site_service_restart_outcome = cls(
            service=service,
            result=result,
            unit=unit,
            state_before=state_before,
            state_after=state_after,
            detail=detail,
        )

        site_service_restart_outcome.additional_properties = d
        return site_service_restart_outcome

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
