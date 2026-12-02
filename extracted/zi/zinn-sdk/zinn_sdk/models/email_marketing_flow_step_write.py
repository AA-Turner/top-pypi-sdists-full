from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_flow_step_write_template import EmailMarketingFlowStepWriteTemplate
from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingFlowStepWrite")


@_attrs_define
class EmailMarketingFlowStepWrite:
    """
    Attributes:
        subject (str):
        delay_minutes (int | Unset):
        preheader (str | Unset):
        html (str | Unset):
        text (str | Unset):
        template (EmailMarketingFlowStepWriteTemplate | Unset):
    """

    subject: str
    delay_minutes: int | Unset = UNSET
    preheader: str | Unset = UNSET
    html: str | Unset = UNSET
    text: str | Unset = UNSET
    template: EmailMarketingFlowStepWriteTemplate | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        subject = self.subject

        delay_minutes = self.delay_minutes

        preheader = self.preheader

        html = self.html

        text = self.text

        template: str | Unset = UNSET
        if not isinstance(self.template, Unset):
            template = self.template.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "subject": subject,
            }
        )
        if delay_minutes is not UNSET:
            field_dict["delay_minutes"] = delay_minutes
        if preheader is not UNSET:
            field_dict["preheader"] = preheader
        if html is not UNSET:
            field_dict["html"] = html
        if text is not UNSET:
            field_dict["text"] = text
        if template is not UNSET:
            field_dict["template"] = template

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        subject = d.pop("subject")

        delay_minutes = d.pop("delay_minutes", UNSET)

        preheader = d.pop("preheader", UNSET)

        html = d.pop("html", UNSET)

        text = d.pop("text", UNSET)

        _template = d.pop("template", UNSET)
        template: EmailMarketingFlowStepWriteTemplate | Unset
        if isinstance(_template, Unset):
            template = UNSET
        else:
            template = EmailMarketingFlowStepWriteTemplate(_template)

        email_marketing_flow_step_write = cls(
            subject=subject,
            delay_minutes=delay_minutes,
            preheader=preheader,
            html=html,
            text=text,
            template=template,
        )

        email_marketing_flow_step_write.additional_properties = d
        return email_marketing_flow_step_write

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
