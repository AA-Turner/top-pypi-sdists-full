from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.launch_reason_code import LaunchReasonCode

T = TypeVar("T", bound="LaunchEligibility")


@_attrs_define
class LaunchEligibility:
    """
    Attributes:
        eligible (bool):
        visible (bool): False means that no button is drawn.
        reason_code (LaunchReasonCode): Why not, or empty.
        domain (str):
        domains (list[str]):
        open_launch_id (None | UUID):
        agreement_version (str):
        agreement_text (str): What the customer agrees to, in agreement_language. Show it unchanged.
        agreement_client_text (str): The line for a client's site.
        agreement_language (str): Follows Accept-Language; en when we have no text in that language.
    """

    eligible: bool
    visible: bool
    reason_code: LaunchReasonCode
    domain: str
    domains: list[str]
    open_launch_id: None | UUID
    agreement_version: str
    agreement_text: str
    agreement_client_text: str
    agreement_language: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        eligible = self.eligible

        visible = self.visible

        reason_code = self.reason_code.value

        domain = self.domain

        domains = self.domains

        open_launch_id: None | str
        if isinstance(self.open_launch_id, UUID):
            open_launch_id = str(self.open_launch_id)
        else:
            open_launch_id = self.open_launch_id

        agreement_version = self.agreement_version

        agreement_text = self.agreement_text

        agreement_client_text = self.agreement_client_text

        agreement_language = self.agreement_language

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "eligible": eligible,
                "visible": visible,
                "reason_code": reason_code,
                "domain": domain,
                "domains": domains,
                "open_launch_id": open_launch_id,
                "agreement_version": agreement_version,
                "agreement_text": agreement_text,
                "agreement_client_text": agreement_client_text,
                "agreement_language": agreement_language,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        eligible = d.pop("eligible")

        visible = d.pop("visible")

        reason_code = LaunchReasonCode(d.pop("reason_code"))

        domain = d.pop("domain")

        domains = cast(list[str], d.pop("domains"))

        def _parse_open_launch_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                open_launch_id_type_0 = UUID(data)

                return open_launch_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        open_launch_id = _parse_open_launch_id(d.pop("open_launch_id"))

        agreement_version = d.pop("agreement_version")

        agreement_text = d.pop("agreement_text")

        agreement_client_text = d.pop("agreement_client_text")

        agreement_language = d.pop("agreement_language")

        launch_eligibility = cls(
            eligible=eligible,
            visible=visible,
            reason_code=reason_code,
            domain=domain,
            domains=domains,
            open_launch_id=open_launch_id,
            agreement_version=agreement_version,
            agreement_text=agreement_text,
            agreement_client_text=agreement_client_text,
            agreement_language=agreement_language,
        )

        launch_eligibility.additional_properties = d
        return launch_eligibility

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
