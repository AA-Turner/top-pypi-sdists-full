from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_diagnosis_stage import ContainerDiagnosisStage
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.container_diagnosis_fix_item import ContainerDiagnosisFixItem
    from ..models.container_diagnosis_heal_item import ContainerDiagnosisHealItem


T = TypeVar("T", bound="ContainerDiagnosis")


@_attrs_define
class ContainerDiagnosis:
    """
    Attributes:
        app_id (UUID):
        status (str):
        stage (ContainerDiagnosisStage):
        cause (str): The cause code; empty when it cannot be named.
        subject (str): The file, variable or port the cause names.
        fix (list[ContainerDiagnosisFixItem]):
        heal (list[ContainerDiagnosisHealItem]):
        evidence (str): The newest log lines the cause was read from.
        build (int | Unset): The failed build's number (stage build).
        release (int | Unset): The newest release when it did not start while an older release still serves the app
            (stage runtime). Absent when the app itself is down.
    """

    app_id: UUID
    status: str
    stage: ContainerDiagnosisStage
    cause: str
    subject: str
    fix: list[ContainerDiagnosisFixItem]
    heal: list[ContainerDiagnosisHealItem]
    evidence: str
    build: int | Unset = UNSET
    release: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        app_id = str(self.app_id)

        status = self.status

        stage = self.stage.value

        cause = self.cause

        subject = self.subject

        fix = []
        for fix_item_data in self.fix:
            fix_item = fix_item_data.to_dict()
            fix.append(fix_item)

        heal = []
        for heal_item_data in self.heal:
            heal_item = heal_item_data.to_dict()
            heal.append(heal_item)

        evidence = self.evidence

        build = self.build

        release = self.release

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "app_id": app_id,
                "status": status,
                "stage": stage,
                "cause": cause,
                "subject": subject,
                "fix": fix,
                "heal": heal,
                "evidence": evidence,
            }
        )
        if build is not UNSET:
            field_dict["build"] = build
        if release is not UNSET:
            field_dict["release"] = release

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_diagnosis_fix_item import ContainerDiagnosisFixItem  # noqa: PLC0415
        from ..models.container_diagnosis_heal_item import ContainerDiagnosisHealItem  # noqa: PLC0415

        d = dict(src_dict)
        app_id = UUID(d.pop("app_id"))

        status = d.pop("status")

        stage = ContainerDiagnosisStage(d.pop("stage"))

        cause = d.pop("cause")

        subject = d.pop("subject")

        fix = []
        _fix = d.pop("fix")
        for fix_item_data in _fix:
            fix_item = ContainerDiagnosisFixItem.from_dict(fix_item_data)

            fix.append(fix_item)

        heal = []
        _heal = d.pop("heal")
        for heal_item_data in _heal:
            heal_item = ContainerDiagnosisHealItem.from_dict(heal_item_data)

            heal.append(heal_item)

        evidence = d.pop("evidence")

        build = d.pop("build", UNSET)

        release = d.pop("release", UNSET)

        container_diagnosis = cls(
            app_id=app_id,
            status=status,
            stage=stage,
            cause=cause,
            subject=subject,
            fix=fix,
            heal=heal,
            evidence=evidence,
            build=build,
            release=release,
        )

        container_diagnosis.additional_properties = d
        return container_diagnosis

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
