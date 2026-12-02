from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.human_queue_entry_review_reason import HumanQueueEntryReviewReason

T = TypeVar("T", bound="HumanQueueEntry")


@_attrs_define
class HumanQueueEntry:
    """One string waiting for a person, with the best machine draft for them to edit. `draft_text` is NOT served — see
    `listHumanTranslationQueue`. Read `review_reason` before `last_error`: the queue has several populations with
    different remedies, and only the machine-refusal ones carry an error.

        Attributes:
            id (UUID):
            locale (str):
            surface (str):
            object_ref (str):
            field (str):
            source_text (str):
            is_html (bool):
            draft_text (str): The best machine answer seen before something refused it. A draft for a human to edit, never a
                value to render.
            draft_source (str): Where `draft_text` came from: the model that produced it (e.g. `grok-4.6`), `passthrough`
                (the source itself), or `rejected_candidate` (the answer a quality check refused three times; approve or edit
                it). Empty when there is no draft.
            last_error (str): Why no machine would finish it. Populated for the machine-refusal reasons (`vendor_refused`,
                `off_topic`, `no_adjudicator`, `word_unverified`) and empty for `source_changed` and `informal_register`, which
                are not errors. For `reported_wrong` it carries the reporter and their note, which is not an error either — the
                field's name is not a claim about the cause. ⛔ Read the presence of the field, not a list of reasons — a client
                that enumerated which reasons carry an error is what hid the lexical rows' token from staff (D18989).
            review_reason (HumanQueueEntryReviewReason): Which job this row is — the reasons differ in what the reviewer has
                to DO, not in severity. `vendor_refused` — every rung of the cascade declined it, so write one from nothing
                (#1420). `source_changed` — a person translated this string and the English then changed in MEANING, so the
                machine re-translated it and that text is live; edit it back into the human voice, with `human_text` beside you.
                `informal_register` — the answer addressed the customer informally in a language that distinguishes formal from
                informal, and re-asking once did not fix it; it is stored and served as written. `off_topic` — the model
                answered fluently and did not translate the source at all. `no_adjudicator` and `word_unverified` — a token in
                `draft_text` repeats its own opening, which is both how a corrupted word looks and how ordinary words are built
                in Turkic, Bantu, Cushitic, Slavic and Indo-Aryan; the reviewer confirms ONE WORD and saves the draft. They
                differ in whether a second vendor was available (`no_adjudicator`, which a machine can still clear once one is)
                or was asked and could not agree (`word_unverified`, which it cannot). `reported_wrong` — a PERSON read the
                published translation and it is wrong; the text is still serving and `last_error` carries who reported it and
                why. It is the only reason here raised AFTER a row is finished rather than during it, and no sweep may re-drive
                it: re-asking the same vendor under the same prompt reproduces the same answer (D20424). `repeated_rejection` —
                the quality checks refused the machine's answer on content three attempts running (twice when the answer was the
                English source unchanged — no vendor refused anything, the passthrough check did; Q95); `last_error` names the
                check. Write it by hand, or fix the check or glossary entry and retry it from the failures list, or edit the
                English (which re-queues it by itself). A timeout never parks a row (Q85). ⛔ `off_topic` shipped in the engine
                in migration 0036 and was missing from this enum until D18989, so the API could return a value its own spec
                forbade.
            human_text (str): The human translation a machine superseded, kept verbatim so the reviewer can restore or adapt
                it. Empty for every population but `source_changed`.
            updated_at (datetime.datetime):
    """

    id: UUID
    locale: str
    surface: str
    object_ref: str
    field: str
    source_text: str
    is_html: bool
    draft_text: str
    draft_source: str
    last_error: str
    review_reason: HumanQueueEntryReviewReason
    human_text: str
    updated_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        locale = self.locale

        surface = self.surface

        object_ref = self.object_ref

        field = self.field

        source_text = self.source_text

        is_html = self.is_html

        draft_text = self.draft_text

        draft_source = self.draft_source

        last_error = self.last_error

        review_reason = self.review_reason.value

        human_text = self.human_text

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "locale": locale,
                "surface": surface,
                "object_ref": object_ref,
                "field": field,
                "source_text": source_text,
                "is_html": is_html,
                "draft_text": draft_text,
                "draft_source": draft_source,
                "last_error": last_error,
                "review_reason": review_reason,
                "human_text": human_text,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        locale = d.pop("locale")

        surface = d.pop("surface")

        object_ref = d.pop("object_ref")

        field = d.pop("field")

        source_text = d.pop("source_text")

        is_html = d.pop("is_html")

        draft_text = d.pop("draft_text")

        draft_source = d.pop("draft_source")

        last_error = d.pop("last_error")

        review_reason = HumanQueueEntryReviewReason(d.pop("review_reason"))

        human_text = d.pop("human_text")

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        human_queue_entry = cls(
            id=id,
            locale=locale,
            surface=surface,
            object_ref=object_ref,
            field=field,
            source_text=source_text,
            is_html=is_html,
            draft_text=draft_text,
            draft_source=draft_source,
            last_error=last_error,
            review_reason=review_reason,
            human_text=human_text,
            updated_at=updated_at,
        )

        human_queue_entry.additional_properties = d
        return human_queue_entry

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
