from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.footprint_finding_owner import FootprintFindingOwner
from ..models.footprint_finding_severity import FootprintFindingSeverity

if TYPE_CHECKING:
    from ..models.footprint_finding_params import FootprintFindingParams


T = TypeVar("T", bound="FootprintFinding")


@_attrs_define
class FootprintFinding:
    """
    Attributes:
        code (str): An opaque finding identifier the dashboard renders.
        severity (FootprintFindingSeverity):
        owner (FootprintFindingOwner):
        domains (list[str]): The organisation's own sites this finding covers.
        count (int):
        fix_action (str): A suggested next step the dashboard can link; may be empty.
        params (FootprintFindingParams):
    """

    code: str
    severity: FootprintFindingSeverity
    owner: FootprintFindingOwner
    domains: list[str]
    count: int
    fix_action: str
    params: FootprintFindingParams
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        severity = self.severity.value

        owner = self.owner.value

        domains = self.domains

        count = self.count

        fix_action = self.fix_action

        params = self.params.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "severity": severity,
                "owner": owner,
                "domains": domains,
                "count": count,
                "fix_action": fix_action,
                "params": params,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.footprint_finding_params import FootprintFindingParams  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        severity = FootprintFindingSeverity(d.pop("severity"))

        owner = FootprintFindingOwner(d.pop("owner"))

        domains = cast(list[str], d.pop("domains"))

        count = d.pop("count")

        fix_action = d.pop("fix_action")

        params = FootprintFindingParams.from_dict(d.pop("params"))

        footprint_finding = cls(
            code=code,
            severity=severity,
            owner=owner,
            domains=domains,
            count=count,
            fix_action=fix_action,
            params=params,
        )

        footprint_finding.additional_properties = d
        return footprint_finding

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
