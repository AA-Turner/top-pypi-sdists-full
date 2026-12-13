from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.publisher_application_proof_dns_txt import PublisherApplicationProofDnsTxt
    from ..models.publisher_application_proof_file import PublisherApplicationProofFile


T = TypeVar("T", bound="PublisherApplicationProof")


@_attrs_define
class PublisherApplicationProof:
    """
    Attributes:
        dns_txt (PublisherApplicationProofDnsTxt):
        file (PublisherApplicationProofFile):
    """

    dns_txt: PublisherApplicationProofDnsTxt
    file: PublisherApplicationProofFile
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        dns_txt = self.dns_txt.to_dict()

        file = self.file.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "dns_txt": dns_txt,
                "file": file,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.publisher_application_proof_dns_txt import PublisherApplicationProofDnsTxt  # noqa: PLC0415
        from ..models.publisher_application_proof_file import PublisherApplicationProofFile  # noqa: PLC0415

        d = dict(src_dict)
        dns_txt = PublisherApplicationProofDnsTxt.from_dict(d.pop("dns_txt"))

        file = PublisherApplicationProofFile.from_dict(d.pop("file"))

        publisher_application_proof = cls(
            dns_txt=dns_txt,
            file=file,
        )

        publisher_application_proof.additional_properties = d
        return publisher_application_proof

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
