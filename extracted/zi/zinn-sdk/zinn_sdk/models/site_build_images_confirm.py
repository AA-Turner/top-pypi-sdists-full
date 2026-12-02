from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteBuildImagesConfirm")


@_attrs_define
class SiteBuildImagesConfirm:
    """
    Attributes:
        agreed_total_usd_micros (int): The `total_usd_micros` you were quoted. Refused with `price_moved` if it no
            longer matches, and nothing is charged.
        provider (str | Unset):
        model (str | Unset):
    """

    agreed_total_usd_micros: int
    provider: str | Unset = UNSET
    model: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        agreed_total_usd_micros = self.agreed_total_usd_micros

        provider = self.provider

        model = self.model

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "agreed_total_usd_micros": agreed_total_usd_micros,
            }
        )
        if provider is not UNSET:
            field_dict["provider"] = provider
        if model is not UNSET:
            field_dict["model"] = model

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        agreed_total_usd_micros = d.pop("agreed_total_usd_micros")

        provider = d.pop("provider", UNSET)

        model = d.pop("model", UNSET)

        site_build_images_confirm = cls(
            agreed_total_usd_micros=agreed_total_usd_micros,
            provider=provider,
            model=model,
        )

        return site_build_images_confirm
