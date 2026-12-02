from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_content_run_kind import SeoContentRunKind
from ..models.seo_content_run_status import SeoContentRunStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_content_run_images_item import SeoContentRunImagesItem
    from ..models.seo_content_run_result import SeoContentRunResult


T = TypeVar("T", bound="SeoContentRun")


@_attrs_define
class SeoContentRun:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (SeoContentRunKind):
        status (SeoContentRunStatus):
        units (int):
        price_micros (int):
        charged_micros (int):
        refunded_micros (int):
        currency (str):  Example: USD.
        result (SeoContentRunResult): Originality: `phrases` [{phrase, answered, copies [{url, domain, title, snippet}],
            own}], `answered`, `found_elsewhere`, `original_percent`. Image: `mime`.
        error (str):
        created_at (datetime.datetime):
        images (list[SeoContentRunImagesItem] | Unset):
        finished_at (datetime.datetime | None | Unset):
    """

    id: UUID
    kind: SeoContentRunKind
    status: SeoContentRunStatus
    units: int
    price_micros: int
    charged_micros: int
    refunded_micros: int
    currency: str
    result: SeoContentRunResult
    error: str
    created_at: datetime.datetime
    images: list[SeoContentRunImagesItem] | Unset = UNSET
    finished_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        status = self.status.value

        units = self.units

        price_micros = self.price_micros

        charged_micros = self.charged_micros

        refunded_micros = self.refunded_micros

        currency = self.currency

        result = self.result.to_dict()

        error = self.error

        created_at = self.created_at.isoformat()

        images: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.images, Unset):
            images = []
            for images_item_data in self.images:
                images_item = images_item_data.to_dict()
                images.append(images_item)

        finished_at: None | str | Unset
        if isinstance(self.finished_at, Unset):
            finished_at = UNSET
        elif isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "status": status,
                "units": units,
                "price_micros": price_micros,
                "charged_micros": charged_micros,
                "refunded_micros": refunded_micros,
                "currency": currency,
                "result": result,
                "error": error,
                "created_at": created_at,
            }
        )
        if images is not UNSET:
            field_dict["images"] = images
        if finished_at is not UNSET:
            field_dict["finished_at"] = finished_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_content_run_images_item import SeoContentRunImagesItem  # noqa: PLC0415
        from ..models.seo_content_run_result import SeoContentRunResult  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = SeoContentRunKind(d.pop("kind"))

        status = SeoContentRunStatus(d.pop("status"))

        units = d.pop("units")

        price_micros = d.pop("price_micros")

        charged_micros = d.pop("charged_micros")

        refunded_micros = d.pop("refunded_micros")

        currency = d.pop("currency")

        result = SeoContentRunResult.from_dict(d.pop("result"))

        error = d.pop("error")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        _images = d.pop("images", UNSET)
        images: list[SeoContentRunImagesItem] | Unset = UNSET
        if _images is not UNSET:
            images = []
            for images_item_data in _images:
                images_item = SeoContentRunImagesItem.from_dict(images_item_data)

                images.append(images_item)

        def _parse_finished_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        finished_at = _parse_finished_at(d.pop("finished_at", UNSET))

        seo_content_run = cls(
            id=id,
            kind=kind,
            status=status,
            units=units,
            price_micros=price_micros,
            charged_micros=charged_micros,
            refunded_micros=refunded_micros,
            currency=currency,
            result=result,
            error=error,
            created_at=created_at,
            images=images,
            finished_at=finished_at,
        )

        seo_content_run.additional_properties = d
        return seo_content_run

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
