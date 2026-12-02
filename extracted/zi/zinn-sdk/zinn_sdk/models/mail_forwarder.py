from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mail_forwarder_kind import MailForwarderKind

T = TypeVar("T", bound="MailForwarder")


@_attrs_define
class MailForwarder:
    """
    Attributes:
        id (str): The mail backend's identifier.
        source (str): The local part being forwarded for `mailbox`; the domain itself for `catchall`/`wildcard`.
        targets (list[str]): Where mail goes. May include the backend's reserved drop/reject targets.
        kind (MailForwarderKind): `mailbox` forwards one address; `catchall` takes anything not otherwise matched at the
            domain; `wildcard` forwards the whole domain to another one.
    """

    id: str
    source: str
    targets: list[str]
    kind: MailForwarderKind
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        source = self.source

        targets = self.targets

        kind = self.kind.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "source": source,
                "targets": targets,
                "kind": kind,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        source = d.pop("source")

        targets = cast(list[str], d.pop("targets"))

        kind = MailForwarderKind(d.pop("kind"))

        mail_forwarder = cls(
            id=id,
            source=source,
            targets=targets,
            kind=kind,
        )

        mail_forwarder.additional_properties = d
        return mail_forwarder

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
