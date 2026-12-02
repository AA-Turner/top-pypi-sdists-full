from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_account_holds_site import SeoAccountHoldsSite


T = TypeVar("T", bound="SeoAccountHolds")


@_attrs_define
class SeoAccountHolds:
    """
    Attributes:
        site (SeoAccountHoldsSite): This site's products held for want of credit, and since when.
        org_held_since (datetime.datetime | None):
        needed_micros (int): What the held work needed when it was held.
    """

    site: SeoAccountHoldsSite
    org_held_since: datetime.datetime | None
    needed_micros: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site = self.site.to_dict()

        org_held_since: None | str
        if isinstance(self.org_held_since, datetime.datetime):
            org_held_since = self.org_held_since.isoformat()
        else:
            org_held_since = self.org_held_since

        needed_micros = self.needed_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site": site,
                "org_held_since": org_held_since,
                "needed_micros": needed_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_account_holds_site import SeoAccountHoldsSite  # noqa: PLC0415

        d = dict(src_dict)
        site = SeoAccountHoldsSite.from_dict(d.pop("site"))

        def _parse_org_held_since(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                org_held_since_type_0 = datetime.datetime.fromisoformat(data)

                return org_held_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        org_held_since = _parse_org_held_since(d.pop("org_held_since"))

        needed_micros = d.pop("needed_micros")

        seo_account_holds = cls(
            site=site,
            org_held_since=org_held_since,
            needed_micros=needed_micros,
        )

        seo_account_holds.additional_properties = d
        return seo_account_holds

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
