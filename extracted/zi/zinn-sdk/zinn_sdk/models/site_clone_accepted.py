from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site import Site
    from ..models.site_clone import SiteClone


T = TypeVar("T", bound="SiteCloneAccepted")


@_attrs_define
class SiteCloneAccepted:
    """
    Attributes:
        site (Site):
        clone (SiteClone):
    """

    site: Site
    clone: SiteClone
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site = self.site.to_dict()

        clone = self.clone.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site": site,
                "clone": clone,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site import Site  # noqa: PLC0415
        from ..models.site_clone import SiteClone  # noqa: PLC0415

        d = dict(src_dict)
        site = Site.from_dict(d.pop("site"))

        clone = SiteClone.from_dict(d.pop("clone"))

        site_clone_accepted = cls(
            site=site,
            clone=clone,
        )

        site_clone_accepted.additional_properties = d
        return site_clone_accepted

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
