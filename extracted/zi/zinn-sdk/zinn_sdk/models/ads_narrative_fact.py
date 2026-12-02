from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_narrative_fact_kind import AdsNarrativeFactKind

if TYPE_CHECKING:
    from ..models.ads_narrative_fact_figures import AdsNarrativeFactFigures


T = TypeVar("T", bound="AdsNarrativeFact")


@_attrs_define
class AdsNarrativeFact:
    """One fact a narrative cites. `kind`: `period`, `total`, `campaign`, `anomaly`, `changes`, `forecast`; `connection_id`
    is the account for a campaign fact, else empty.

        Attributes:
            id (str):
            kind (AdsNarrativeFactKind):
            connection_id (str):
            figures (AdsNarrativeFactFigures):
    """

    id: str
    kind: AdsNarrativeFactKind
    connection_id: str
    figures: AdsNarrativeFactFigures
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        kind = self.kind.value

        connection_id = self.connection_id

        figures = self.figures.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "connection_id": connection_id,
                "figures": figures,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_narrative_fact_figures import AdsNarrativeFactFigures  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        kind = AdsNarrativeFactKind(d.pop("kind"))

        connection_id = d.pop("connection_id")

        figures = AdsNarrativeFactFigures.from_dict(d.pop("figures"))

        ads_narrative_fact = cls(
            id=id,
            kind=kind,
            connection_id=connection_id,
            figures=figures,
        )

        ads_narrative_fact.additional_properties = d
        return ads_narrative_fact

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
