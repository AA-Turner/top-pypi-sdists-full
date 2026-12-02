from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.included_domain_release_source import IncludedDomainReleaseSource
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.included_domain_release_release import IncludedDomainReleaseRelease


T = TypeVar("T", bound="IncludedDomainRelease")


@_attrs_define
class IncludedDomainRelease:
    """The 12-month stay term on a domain claimed free with a yearly plan (P1-102) or transferred in free (P6d-035).

    Attributes:
        fqdn (str):
        included (bool): True when the domain came free (claimed or transferred in).
        locked (bool): True while it may not leave without paying.
        locked_until (datetime.datetime | Unset):
        release (IncludedDomainReleaseRelease | Unset):
        released (bool | Unset): True once the release price was paid.
        source (IncludedDomainReleaseSource | Unset): Only when `included` is true: `included` = claimed free with a
            yearly plan, the release price is its normal first-year price; `transfer` = transferred in free (P6d-035), the
            release price is the transfer fee the free-transfer offer covered, and the term is the one stated when the
            transfer was ordered (12 months).
    """

    fqdn: str
    included: bool
    locked: bool
    locked_until: datetime.datetime | Unset = UNSET
    release: IncludedDomainReleaseRelease | Unset = UNSET
    released: bool | Unset = UNSET
    source: IncludedDomainReleaseSource | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        fqdn = self.fqdn

        included = self.included

        locked = self.locked

        locked_until: str | Unset = UNSET
        if not isinstance(self.locked_until, Unset):
            locked_until = self.locked_until.isoformat()

        release: dict[str, Any] | Unset = UNSET
        if not isinstance(self.release, Unset):
            release = self.release.to_dict()

        released = self.released

        source: str | Unset = UNSET
        if not isinstance(self.source, Unset):
            source = self.source.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "fqdn": fqdn,
                "included": included,
                "locked": locked,
            }
        )
        if locked_until is not UNSET:
            field_dict["locked_until"] = locked_until
        if release is not UNSET:
            field_dict["release"] = release
        if released is not UNSET:
            field_dict["released"] = released
        if source is not UNSET:
            field_dict["source"] = source

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.included_domain_release_release import IncludedDomainReleaseRelease  # noqa: PLC0415

        d = dict(src_dict)
        fqdn = d.pop("fqdn")

        included = d.pop("included")

        locked = d.pop("locked")

        _locked_until = d.pop("locked_until", UNSET)
        locked_until: datetime.datetime | Unset
        if isinstance(_locked_until, Unset):
            locked_until = UNSET
        else:
            locked_until = datetime.datetime.fromisoformat(_locked_until)

        _release = d.pop("release", UNSET)
        release: IncludedDomainReleaseRelease | Unset
        if isinstance(_release, Unset):
            release = UNSET
        else:
            release = IncludedDomainReleaseRelease.from_dict(_release)

        released = d.pop("released", UNSET)

        _source = d.pop("source", UNSET)
        source: IncludedDomainReleaseSource | Unset
        if isinstance(_source, Unset):
            source = UNSET
        else:
            source = IncludedDomainReleaseSource(_source)

        included_domain_release = cls(
            fqdn=fqdn,
            included=included,
            locked=locked,
            locked_until=locked_until,
            release=release,
            released=released,
            source=source,
        )

        included_domain_release.additional_properties = d
        return included_domain_release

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
