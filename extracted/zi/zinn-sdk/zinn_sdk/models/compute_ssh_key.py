from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeSshKey")


@_attrs_define
class ComputeSshKey:
    """One public key an organisation has registered.

    Attributes:
        id (str): The provider's id — what an order sends in `ssh_keys`.
        name (str): What the customer calls it.
        fingerprint (str): The **provider's** fingerprint, verbatim. ⛔ Never recompute it: ours disagreeing with theirs
            is indistinguishable, on a screen, from the customer having uploaded the wrong key.
        public_key (str): The public half, as registered. The private half never reaches us.
    """

    id: str
    name: str
    fingerprint: str
    public_key: str

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        fingerprint = self.fingerprint

        public_key = self.public_key

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "name": name,
                "fingerprint": fingerprint,
                "public_key": public_key,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        fingerprint = d.pop("fingerprint")

        public_key = d.pop("public_key")

        compute_ssh_key = cls(
            id=id,
            name=name,
            fingerprint=fingerprint,
            public_key=public_key,
        )

        return compute_ssh_key
