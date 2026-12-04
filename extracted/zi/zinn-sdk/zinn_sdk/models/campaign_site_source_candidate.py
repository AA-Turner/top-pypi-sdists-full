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
        key (str | Unset): What this candidate reads: the table, or `table:value` for a filtered read. Distinct per
            candidate (two plugins can share `posts`).
        counted (bool | Unset): False when `rows` is not a count of what would be read (a filtered read).
        known_id (None | str | Unset): A known plugin source's stable id without the table prefix (`users`,
            `posts:flamingo_inbound`); the dashboard shows a translated plugin and form name for it. Null for a custom
            table.
        rows_exact (bool | Unset): True when `rows` is an exact count (a table under 10,000 rows, counted with a capped
            read); false when it is the database's own estimate (a large table, or the count budget ran out), shown as
            "about".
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
    key: str | Unset = UNSET
    counted: bool | Unset = UNSET
    known_id: None | str | Unset = UNSET
    rows_exact: bool | Unset = UNSET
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

        key = self.key

        counted = self.counted

        known_id: None | str | Unset
        if isinstance(self.known_id, Unset):
            known_id = UNSET
        else:
            known_id = self.known_id

        rows_exact = self.rows_exact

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
        if key is not UNSET:
            field_dict["key"] = key
        if counted is not UNSET:
            field_dict["counted"] = counted
        if known_id is not UNSET:
            field_dict["known_id"] = known_id
        if rows_exact is not UNSET:
            field_dict["rows_exact"] = rows_exact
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

        key = d.pop("key", UNSET)

        counted = d.pop("counted", UNSET)

        def _parse_known_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        known_id = _parse_known_id(d.pop("known_id", UNSET))

        rows_exact = d.pop("rows_exact", UNSET)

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
            key=key,
            counted=counted,
            known_id=known_id,
            rows_exact=rows_exact,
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
