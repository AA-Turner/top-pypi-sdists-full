from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_storage_refusal_params import SiteStorageRefusalParams


T = TypeVar("T", bound="SiteStorageRefusal")


@_attrs_define
class SiteStorageRefusal:
    """Why something cannot be done: the English `message` (for an SDK or CLI) and the catalogue `key` plus `params` the
    dashboard renders in the reader's language.

        Attributes:
            message (str):
            key (str):  Example: refusal.storage.boxFull.
            params (SiteStorageRefusalParams):
    """

    message: str
    key: str
    params: SiteStorageRefusalParams

    def to_dict(self) -> dict[str, Any]:
        message = self.message

        key = self.key

        params = self.params.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "message": message,
                "key": key,
                "params": params,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_storage_refusal_params import SiteStorageRefusalParams  # noqa: PLC0415

        d = dict(src_dict)
        message = d.pop("message")

        key = d.pop("key")

        params = SiteStorageRefusalParams.from_dict(d.pop("params"))

        site_storage_refusal = cls(
            message=message,
            key=key,
            params=params,
        )

        return site_storage_refusal
