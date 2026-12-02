from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_prospecting_preview_envelope_data_status import AdsProspectingPreviewEnvelopeDataStatus

if TYPE_CHECKING:
    from ..models.ads_prospecting_plan import AdsProspectingPlan
    from ..models.ads_prospecting_preview_envelope_data_error_type_0 import AdsProspectingPreviewEnvelopeDataErrorType0


T = TypeVar("T", bound="AdsProspectingPreviewEnvelopeData")


@_attrs_define
class AdsProspectingPreviewEnvelopeData:
    """
    Attributes:
        preview_id (str):
        status (AdsProspectingPreviewEnvelopeDataStatus):
        plan (AdsProspectingPlan | None):
        error (AdsProspectingPreviewEnvelopeDataErrorType0 | None):
    """

    preview_id: str
    status: AdsProspectingPreviewEnvelopeDataStatus
    plan: AdsProspectingPlan | None
    error: AdsProspectingPreviewEnvelopeDataErrorType0 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_prospecting_plan import AdsProspectingPlan  # noqa: PLC0415
        from ..models.ads_prospecting_preview_envelope_data_error_type_0 import (
            AdsProspectingPreviewEnvelopeDataErrorType0,  # noqa: PLC0415
        )

        preview_id = self.preview_id

        status = self.status.value

        plan: dict[str, Any] | None
        if isinstance(self.plan, AdsProspectingPlan):
            plan = self.plan.to_dict()
        else:
            plan = self.plan

        error: dict[str, Any] | None
        if isinstance(self.error, AdsProspectingPreviewEnvelopeDataErrorType0):
            error = self.error.to_dict()
        else:
            error = self.error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "preview_id": preview_id,
                "status": status,
                "plan": plan,
                "error": error,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_prospecting_plan import AdsProspectingPlan  # noqa: PLC0415
        from ..models.ads_prospecting_preview_envelope_data_error_type_0 import (
            AdsProspectingPreviewEnvelopeDataErrorType0,  # noqa: PLC0415
        )

        d = dict(src_dict)
        preview_id = d.pop("preview_id")

        status = AdsProspectingPreviewEnvelopeDataStatus(d.pop("status"))

        def _parse_plan(data: object) -> AdsProspectingPlan | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                plan_type_0 = AdsProspectingPlan.from_dict(data)

                return plan_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsProspectingPlan | None, data)

        plan = _parse_plan(d.pop("plan"))

        def _parse_error(data: object) -> AdsProspectingPreviewEnvelopeDataErrorType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                error_type_0 = AdsProspectingPreviewEnvelopeDataErrorType0.from_dict(data)

                return error_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsProspectingPreviewEnvelopeDataErrorType0 | None, data)

        error = _parse_error(d.pop("error"))

        ads_prospecting_preview_envelope_data = cls(
            preview_id=preview_id,
            status=status,
            plan=plan,
            error=error,
        )

        ads_prospecting_preview_envelope_data.additional_properties = d
        return ads_prospecting_preview_envelope_data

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
