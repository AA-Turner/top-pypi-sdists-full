from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.privacy_request import PrivacyRequest


T = TypeVar("T", bound="PrivacyErasureState")


@_attrs_define
class PrivacyErasureState:
    """
    Attributes:
        request (None | PrivacyRequest):
        cooling_off_days (int):
    """

    request: None | PrivacyRequest
    cooling_off_days: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.privacy_request import PrivacyRequest  # noqa: PLC0415

        request: dict[str, Any] | None
        if isinstance(self.request, PrivacyRequest):
            request = self.request.to_dict()
        else:
            request = self.request

        cooling_off_days = self.cooling_off_days

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "request": request,
                "cooling_off_days": cooling_off_days,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.privacy_request import PrivacyRequest  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_request(data: object) -> None | PrivacyRequest:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                request_type_0 = PrivacyRequest.from_dict(data)

                return request_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PrivacyRequest, data)

        request = _parse_request(d.pop("request"))

        cooling_off_days = d.pop("cooling_off_days")

        privacy_erasure_state = cls(
            request=request,
            cooling_off_days=cooling_off_days,
        )

        privacy_erasure_state.additional_properties = d
        return privacy_erasure_state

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
