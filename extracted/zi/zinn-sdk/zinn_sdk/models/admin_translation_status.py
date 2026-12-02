from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_translation_status_locales_item import AdminTranslationStatusLocalesItem
    from ..models.admin_translation_status_surfaces_item import AdminTranslationStatusSurfacesItem
    from ..models.pipeline_health import PipelineHealth
    from ..models.translation_delivery_summary import TranslationDeliverySummary
    from ..models.translation_failure_cause import TranslationFailureCause
    from ..models.translation_matrix_cell import TranslationMatrixCell


T = TypeVar("T", bound="AdminTranslationStatus")


@_attrs_define
class AdminTranslationStatus:
    """
    Attributes:
        computed_at (datetime.datetime): When these figures were built. They are refreshed every 15 minutes off the
            request path and can be up to ~30 minutes old.
        surfaces (list[AdminTranslationStatusSurfacesItem]): Coverage per surface (UI, page, KB, meta, slug, …).
        locales (list[AdminTranslationStatusLocalesItem]): Coverage per locale.
        matrix (list[TranslationMatrixCell]): The real `(locale x surface)` cross-tab. `surfaces` and `locales` above
            are its two MARGINALS, and for months the console rendered each of them as a single-column "coverage matrix" —
            so it could report the `page` surface at 99% and German at 99% and could not report whether the German pages
            were done, which is the only question anybody was asking.

            Only measured combinations appear; a pair with no rows is a genuine absence and renders as an empty cell rather
            than 928 rows of zeros.
        delivery (TranslationDeliverySummary): The two figures the console must show side by side and must never merge:
            what the engine has translated, and what a reader is served.
        pipeline (PipelineHealth):
        failure_causes (list[TranslationFailureCause]): Failed rows grouped by WHY, largest class first. `status` has a
            single word (`failed`) for what were, when this was added, four unrelated problems across 703 rows — a model
            refusing on safety grounds, an untranslated passthrough, a malformed URL slug and a provider outage — shown to
            the operator as one undifferentiated list.
    """

    computed_at: datetime.datetime
    surfaces: list[AdminTranslationStatusSurfacesItem]
    locales: list[AdminTranslationStatusLocalesItem]
    matrix: list[TranslationMatrixCell]
    delivery: TranslationDeliverySummary
    pipeline: PipelineHealth
    failure_causes: list[TranslationFailureCause]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        computed_at = self.computed_at.isoformat()

        surfaces = []
        for surfaces_item_data in self.surfaces:
            surfaces_item = surfaces_item_data.to_dict()
            surfaces.append(surfaces_item)

        locales = []
        for locales_item_data in self.locales:
            locales_item = locales_item_data.to_dict()
            locales.append(locales_item)

        matrix = []
        for matrix_item_data in self.matrix:
            matrix_item = matrix_item_data.to_dict()
            matrix.append(matrix_item)

        delivery = self.delivery.to_dict()

        pipeline = self.pipeline.to_dict()

        failure_causes = []
        for failure_causes_item_data in self.failure_causes:
            failure_causes_item = failure_causes_item_data.to_dict()
            failure_causes.append(failure_causes_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "computed_at": computed_at,
                "surfaces": surfaces,
                "locales": locales,
                "matrix": matrix,
                "delivery": delivery,
                "pipeline": pipeline,
                "failure_causes": failure_causes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_translation_status_locales_item import AdminTranslationStatusLocalesItem  # noqa: PLC0415
        from ..models.admin_translation_status_surfaces_item import AdminTranslationStatusSurfacesItem  # noqa: PLC0415
        from ..models.pipeline_health import PipelineHealth  # noqa: PLC0415
        from ..models.translation_delivery_summary import TranslationDeliverySummary  # noqa: PLC0415
        from ..models.translation_failure_cause import TranslationFailureCause  # noqa: PLC0415
        from ..models.translation_matrix_cell import TranslationMatrixCell  # noqa: PLC0415

        d = dict(src_dict)
        computed_at = datetime.datetime.fromisoformat(d.pop("computed_at"))

        surfaces = []
        _surfaces = d.pop("surfaces")
        for surfaces_item_data in _surfaces:
            surfaces_item = AdminTranslationStatusSurfacesItem.from_dict(surfaces_item_data)

            surfaces.append(surfaces_item)

        locales = []
        _locales = d.pop("locales")
        for locales_item_data in _locales:
            locales_item = AdminTranslationStatusLocalesItem.from_dict(locales_item_data)

            locales.append(locales_item)

        matrix = []
        _matrix = d.pop("matrix")
        for matrix_item_data in _matrix:
            matrix_item = TranslationMatrixCell.from_dict(matrix_item_data)

            matrix.append(matrix_item)

        delivery = TranslationDeliverySummary.from_dict(d.pop("delivery"))

        pipeline = PipelineHealth.from_dict(d.pop("pipeline"))

        failure_causes = []
        _failure_causes = d.pop("failure_causes")
        for failure_causes_item_data in _failure_causes:
            failure_causes_item = TranslationFailureCause.from_dict(failure_causes_item_data)

            failure_causes.append(failure_causes_item)

        admin_translation_status = cls(
            computed_at=computed_at,
            surfaces=surfaces,
            locales=locales,
            matrix=matrix,
            delivery=delivery,
            pipeline=pipeline,
            failure_causes=failure_causes,
        )

        admin_translation_status.additional_properties = d
        return admin_translation_status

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
