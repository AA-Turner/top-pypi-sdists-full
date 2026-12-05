from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.cdn_edge_placement_reason_type_1 import CdnEdgePlacementReasonType1
from ..models.cdn_edge_placement_reason_type_2_type_1 import CdnEdgePlacementReasonType2Type1
from ..models.cdn_edge_placement_reason_type_3_type_1 import CdnEdgePlacementReasonType3Type1
from ..models.cdn_edge_placement_state import CdnEdgePlacementState

T = TypeVar("T", bound="CdnEdgePlacement")


@_attrs_define
class CdnEdgePlacement:
    """s1014 CDNDNS r19 (2026-11-29). Whether our edge was placed in front of a site. Never carries the vendor's name or
    its own error text (§2.57).

        Attributes:
            state (CdnEdgePlacementState): `removed` (DAY-0927) — our edge was in front, and it was taken down because the
                domain no longer points at us; it is re-created when the domain points back. `off` — no CDN tier (or no CDN row
                yet). `pending` — a tier is set and placement has not been tried yet. `placed` — an edge exists (a zone, or the
                customer's own edge on `passthrough`). `never_placed` — placement was tried and nothing landed; the site is
                served directly from its server. See `reason`.
            reason (CdnEdgePlacementReasonType1 | CdnEdgePlacementReasonType2Type1 | CdnEdgePlacementReasonType3Type1 |
                None): `domain_moved_away` is set only on `removed`. The others are set only on `never_placed`.
                `domain_not_registered` — no domain registry knows the domain yet: register it, or point it to us, and the edge
                is placed once it reaches us. `provider_refused` — the CDN network refused this domain. `waiting` — the edge
                waits on something on our side (an origin hostname, a spend cap, a zone that can only activate on its own
                nameservers). `earlier_attempt_failed` — an earlier attempt to place the edge failed or was rolled back, and
                nothing retries on its own: support has to look at it.
    """

    state: CdnEdgePlacementState
    reason: CdnEdgePlacementReasonType1 | CdnEdgePlacementReasonType2Type1 | CdnEdgePlacementReasonType3Type1 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        reason: None | str
        if isinstance(self.reason, CdnEdgePlacementReasonType1):
            reason = self.reason.value
        elif isinstance(self.reason, CdnEdgePlacementReasonType2Type1):
            reason = self.reason.value
        elif isinstance(self.reason, CdnEdgePlacementReasonType3Type1):
            reason = self.reason.value
        else:
            reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        state = CdnEdgePlacementState(d.pop("state"))

        def _parse_reason(
            data: object,
        ) -> CdnEdgePlacementReasonType1 | CdnEdgePlacementReasonType2Type1 | CdnEdgePlacementReasonType3Type1 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_1 = CdnEdgePlacementReasonType1(data)

                return reason_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_2_type_1 = CdnEdgePlacementReasonType2Type1(data)

                return reason_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_3_type_1 = CdnEdgePlacementReasonType3Type1(data)

                return reason_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                CdnEdgePlacementReasonType1
                | CdnEdgePlacementReasonType2Type1
                | CdnEdgePlacementReasonType3Type1
                | None,
                data,
            )

        reason = _parse_reason(d.pop("reason"))

        cdn_edge_placement = cls(
            state=state,
            reason=reason,
        )

        cdn_edge_placement.additional_properties = d
        return cdn_edge_placement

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
