from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeSshKeyCreateRequest")


@_attrs_define
class ComputeSshKeyCreateRequest:
    """
    Attributes:
        name (str): What to call it. Unique within the organisation.
        public_key (str): The **public** half — the one-line file ending `.pub`. ⛔ A private key is refused `422` with a
            sentence telling the customer to treat it as compromised and rotate it, rather than quietly stripped.
    """

    name: str
    public_key: str

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        public_key = self.public_key

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "public_key": public_key,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        public_key = d.pop("public_key")

        compute_ssh_key_create_request = cls(
            name=name,
            public_key=public_key,
        )

        return compute_ssh_key_create_request
