from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mail_forwarder_kind import MailForwarderKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="MailForwarderCreate")


@_attrs_define
class MailForwarderCreate:
    """
    Attributes:
        targets (list[str]):
        source (str | Unset): Required for `mailbox`; ignored for `catchall`/`wildcard`. The part before the `@`
            (`info`), or a full address on this service's own domain (`info@example.com`, taken as `info`). A full address
            on any other domain is refused `422` naming `source`.
        kind (MailForwarderKind | Unset): `mailbox` forwards one address; `catchall` takes anything not otherwise
            matched at the domain; `wildcard` forwards the whole domain to another one.
    """

    targets: list[str]
    source: str | Unset = UNSET
    kind: MailForwarderKind | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        targets = self.targets

        source = self.source

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "targets": targets,
            }
        )
        if source is not UNSET:
            field_dict["source"] = source
        if kind is not UNSET:
            field_dict["kind"] = kind

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        targets = cast(list[str], d.pop("targets"))

        source = d.pop("source", UNSET)

        _kind = d.pop("kind", UNSET)
        kind: MailForwarderKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = MailForwarderKind(_kind)

        mail_forwarder_create = cls(
            targets=targets,
            source=source,
            kind=kind,
        )

        mail_forwarder_create.additional_properties = d
        return mail_forwarder_create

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
