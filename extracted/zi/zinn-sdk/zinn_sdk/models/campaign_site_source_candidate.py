from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.campaign_site_source_candidate_kind import CampaignSiteSourceCandidateKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.campaign_site_source_mapping import CampaignSiteSourceMapping


T = TypeVar("T", bound="CampaignSiteSourceCandidate")


@_attrs_define
class CampaignSiteSourceCandidate:
    """
    Attributes:
        table (str):
        kind (CampaignSiteSourceCandidateKind):
        label (str):
        known (bool): A table we recognise (WordPress, WooCommerce, a form plugin).
        rows (int):
        score (int):
        mapping (CampaignSiteSourceMapping): Which table and columns of the site hold the people. `id` and either
            `email` or `json` are required; `json_*` name keys inside the JSON column; `eav` joins a key/value table
            (Gravity Forms). Every identifier is checked against the site's real schema.
        columns (list[str]):
        ai (bool | Unset): Suggested by Ask AI (suggestions only).
    """

    table: str
    kind: CampaignSiteSourceCandidateKind
    label: str
    known: bool
    rows: int
    score: int
    mapping: CampaignSiteSourceMapping
    columns: list[str]
    ai: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        table = self.table

        kind = self.kind.value

        label = self.label

        known = self.known

        rows = self.rows

        score = self.score

        mapping = self.mapping.to_dict()

        columns = self.columns

        ai = self.ai

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "table": table,
                "kind": kind,
                "label": label,
                "known": known,
                "rows": rows,
                "score": score,
                "mapping": mapping,
                "columns": columns,
            }
        )
        if ai is not UNSET:
            field_dict["ai"] = ai

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.campaign_site_source_mapping import CampaignSiteSourceMapping  # noqa: PLC0415

        d = dict(src_dict)
        table = d.pop("table")

        kind = CampaignSiteSourceCandidateKind(d.pop("kind"))

        label = d.pop("label")

        known = d.pop("known")

        rows = d.pop("rows")

        score = d.pop("score")

        mapping = CampaignSiteSourceMapping.from_dict(d.pop("mapping"))

        columns = cast(list[str], d.pop("columns"))

        ai = d.pop("ai", UNSET)

        campaign_site_source_candidate = cls(
            table=table,
            kind=kind,
            label=label,
            known=known,
            rows=rows,
            score=score,
            mapping=mapping,
            columns=columns,
            ai=ai,
        )

        campaign_site_source_candidate.additional_properties = d
        return campaign_site_source_candidate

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
