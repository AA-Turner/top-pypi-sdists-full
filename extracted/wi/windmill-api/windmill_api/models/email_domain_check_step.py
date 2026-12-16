from typing import Any, Dict, List, Type, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_domain_check_step_status import EmailDomainCheckStepStatus

T = TypeVar("T", bound="EmailDomainCheckStep")


@_attrs_define
class EmailDomainCheckStep:
    """
    Attributes:
        label (str):
        status (EmailDomainCheckStepStatus):
        message (str):
    """

    label: str
    status: EmailDomainCheckStepStatus
    message: str
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        label = self.label
        status = self.status.value

        message = self.message

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "label": label,
                "status": status,
                "message": message,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        label = d.pop("label")

        status = EmailDomainCheckStepStatus(d.pop("status"))

        message = d.pop("message")

        email_domain_check_step = cls(
            label=label,
            status=status,
            message=message,
        )

        email_domain_check_step.additional_properties = d
        return email_domain_check_step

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
