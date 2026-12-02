from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mail_sending_ip_stage_update_stage import MailSendingIpStageUpdateStage
from ..types import UNSET, Unset

T = TypeVar("T", bound="MailSendingIpStageUpdate")


@_attrs_define
class MailSendingIpStageUpdate:
    """
    Attributes:
        stage (MailSendingIpStageUpdateStage):
        reason (str | Unset): Required when stage is held.
    """

    stage: MailSendingIpStageUpdateStage
    reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        stage = self.stage.value

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "stage": stage,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        stage = MailSendingIpStageUpdateStage(d.pop("stage"))

        reason = d.pop("reason", UNSET)

        mail_sending_ip_stage_update = cls(
            stage=stage,
            reason=reason,
        )

        mail_sending_ip_stage_update.additional_properties = d
        return mail_sending_ip_stage_update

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
