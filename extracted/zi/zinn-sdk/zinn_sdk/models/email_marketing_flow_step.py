from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_flow_step_template import EmailMarketingFlowStepTemplate

T = TypeVar("T", bound="EmailMarketingFlowStep")


@_attrs_define
class EmailMarketingFlowStep:
    """
    Attributes:
        position (int):
        delay_minutes (int): Minutes after the previous step (after the trigger for the first).
        subject (str):
        preheader (str):
        html (str):
        text (str):
        template (EmailMarketingFlowStepTemplate):
    """

    position: int
    delay_minutes: int
    subject: str
    preheader: str
    html: str
    text: str
    template: EmailMarketingFlowStepTemplate
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        position = self.position

        delay_minutes = self.delay_minutes

        subject = self.subject

        preheader = self.preheader

        html = self.html

        text = self.text

        template = self.template.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "position": position,
                "delay_minutes": delay_minutes,
                "subject": subject,
                "preheader": preheader,
                "html": html,
                "text": text,
                "template": template,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        position = d.pop("position")

        delay_minutes = d.pop("delay_minutes")

        subject = d.pop("subject")

        preheader = d.pop("preheader")

        html = d.pop("html")

        text = d.pop("text")

        template = EmailMarketingFlowStepTemplate(d.pop("template"))

        email_marketing_flow_step = cls(
            position=position,
            delay_minutes=delay_minutes,
            subject=subject,
            preheader=preheader,
            html=html,
            text=text,
            template=template,
        )

        email_marketing_flow_step.additional_properties = d
        return email_marketing_flow_step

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
