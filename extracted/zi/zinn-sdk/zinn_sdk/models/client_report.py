from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.client_report_narrative_note_type_1 import ClientReportNarrativeNoteType1
from ..models.client_report_narrative_note_type_2_type_1 import ClientReportNarrativeNoteType2Type1
from ..models.client_report_narrative_note_type_3_type_1 import ClientReportNarrativeNoteType3Type1
from ..models.client_report_section_key import ClientReportSectionKey
from ..models.client_report_source import ClientReportSource
from ..models.client_report_state import ClientReportState

if TYPE_CHECKING:
    from ..models.client_report_failure import ClientReportFailure
    from ..models.client_report_headline import ClientReportHeadline


T = TypeVar("T", bound="ClientReport")


@_attrs_define
class ClientReport:
    """
    Attributes:
        id (UUID):
        client_id (UUID):
        client_name (str):
        period_start (datetime.date):
        period_end (datetime.date):
        locale (str):
        state (ClientReportState):
        source (ClientReportSource):
        sections (list[ClientReportSectionKey]):
        headline (list[ClientReportHeadline]):
        changes (int): How many figures moved since the previous report.
        narrative (None | str): zs-541: the report's opening in plain words, in the client's language; `null` when there
            is none.
        narrative_note (ClientReportNarrativeNoteType1 | ClientReportNarrativeNoteType2Type1 |
            ClientReportNarrativeNoteType3Type1 | None): Why there is or is not an opening (for the agency, never printed):
            no connected site covers the report, no Zinn® credit, the site may not spend credit, or the writer failed.
        failure (ClientReportFailure | None): Why a failed report failed, or why a ready one could not be e-mailed.
        share_url (None | str): `null` once revoked or expired. On the agency's own panel hostname once the edge serves
            it, our API host until then (ANS-131).
        share_expires_at (datetime.datetime | None):
        revoked (bool):
        views (int):
        emailed_at (datetime.datetime | None):
        emailed_to (list[str]):
        created_at (datetime.datetime):
        finished_at (datetime.datetime | None):
    """

    id: UUID
    client_id: UUID
    client_name: str
    period_start: datetime.date
    period_end: datetime.date
    locale: str
    state: ClientReportState
    source: ClientReportSource
    sections: list[ClientReportSectionKey]
    headline: list[ClientReportHeadline]
    changes: int
    narrative: None | str
    narrative_note: (
        ClientReportNarrativeNoteType1
        | ClientReportNarrativeNoteType2Type1
        | ClientReportNarrativeNoteType3Type1
        | None
    )
    failure: ClientReportFailure | None
    share_url: None | str
    share_expires_at: datetime.datetime | None
    revoked: bool
    views: int
    emailed_at: datetime.datetime | None
    emailed_to: list[str]
    created_at: datetime.datetime
    finished_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.client_report_failure import ClientReportFailure  # noqa: PLC0415

        id = str(self.id)

        client_id = str(self.client_id)

        client_name = self.client_name

        period_start = self.period_start.isoformat()

        period_end = self.period_end.isoformat()

        locale = self.locale

        state = self.state.value

        source = self.source.value

        sections = []
        for sections_item_data in self.sections:
            sections_item = sections_item_data.value
            sections.append(sections_item)

        headline = []
        for headline_item_data in self.headline:
            headline_item = headline_item_data.to_dict()
            headline.append(headline_item)

        changes = self.changes

        narrative: None | str
        narrative = self.narrative

        narrative_note: None | str
        if isinstance(self.narrative_note, ClientReportNarrativeNoteType1):
            narrative_note = self.narrative_note.value
        elif isinstance(self.narrative_note, ClientReportNarrativeNoteType2Type1):
            narrative_note = self.narrative_note.value
        elif isinstance(self.narrative_note, ClientReportNarrativeNoteType3Type1):
            narrative_note = self.narrative_note.value
        else:
            narrative_note = self.narrative_note

        failure: dict[str, Any] | None
        if isinstance(self.failure, ClientReportFailure):
            failure = self.failure.to_dict()
        else:
            failure = self.failure

        share_url: None | str
        share_url = self.share_url

        share_expires_at: None | str
        if isinstance(self.share_expires_at, datetime.datetime):
            share_expires_at = self.share_expires_at.isoformat()
        else:
            share_expires_at = self.share_expires_at

        revoked = self.revoked

        views = self.views

        emailed_at: None | str
        if isinstance(self.emailed_at, datetime.datetime):
            emailed_at = self.emailed_at.isoformat()
        else:
            emailed_at = self.emailed_at

        emailed_to = self.emailed_to

        created_at = self.created_at.isoformat()

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "client_id": client_id,
                "client_name": client_name,
                "period_start": period_start,
                "period_end": period_end,
                "locale": locale,
                "state": state,
                "source": source,
                "sections": sections,
                "headline": headline,
                "changes": changes,
                "narrative": narrative,
                "narrative_note": narrative_note,
                "failure": failure,
                "share_url": share_url,
                "share_expires_at": share_expires_at,
                "revoked": revoked,
                "views": views,
                "emailed_at": emailed_at,
                "emailed_to": emailed_to,
                "created_at": created_at,
                "finished_at": finished_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.client_report_failure import ClientReportFailure  # noqa: PLC0415
        from ..models.client_report_headline import ClientReportHeadline  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        client_id = UUID(d.pop("client_id"))

        client_name = d.pop("client_name")

        period_start = datetime.date.fromisoformat(d.pop("period_start"))

        period_end = datetime.date.fromisoformat(d.pop("period_end"))

        locale = d.pop("locale")

        state = ClientReportState(d.pop("state"))

        source = ClientReportSource(d.pop("source"))

        sections = []
        _sections = d.pop("sections")
        for sections_item_data in _sections:
            sections_item = ClientReportSectionKey(sections_item_data)

            sections.append(sections_item)

        headline = []
        _headline = d.pop("headline")
        for headline_item_data in _headline:
            headline_item = ClientReportHeadline.from_dict(headline_item_data)

            headline.append(headline_item)

        changes = d.pop("changes")

        def _parse_narrative(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        narrative = _parse_narrative(d.pop("narrative"))

        def _parse_narrative_note(
            data: object,
        ) -> (
            ClientReportNarrativeNoteType1
            | ClientReportNarrativeNoteType2Type1
            | ClientReportNarrativeNoteType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                narrative_note_type_1 = ClientReportNarrativeNoteType1(data)

                return narrative_note_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                narrative_note_type_2_type_1 = ClientReportNarrativeNoteType2Type1(data)

                return narrative_note_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                narrative_note_type_3_type_1 = ClientReportNarrativeNoteType3Type1(data)

                return narrative_note_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                ClientReportNarrativeNoteType1
                | ClientReportNarrativeNoteType2Type1
                | ClientReportNarrativeNoteType3Type1
                | None,
                data,
            )

        narrative_note = _parse_narrative_note(d.pop("narrative_note"))

        def _parse_failure(data: object) -> ClientReportFailure | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                failure_type_0 = ClientReportFailure.from_dict(data)

                return failure_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ClientReportFailure | None, data)

        failure = _parse_failure(d.pop("failure"))

        def _parse_share_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        share_url = _parse_share_url(d.pop("share_url"))

        def _parse_share_expires_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                share_expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return share_expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        share_expires_at = _parse_share_expires_at(d.pop("share_expires_at"))

        revoked = d.pop("revoked")

        views = d.pop("views")

        def _parse_emailed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                emailed_at_type_0 = datetime.datetime.fromisoformat(data)

                return emailed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        emailed_at = _parse_emailed_at(d.pop("emailed_at"))

        emailed_to = cast(list[str], d.pop("emailed_to"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_finished_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        finished_at = _parse_finished_at(d.pop("finished_at"))

        client_report = cls(
            id=id,
            client_id=client_id,
            client_name=client_name,
            period_start=period_start,
            period_end=period_end,
            locale=locale,
            state=state,
            source=source,
            sections=sections,
            headline=headline,
            changes=changes,
            narrative=narrative,
            narrative_note=narrative_note,
            failure=failure,
            share_url=share_url,
            share_expires_at=share_expires_at,
            revoked=revoked,
            views=views,
            emailed_at=emailed_at,
            emailed_to=emailed_to,
            created_at=created_at,
            finished_at=finished_at,
        )

        client_report.additional_properties = d
        return client_report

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
