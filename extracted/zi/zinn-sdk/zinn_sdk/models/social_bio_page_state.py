from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.social_bio_page import SocialBioPage


T = TypeVar("T", bound="SocialBioPageState")


@_attrs_define
class SocialBioPageState:
    """
    Attributes:
        page (None | SocialBioPage):
    """

    page: None | SocialBioPage
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.social_bio_page import SocialBioPage  # noqa: PLC0415

        page: dict[str, Any] | None
        if isinstance(self.page, SocialBioPage):
            page = self.page.to_dict()
        else:
            page = self.page

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "page": page,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_bio_page import SocialBioPage  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_page(data: object) -> None | SocialBioPage:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                page_type_1 = SocialBioPage.from_dict(data)

                return page_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SocialBioPage, data)

        page = _parse_page(d.pop("page"))

        social_bio_page_state = cls(
            page=page,
        )

        social_bio_page_state.additional_properties = d
        return social_bio_page_state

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
