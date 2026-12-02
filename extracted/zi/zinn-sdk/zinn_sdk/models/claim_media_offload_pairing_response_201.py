from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ClaimMediaOffloadPairingResponse201")


@_attrs_define
class ClaimMediaOffloadPairingResponse201:
    """
    Attributes:
        token (str): Shown once and never again. Stored by us only as a SHA-256 hash.
        site_id (UUID):
        prefix (str): The key prefix this site's objects live under.
        rewrite_urls (bool):
        delete_local (bool):
        public_base_url (str | Unset): Where a rewritten media URL points. Empty when the bucket is private, in which
            case the plugin must not rewrite anything.
    """

    token: str
    site_id: UUID
    prefix: str
    rewrite_urls: bool
    delete_local: bool
    public_base_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        token = self.token

        site_id = str(self.site_id)

        prefix = self.prefix

        rewrite_urls = self.rewrite_urls

        delete_local = self.delete_local

        public_base_url = self.public_base_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "token": token,
                "site_id": site_id,
                "prefix": prefix,
                "rewrite_urls": rewrite_urls,
                "delete_local": delete_local,
            }
        )
        if public_base_url is not UNSET:
            field_dict["public_base_url"] = public_base_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        token = d.pop("token")

        site_id = UUID(d.pop("site_id"))

        prefix = d.pop("prefix")

        rewrite_urls = d.pop("rewrite_urls")

        delete_local = d.pop("delete_local")

        public_base_url = d.pop("public_base_url", UNSET)

        claim_media_offload_pairing_response_201 = cls(
            token=token,
            site_id=site_id,
            prefix=prefix,
            rewrite_urls=rewrite_urls,
            delete_local=delete_local,
            public_base_url=public_base_url,
        )

        claim_media_offload_pairing_response_201.additional_properties = d
        return claim_media_offload_pairing_response_201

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
