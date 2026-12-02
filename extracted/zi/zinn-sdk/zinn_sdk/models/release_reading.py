from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.release_reading_installed import ReleaseReadingInstalled


T = TypeVar("T", bound="ReleaseReading")


@_attrs_define
class ReleaseReading:
    """The release watch's latest reading of one component. `blind: true` means the watch could not look (an unreadable
    feed, a box that reported nothing) — never "nothing due".

        Attributes:
            component (str):
            source (str):
            latest (str): The newest released version we can install.
            label (str): The release as the notices name it, with the vendor pack and our SHA-256 prefix, e.g. `LiteSpeed
                6.3.7 B5 (pack 13:03Z, sha bf3675f7)`.
            vendor_latest (str):
            installed (ReleaseReadingInstalled):
            due_hosts (list[str]):
            blind (bool):
            detail (str):
            rolls_by_train (bool):
            read_at (datetime.datetime | None):
    """

    component: str
    source: str
    latest: str
    label: str
    vendor_latest: str
    installed: ReleaseReadingInstalled
    due_hosts: list[str]
    blind: bool
    detail: str
    rolls_by_train: bool
    read_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        component = self.component

        source = self.source

        latest = self.latest

        label = self.label

        vendor_latest = self.vendor_latest

        installed = self.installed.to_dict()

        due_hosts = self.due_hosts

        blind = self.blind

        detail = self.detail

        rolls_by_train = self.rolls_by_train

        read_at: None | str
        if isinstance(self.read_at, datetime.datetime):
            read_at = self.read_at.isoformat()
        else:
            read_at = self.read_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "component": component,
                "source": source,
                "latest": latest,
                "label": label,
                "vendor_latest": vendor_latest,
                "installed": installed,
                "due_hosts": due_hosts,
                "blind": blind,
                "detail": detail,
                "rolls_by_train": rolls_by_train,
                "read_at": read_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.release_reading_installed import ReleaseReadingInstalled  # noqa: PLC0415

        d = dict(src_dict)
        component = d.pop("component")

        source = d.pop("source")

        latest = d.pop("latest")

        label = d.pop("label")

        vendor_latest = d.pop("vendor_latest")

        installed = ReleaseReadingInstalled.from_dict(d.pop("installed"))

        due_hosts = cast(list[str], d.pop("due_hosts"))

        blind = d.pop("blind")

        detail = d.pop("detail")

        rolls_by_train = d.pop("rolls_by_train")

        def _parse_read_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                read_at_type_0 = datetime.datetime.fromisoformat(data)

                return read_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        read_at = _parse_read_at(d.pop("read_at"))

        release_reading = cls(
            component=component,
            source=source,
            latest=latest,
            label=label,
            vendor_latest=vendor_latest,
            installed=installed,
            due_hosts=due_hosts,
            blind=blind,
            detail=detail,
            rolls_by_train=rolls_by_train,
            read_at=read_at,
        )

        release_reading.additional_properties = d
        return release_reading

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
