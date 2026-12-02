from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_page_fix_state import AdsPageFixState
from ..models.ads_page_fix_why import AdsPageFixWhy
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_page_fix_after import AdsPageFixAfter
    from ..models.ads_page_fix_before import AdsPageFixBefore
    from ..models.ads_page_fix_edit import AdsPageFixEdit
    from ..models.vendor_failure import VendorFailure


T = TypeVar("T", bound="AdsPageFix")


@_attrs_define
class AdsPageFix:
    """za-210 (docs/1006 §111): a landing-page fix applied on a page hosted with us — the text edits, the page file, its
    state, and the before/after measurement (landing-page Quality Score part and first-party outcomes, 14 days each
    side).

        Attributes:
            id (UUID):
            finding_id (UUID):
            why (AdsPageFixWhy):
            url (str):
            domain (str):
            path (str): The page file inside the served docroot.
            state (AdsPageFixState):
            error (str): The refusal code of a failed step (`pageFix*`); `pageFixGaveUp` when the hourly reconcile re-
                started a lost run six times without it finishing.
            edits (list[AdsPageFixEdit]):
            words (list[str]):
            before (AdsPageFixBefore):
            after (AdsPageFixAfter):
            can_undo (bool):
            ad_group (str | Unset):
            failure (None | Unset | VendorFailure): §2.57: when the AI writer failed, what kind of failure it was (provider
                outage with its status page, the customer's own key, a refusal, or ours) — rendered by the dashboard's
                VendorFailureNotice. Null otherwise.
            approved_at (datetime.datetime | None | Unset):
            applied_at (datetime.datetime | None | Unset):
            undo_until (datetime.datetime | None | Unset):
            undone_at (datetime.datetime | None | Unset):
    """

    id: UUID
    finding_id: UUID
    why: AdsPageFixWhy
    url: str
    domain: str
    path: str
    state: AdsPageFixState
    error: str
    edits: list[AdsPageFixEdit]
    words: list[str]
    before: AdsPageFixBefore
    after: AdsPageFixAfter
    can_undo: bool
    ad_group: str | Unset = UNSET
    failure: None | Unset | VendorFailure = UNSET
    approved_at: datetime.datetime | None | Unset = UNSET
    applied_at: datetime.datetime | None | Unset = UNSET
    undo_until: datetime.datetime | None | Unset = UNSET
    undone_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        id = str(self.id)

        finding_id = str(self.finding_id)

        why = self.why.value

        url = self.url

        domain = self.domain

        path = self.path

        state = self.state.value

        error = self.error

        edits = []
        for edits_item_data in self.edits:
            edits_item = edits_item_data.to_dict()
            edits.append(edits_item)

        words = self.words

        before = self.before.to_dict()

        after = self.after.to_dict()

        can_undo = self.can_undo

        ad_group = self.ad_group

        failure: dict[str, Any] | None | Unset
        if isinstance(self.failure, Unset):
            failure = UNSET
        elif isinstance(self.failure, VendorFailure):
            failure = self.failure.to_dict()
        else:
            failure = self.failure

        approved_at: None | str | Unset
        if isinstance(self.approved_at, Unset):
            approved_at = UNSET
        elif isinstance(self.approved_at, datetime.datetime):
            approved_at = self.approved_at.isoformat()
        else:
            approved_at = self.approved_at

        applied_at: None | str | Unset
        if isinstance(self.applied_at, Unset):
            applied_at = UNSET
        elif isinstance(self.applied_at, datetime.datetime):
            applied_at = self.applied_at.isoformat()
        else:
            applied_at = self.applied_at

        undo_until: None | str | Unset
        if isinstance(self.undo_until, Unset):
            undo_until = UNSET
        elif isinstance(self.undo_until, datetime.datetime):
            undo_until = self.undo_until.isoformat()
        else:
            undo_until = self.undo_until

        undone_at: None | str | Unset
        if isinstance(self.undone_at, Unset):
            undone_at = UNSET
        elif isinstance(self.undone_at, datetime.datetime):
            undone_at = self.undone_at.isoformat()
        else:
            undone_at = self.undone_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "finding_id": finding_id,
                "why": why,
                "url": url,
                "domain": domain,
                "path": path,
                "state": state,
                "error": error,
                "edits": edits,
                "words": words,
                "before": before,
                "after": after,
                "can_undo": can_undo,
            }
        )
        if ad_group is not UNSET:
            field_dict["ad_group"] = ad_group
        if failure is not UNSET:
            field_dict["failure"] = failure
        if approved_at is not UNSET:
            field_dict["approved_at"] = approved_at
        if applied_at is not UNSET:
            field_dict["applied_at"] = applied_at
        if undo_until is not UNSET:
            field_dict["undo_until"] = undo_until
        if undone_at is not UNSET:
            field_dict["undone_at"] = undone_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_page_fix_after import AdsPageFixAfter  # noqa: PLC0415
        from ..models.ads_page_fix_before import AdsPageFixBefore  # noqa: PLC0415
        from ..models.ads_page_fix_edit import AdsPageFixEdit  # noqa: PLC0415
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        finding_id = UUID(d.pop("finding_id"))

        why = AdsPageFixWhy(d.pop("why"))

        url = d.pop("url")

        domain = d.pop("domain")

        path = d.pop("path")

        state = AdsPageFixState(d.pop("state"))

        error = d.pop("error")

        edits = []
        _edits = d.pop("edits")
        for edits_item_data in _edits:
            edits_item = AdsPageFixEdit.from_dict(edits_item_data)

            edits.append(edits_item)

        words = cast(list[str], d.pop("words"))

        before = AdsPageFixBefore.from_dict(d.pop("before"))

        after = AdsPageFixAfter.from_dict(d.pop("after"))

        can_undo = d.pop("can_undo")

        ad_group = d.pop("ad_group", UNSET)

        def _parse_failure(data: object) -> None | Unset | VendorFailure:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                failure_type_1 = VendorFailure.from_dict(data)

                return failure_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | VendorFailure, data)

        failure = _parse_failure(d.pop("failure", UNSET))

        def _parse_approved_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                approved_at_type_0 = datetime.datetime.fromisoformat(data)

                return approved_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        approved_at = _parse_approved_at(d.pop("approved_at", UNSET))

        def _parse_applied_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                applied_at_type_0 = datetime.datetime.fromisoformat(data)

                return applied_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        applied_at = _parse_applied_at(d.pop("applied_at", UNSET))

        def _parse_undo_until(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                undo_until_type_0 = datetime.datetime.fromisoformat(data)

                return undo_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        undo_until = _parse_undo_until(d.pop("undo_until", UNSET))

        def _parse_undone_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                undone_at_type_0 = datetime.datetime.fromisoformat(data)

                return undone_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        undone_at = _parse_undone_at(d.pop("undone_at", UNSET))

        ads_page_fix = cls(
            id=id,
            finding_id=finding_id,
            why=why,
            url=url,
            domain=domain,
            path=path,
            state=state,
            error=error,
            edits=edits,
            words=words,
            before=before,
            after=after,
            can_undo=can_undo,
            ad_group=ad_group,
            failure=failure,
            approved_at=approved_at,
            applied_at=applied_at,
            undo_until=undo_until,
            undone_at=undone_at,
        )

        ads_page_fix.additional_properties = d
        return ads_page_fix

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
