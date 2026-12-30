from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_maker_disposition import SiteMakerDisposition
from ..models.site_maker_publication_status import SiteMakerPublicationStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_maker_publication_change_summary import SiteMakerPublicationChangeSummary
    from ..models.site_maker_publication_plugins import SiteMakerPublicationPlugins
    from ..models.site_maker_sentence_type_0 import SiteMakerSentenceType0


T = TypeVar("T", bound="SiteMakerPublication")


@_attrs_define
class SiteMakerPublication:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        build_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        disposition (SiteMakerDisposition): What to do with what is already on the destination. `add_to` keeps every
            existing byte, `revamp` replaces presentation and keeps content, `replace` is destructive and requires a typed
            confirmation and a completed backup. `wordpress` (offered only on a WordPress or WooCommerce site on our own
            hosting, and its default) builds the draft INSIDE WordPress: a block theme made from the design, one WordPress
            page per built page, the home page set as the front page. Nothing existing is deleted, the previous theme stays
            installed, and a full backup is taken first.
        status (SiteMakerPublicationStatus): `held` is neither success nor failure: the files are safe in the repository
            and nothing on the site was overwritten, because the destination held files we did not put there.
        steps (list[str]): The full ordered list, so a client renders progress without hardcoding the workflow's shape.
        step (str | Unset): The stage currently running. Blank once the publication is terminal.
        live_url (str | Unset):
        error (str | Unset):
        hold_reason (str | Unset):
        sentence (None | SiteMakerSentenceType0 | Unset): The catalogue form of the English sentence beside it: a
            `refusal.*` `key` plus its `params`, so a screen can write it in the reader's language. Null when there is no
            sentence or the platform did not write it; show the text as given then.
        backup_id (str | Unset): The backup taken before anything was overwritten. Empty when the publication destroyed
            nothing and therefore needed none.
        change_summary (SiteMakerPublicationChangeSummary | Unset): What the merge did, computed before anything was
            written.
        plugins (SiteMakerPublicationPlugins | Unset): `installed` and `failed`. A plugin that would not install does
            not fail the publication: the site is already live and correct.
        created_at (str | Unset):
        finished_at (str | Unset):
    """

    id: UUID
    build_id: UUID
    site_id: UUID
    disposition: SiteMakerDisposition
    status: SiteMakerPublicationStatus
    steps: list[str]
    step: str | Unset = UNSET
    live_url: str | Unset = UNSET
    error: str | Unset = UNSET
    hold_reason: str | Unset = UNSET
    sentence: None | SiteMakerSentenceType0 | Unset = UNSET
    backup_id: str | Unset = UNSET
    change_summary: SiteMakerPublicationChangeSummary | Unset = UNSET
    plugins: SiteMakerPublicationPlugins | Unset = UNSET
    created_at: str | Unset = UNSET
    finished_at: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_maker_sentence_type_0 import SiteMakerSentenceType0  # noqa: PLC0415

        id = str(self.id)

        build_id = str(self.build_id)

        site_id = str(self.site_id)

        disposition = self.disposition.value

        status = self.status.value

        steps = self.steps

        step = self.step

        live_url = self.live_url

        error = self.error

        hold_reason = self.hold_reason

        sentence: dict[str, Any] | None | Unset
        if isinstance(self.sentence, Unset):
            sentence = UNSET
        elif isinstance(self.sentence, SiteMakerSentenceType0):
            sentence = self.sentence.to_dict()
        else:
            sentence = self.sentence

        backup_id = self.backup_id

        change_summary: dict[str, Any] | Unset = UNSET
        if not isinstance(self.change_summary, Unset):
            change_summary = self.change_summary.to_dict()

        plugins: dict[str, Any] | Unset = UNSET
        if not isinstance(self.plugins, Unset):
            plugins = self.plugins.to_dict()

        created_at = self.created_at

        finished_at = self.finished_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "build_id": build_id,
                "site_id": site_id,
                "disposition": disposition,
                "status": status,
                "steps": steps,
            }
        )
        if step is not UNSET:
            field_dict["step"] = step
        if live_url is not UNSET:
            field_dict["live_url"] = live_url
        if error is not UNSET:
            field_dict["error"] = error
        if hold_reason is not UNSET:
            field_dict["hold_reason"] = hold_reason
        if sentence is not UNSET:
            field_dict["sentence"] = sentence
        if backup_id is not UNSET:
            field_dict["backup_id"] = backup_id
        if change_summary is not UNSET:
            field_dict["change_summary"] = change_summary
        if plugins is not UNSET:
            field_dict["plugins"] = plugins
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if finished_at is not UNSET:
            field_dict["finished_at"] = finished_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_maker_publication_change_summary import SiteMakerPublicationChangeSummary  # noqa: PLC0415
        from ..models.site_maker_publication_plugins import SiteMakerPublicationPlugins  # noqa: PLC0415
        from ..models.site_maker_sentence_type_0 import SiteMakerSentenceType0  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        build_id = UUID(d.pop("build_id"))

        site_id = UUID(d.pop("site_id"))

        disposition = SiteMakerDisposition(d.pop("disposition"))

        status = SiteMakerPublicationStatus(d.pop("status"))

        steps = cast(list[str], d.pop("steps"))

        step = d.pop("step", UNSET)

        live_url = d.pop("live_url", UNSET)

        error = d.pop("error", UNSET)

        hold_reason = d.pop("hold_reason", UNSET)

        def _parse_sentence(data: object) -> None | SiteMakerSentenceType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemas_site_maker_sentence_type_0 = SiteMakerSentenceType0.from_dict(data)

                return componentsschemas_site_maker_sentence_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteMakerSentenceType0 | Unset, data)

        sentence = _parse_sentence(d.pop("sentence", UNSET))

        backup_id = d.pop("backup_id", UNSET)

        _change_summary = d.pop("change_summary", UNSET)
        change_summary: SiteMakerPublicationChangeSummary | Unset
        if isinstance(_change_summary, Unset):
            change_summary = UNSET
        else:
            change_summary = SiteMakerPublicationChangeSummary.from_dict(_change_summary)

        _plugins = d.pop("plugins", UNSET)
        plugins: SiteMakerPublicationPlugins | Unset
        if isinstance(_plugins, Unset):
            plugins = UNSET
        else:
            plugins = SiteMakerPublicationPlugins.from_dict(_plugins)

        created_at = d.pop("created_at", UNSET)

        finished_at = d.pop("finished_at", UNSET)

        site_maker_publication = cls(
            id=id,
            build_id=build_id,
            site_id=site_id,
            disposition=disposition,
            status=status,
            steps=steps,
            step=step,
            live_url=live_url,
            error=error,
            hold_reason=hold_reason,
            sentence=sentence,
            backup_id=backup_id,
            change_summary=change_summary,
            plugins=plugins,
            created_at=created_at,
            finished_at=finished_at,
        )

        site_maker_publication.additional_properties = d
        return site_maker_publication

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
