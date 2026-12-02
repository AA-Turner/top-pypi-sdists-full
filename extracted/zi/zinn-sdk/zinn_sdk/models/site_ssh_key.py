from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteSshKey")


@_attrs_define
class SiteSshKey:
    """One authorised public key on a site's hosting package.

    Attributes:
        handle (str): The name the key is filed under, ours and the vendor's, and what `deleteSiteSshKey` addresses.
            Constrained to `[A-Za-z0-9][A-Za-z0-9._-]{0,63}`. Example: laptop-2026.
        key (str): The public key line, in full and never truncated. It is a **public** key — publishing it is what it
            is for — and a shortened one would stop a customer confirming that the key on the server is the one on their
            laptop, which is the only reason to look at this screen twice.
        algorithm (str): The key type parsed out of the line. `""` when the stored line does not parse as one of the
            algorithms we accept, which is possible for a key added at the vendor before this surface existed. Example: ssh-
            ed25519.
        comment (str): The trailing comment on the key line. Often an email address, often empty.
        managed (bool): Whether this platform wrote the key and can therefore revoke it. `false` for a key found in a
            fleet account's `authorized_keys` that was added directly on the server over an earlier SSH session. ⛔ Such a
            key is **listed** — it can open the customer's account, and a screen that enumerates what can open their account
            and silently omits one is worse than no screen — but `deleteSiteSshKey` refuses it with a sentence saying why,
            because we did not write it and cannot name it stably. Always `true` on a vendor package, which has no such
            category.
    """

    handle: str
    key: str
    algorithm: str
    comment: str
    managed: bool

    def to_dict(self) -> dict[str, Any]:
        handle = self.handle

        key = self.key

        algorithm = self.algorithm

        comment = self.comment

        managed = self.managed

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "handle": handle,
                "key": key,
                "algorithm": algorithm,
                "comment": comment,
                "managed": managed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        handle = d.pop("handle")

        key = d.pop("key")

        algorithm = d.pop("algorithm")

        comment = d.pop("comment")

        managed = d.pop("managed")

        site_ssh_key = cls(
            handle=handle,
            key=key,
            algorithm=algorithm,
            comment=comment,
            managed=managed,
        )

        return site_ssh_key
