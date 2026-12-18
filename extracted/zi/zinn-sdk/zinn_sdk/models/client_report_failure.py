from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.client_report_failure_params import ClientReportFailureParams


T = TypeVar("T", bound="ClientReportFailure")


@_attrs_define
class ClientReportFailure:
    """
    Attributes:
        key (str): A refusal key the screen renders in the reader's language.
        params (ClientReportFailureParams):
        message (str): The English sentence, for a caller with no catalogue.
    """

    key: str
    params: ClientReportFailureParams
    message: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        params = self.params.to_dict()

        message = self.message

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "params": params,
                "message": message,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.client_report_failure_params import ClientReportFailureParams  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        params = ClientReportFailureParams.from_dict(d.pop("params"))

        message = d.pop("message")

        client_report_failure = cls(
            key=key,
            params=params,
            message=message,
        )

        client_report_failure.additional_properties = d
        return client_report_failure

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
