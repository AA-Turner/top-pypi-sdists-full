from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_ask_fact_kind import AdsAskFactKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_ask_fact_figures import AdsAskFactFigures
    from ..models.ads_ask_fact_fix import AdsAskFactFix


T = TypeVar("T", bound="AdsAskFact")


@_attrs_define
class AdsAskFact:
    """One cited fact. `kind`: `account`, `day`, `campaign`, `keyword`, `search_term`, `findings`, `pending`; `figures` are
    the strings shown (money with its currency code, truncated to the currency's minor unit).

        Attributes:
            id (str):
            kind (AdsAskFactKind):
            connection_id (UUID):
            figures (AdsAskFactFigures):
            fix (AdsAskFactFix | Unset):
    """

    id: str
    kind: AdsAskFactKind
    connection_id: UUID
    figures: AdsAskFactFigures
    fix: AdsAskFactFix | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        kind = self.kind.value

        connection_id = str(self.connection_id)

        figures = self.figures.to_dict()

        fix: dict[str, Any] | Unset = UNSET
        if not isinstance(self.fix, Unset):
            fix = self.fix.to_dict()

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
        if fix is not UNSET:
            field_dict["fix"] = fix

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_ask_fact_figures import AdsAskFactFigures  # noqa: PLC0415
        from ..models.ads_ask_fact_fix import AdsAskFactFix  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        kind = AdsAskFactKind(d.pop("kind"))

        connection_id = UUID(d.pop("connection_id"))

        figures = AdsAskFactFigures.from_dict(d.pop("figures"))

        _fix = d.pop("fix", UNSET)
        fix: AdsAskFactFix | Unset
        if isinstance(_fix, Unset):
            fix = UNSET
        else:
            fix = AdsAskFactFix.from_dict(_fix)

        ads_ask_fact = cls(
            id=id,
            kind=kind,
            connection_id=connection_id,
            figures=figures,
            fix=fix,
        )

        ads_ask_fact.additional_properties = d
        return ads_ask_fact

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
