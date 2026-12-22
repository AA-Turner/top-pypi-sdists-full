from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_check_finding_behind import ContainerCheckFindingBehind
from ..models.container_check_finding_ecosystem import ContainerCheckFindingEcosystem
from ..models.container_check_finding_severity import ContainerCheckFindingSeverity
from ..models.container_check_finding_type import ContainerCheckFindingType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.container_check_finding_advisories_item import ContainerCheckFindingAdvisoriesItem


T = TypeVar("T", bound="ContainerCheckFinding")


@_attrs_define
class ContainerCheckFinding:
    """
    Attributes:
        type_ (ContainerCheckFindingType):
        ecosystem (ContainerCheckFindingEcosystem):
        name (str):
        version (str):
        direct (bool):
        severity (ContainerCheckFindingSeverity | Unset):
        fix_version (None | str | Unset):
        fix_command (str | Unset):
        latest (str | Unset):
        behind (ContainerCheckFindingBehind | Unset):
        looks_like (str | Unset): For a `lookalike`: the popular package the name imitates.
        advisories (list[ContainerCheckFindingAdvisoriesItem] | Unset):
    """

    type_: ContainerCheckFindingType
    ecosystem: ContainerCheckFindingEcosystem
    name: str
    version: str
    direct: bool
    severity: ContainerCheckFindingSeverity | Unset = UNSET
    fix_version: None | str | Unset = UNSET
    fix_command: str | Unset = UNSET
    latest: str | Unset = UNSET
    behind: ContainerCheckFindingBehind | Unset = UNSET
    looks_like: str | Unset = UNSET
    advisories: list[ContainerCheckFindingAdvisoriesItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_ = self.type_.value

        ecosystem = self.ecosystem.value

        name = self.name

        version = self.version

        direct = self.direct

        severity: str | Unset = UNSET
        if not isinstance(self.severity, Unset):
            severity = self.severity.value

        fix_version: None | str | Unset
        if isinstance(self.fix_version, Unset):
            fix_version = UNSET
        else:
            fix_version = self.fix_version

        fix_command = self.fix_command

        latest = self.latest

        behind: str | Unset = UNSET
        if not isinstance(self.behind, Unset):
            behind = self.behind.value

        looks_like = self.looks_like

        advisories: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.advisories, Unset):
            advisories = []
            for advisories_item_data in self.advisories:
                advisories_item = advisories_item_data.to_dict()
                advisories.append(advisories_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "type": type_,
                "ecosystem": ecosystem,
                "name": name,
                "version": version,
                "direct": direct,
            }
        )
        if severity is not UNSET:
            field_dict["severity"] = severity
        if fix_version is not UNSET:
            field_dict["fix_version"] = fix_version
        if fix_command is not UNSET:
            field_dict["fix_command"] = fix_command
        if latest is not UNSET:
            field_dict["latest"] = latest
        if behind is not UNSET:
            field_dict["behind"] = behind
        if looks_like is not UNSET:
            field_dict["looks_like"] = looks_like
        if advisories is not UNSET:
            field_dict["advisories"] = advisories

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_check_finding_advisories_item import ContainerCheckFindingAdvisoriesItem  # noqa: PLC0415

        d = dict(src_dict)
        type_ = ContainerCheckFindingType(d.pop("type"))

        ecosystem = ContainerCheckFindingEcosystem(d.pop("ecosystem"))

        name = d.pop("name")

        version = d.pop("version")

        direct = d.pop("direct")

        _severity = d.pop("severity", UNSET)
        severity: ContainerCheckFindingSeverity | Unset
        if isinstance(_severity, Unset):
            severity = UNSET
        else:
            severity = ContainerCheckFindingSeverity(_severity)

        def _parse_fix_version(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        fix_version = _parse_fix_version(d.pop("fix_version", UNSET))

        fix_command = d.pop("fix_command", UNSET)

        latest = d.pop("latest", UNSET)

        _behind = d.pop("behind", UNSET)
        behind: ContainerCheckFindingBehind | Unset
        if isinstance(_behind, Unset):
            behind = UNSET
        else:
            behind = ContainerCheckFindingBehind(_behind)

        looks_like = d.pop("looks_like", UNSET)

        _advisories = d.pop("advisories", UNSET)
        advisories: list[ContainerCheckFindingAdvisoriesItem] | Unset = UNSET
        if _advisories is not UNSET:
            advisories = []
            for advisories_item_data in _advisories:
                advisories_item = ContainerCheckFindingAdvisoriesItem.from_dict(advisories_item_data)

                advisories.append(advisories_item)

        container_check_finding = cls(
            type_=type_,
            ecosystem=ecosystem,
            name=name,
            version=version,
            direct=direct,
            severity=severity,
            fix_version=fix_version,
            fix_command=fix_command,
            latest=latest,
            behind=behind,
            looks_like=looks_like,
            advisories=advisories,
        )

        container_check_finding.additional_properties = d
        return container_check_finding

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
