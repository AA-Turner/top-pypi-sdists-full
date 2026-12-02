from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="DomainDnssecDsRecordsItem")


@_attrs_define
class DomainDnssecDsRecordsItem:
    """
    Attributes:
        key_tag (int):
        algorithm (int):
        digest_type (int):
        digest (str):
        text (str): key tag, algorithm, digest type, digest: the form registrars take.
    """

    key_tag: int
    algorithm: int
    digest_type: int
    digest: str
    text: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key_tag = self.key_tag

        algorithm = self.algorithm

        digest_type = self.digest_type

        digest = self.digest

        text = self.text

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key_tag": key_tag,
                "algorithm": algorithm,
                "digest_type": digest_type,
                "digest": digest,
                "text": text,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key_tag = d.pop("key_tag")

        algorithm = d.pop("algorithm")

        digest_type = d.pop("digest_type")

        digest = d.pop("digest")

        text = d.pop("text")

        domain_dnssec_ds_records_item = cls(
            key_tag=key_tag,
            algorithm=algorithm,
            digest_type=digest_type,
            digest=digest,
            text=text,
        )

        domain_dnssec_ds_records_item.additional_properties = d
        return domain_dnssec_ds_records_item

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
