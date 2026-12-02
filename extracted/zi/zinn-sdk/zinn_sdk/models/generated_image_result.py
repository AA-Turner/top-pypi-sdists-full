from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.generated_image import GeneratedImage


T = TypeVar("T", bound="GeneratedImageResult")


@_attrs_define
class GeneratedImageResult:
    """
    Attributes:
        data (list[GeneratedImage]):
        unmet (list[str] | Unset): What the chosen provider could not honour, in words for the customer. ⛔ Present and
            empty rather than absent when everything was honoured, so a client can tell "nothing was dropped" from "this
            response predates the field".
        body_html (str | Unset): The post body with the generated images' placeholders written into it.
    """

    data: list[GeneratedImage]
    unmet: list[str] | Unset = UNSET
    body_html: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        unmet: list[str] | Unset = UNSET
        if not isinstance(self.unmet, Unset):
            unmet = self.unmet

        body_html = self.body_html

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
            }
        )
        if unmet is not UNSET:
            field_dict["unmet"] = unmet
        if body_html is not UNSET:
            field_dict["body_html"] = body_html

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.generated_image import GeneratedImage  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = GeneratedImage.from_dict(data_item_data)

            data.append(data_item)

        unmet = cast(list[str], d.pop("unmet", UNSET))

        body_html = d.pop("body_html", UNSET)

        generated_image_result = cls(
            data=data,
            unmet=unmet,
            body_html=body_html,
        )

        generated_image_result.additional_properties = d
        return generated_image_result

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
