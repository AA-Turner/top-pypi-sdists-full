from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset
from typing import cast

if TYPE_CHECKING:
  from ..models.check import Check
  from ..models.deployment_run_checks_run import DeploymentRunChecksRun





T = TypeVar("T", bound="DeploymentRunChecks")



@_attrs_define
class DeploymentRunChecks:
    """ 
        Attributes:
            checks (list[Check]):
            run (DeploymentRunChecksRun): The run, as the deployment names it.
            reason (str | Unset): Why checks is empty. Absent when it isn't.
     """

    checks: list[Check]
    run: DeploymentRunChecksRun
    reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.check import Check # noqa: PLC0415
        from ..models.deployment_run_checks_run import DeploymentRunChecksRun # noqa: PLC0415
        checks = []
        for checks_item_data in self.checks:
            checks_item = checks_item_data.to_dict()
            checks.append(checks_item)



        run = self.run.to_dict()

        reason = self.reason


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "checks": checks,
            "run": run,
        })
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.check import Check # noqa: PLC0415
        from ..models.deployment_run_checks_run import DeploymentRunChecksRun # noqa: PLC0415
        d = dict(src_dict)
        checks = []
        _checks = d.pop("checks")
        for checks_item_data in (_checks):
            checks_item = Check.from_dict(checks_item_data)



            checks.append(checks_item)


        run = DeploymentRunChecksRun.from_dict(d.pop("run"))




        reason = d.pop("reason", UNSET)

        deployment_run_checks = cls(
            checks=checks,
            run=run,
            reason=reason,
        )


        deployment_run_checks.additional_properties = d
        return deployment_run_checks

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
