from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_translation_source_field import SiteTranslationSourceField


T = TypeVar("T", bound="SiteTranslationSourceDocument")


@_attrs_define
class SiteTranslationSourceDocument:
    """One page, post, product, term or menu on the site.

    Attributes:
        remote_id (str): The site's own identifier, never the slug — a customer who edits a title usually edits the slug
            with it, and keying on the slug would discard every finished translation of that document and pay to make them
            again. Example: 42.
        doc_type (str):  Example: product.
        fields (list[SiteTranslationSourceField]):
        url (str | Unset): Where the document lives, for the customer's screen.
    """

    remote_id: str
    doc_type: str
    fields: list[SiteTranslationSourceField]
    url: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        remote_id = self.remote_id

        doc_type = self.doc_type

        fields = []
        for fields_item_data in self.fields:
            fields_item = fields_item_data.to_dict()
            fields.append(fields_item)

        url = self.url

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "remote_id": remote_id,
                "doc_type": doc_type,
                "fields": fields,
            }
        )
        if url is not UNSET:
            field_dict["url"] = url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_translation_source_field import SiteTranslationSourceField  # noqa: PLC0415

        d = dict(src_dict)
        remote_id = d.pop("remote_id")

        doc_type = d.pop("doc_type")

        fields = []
        _fields = d.pop("fields")
        for fields_item_data in _fields:
            fields_item = SiteTranslationSourceField.from_dict(fields_item_data)

            fields.append(fields_item)

        url = d.pop("url", UNSET)

        site_translation_source_document = cls(
            remote_id=remote_id,
            doc_type=doc_type,
            fields=fields,
            url=url,
        )

        return site_translation_source_document
