from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_verification_state import MarketplaceVerificationState
from ..models.marketplace_verification_track import MarketplaceVerificationTrack
from ..models.vendor_state import VendorState
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminVerificationQueueRow")


@_attrs_define
class AdminVerificationQueueRow:
    """
    Attributes:
        vendor_id (UUID):
        org_id (UUID):
        display_name (str):
        vendor_state (VendorState): docs/78 §3.2. `under_review` is the anti-fraud gate, not a formality; `suspended`
            hides live listings while existing orders finish; a `closed` vendor's outstanding balance still pays out.
        legal_name (str):
        dac7_complete (bool): Whether this seller's DAC7 data is complete — i.e. whether they can be included in
            January's HMRC return at all (`docs/331`). ⚖️ Owner: *"be able to see in admin for sellers if they have
            completed it also."* ⛔ `false` for a seller with no identity file at all, which is the honest answer rather than
            a third "unknown" state: somebody who has started nothing has certainly not finished this.
        dac7_missing (list[str]): The outstanding DAC7 items in plain words, empty when complete. ⛔ Carried alongside
            the boolean because *"incomplete"* without *"incomplete how"* is not something a staff member chasing a seller
            can act on.
        verification_id (None | Unset | UUID):
        verification_state (MarketplaceVerificationState | None | Unset):
        track (MarketplaceVerificationTrack | None | Unset):
        submitted_at (datetime.datetime | None | Unset):
        needs_information (bool | Unset): The seller still owes a DATA item: a DAC7 item or a KYC country item
            (residence or payout-bank country missing or not a country). The approval stands and the seller chase asks for
            it; the payout waits (`country_details_incomplete` or `dac7_data_incomplete`).
        information_missing (list[str] | Unset): The items behind `needs_information`, in plain words.
    """

    vendor_id: UUID
    org_id: UUID
    display_name: str
    vendor_state: VendorState
    legal_name: str
    dac7_complete: bool
    dac7_missing: list[str]
    verification_id: None | Unset | UUID = UNSET
    verification_state: MarketplaceVerificationState | None | Unset = UNSET
    track: MarketplaceVerificationTrack | None | Unset = UNSET
    submitted_at: datetime.datetime | None | Unset = UNSET
    needs_information: bool | Unset = UNSET
    information_missing: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        vendor_id = str(self.vendor_id)

        org_id = str(self.org_id)

        display_name = self.display_name

        vendor_state = self.vendor_state.value

        legal_name = self.legal_name

        dac7_complete = self.dac7_complete

        dac7_missing = self.dac7_missing

        verification_id: None | str | Unset
        if isinstance(self.verification_id, Unset):
            verification_id = UNSET
        elif isinstance(self.verification_id, UUID):
            verification_id = str(self.verification_id)
        else:
            verification_id = self.verification_id

        verification_state: None | str | Unset
        if isinstance(self.verification_state, Unset):
            verification_state = UNSET
        elif isinstance(self.verification_state, MarketplaceVerificationState):
            verification_state = self.verification_state.value
        else:
            verification_state = self.verification_state

        track: None | str | Unset
        if isinstance(self.track, Unset):
            track = UNSET
        elif isinstance(self.track, MarketplaceVerificationTrack):
            track = self.track.value
        else:
            track = self.track

        submitted_at: None | str | Unset
        if isinstance(self.submitted_at, Unset):
            submitted_at = UNSET
        elif isinstance(self.submitted_at, datetime.datetime):
            submitted_at = self.submitted_at.isoformat()
        else:
            submitted_at = self.submitted_at

        needs_information = self.needs_information

        information_missing: list[str] | Unset = UNSET
        if not isinstance(self.information_missing, Unset):
            information_missing = self.information_missing

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "vendor_id": vendor_id,
                "org_id": org_id,
                "display_name": display_name,
                "vendor_state": vendor_state,
                "legal_name": legal_name,
                "dac7_complete": dac7_complete,
                "dac7_missing": dac7_missing,
            }
        )
        if verification_id is not UNSET:
            field_dict["verification_id"] = verification_id
        if verification_state is not UNSET:
            field_dict["verification_state"] = verification_state
        if track is not UNSET:
            field_dict["track"] = track
        if submitted_at is not UNSET:
            field_dict["submitted_at"] = submitted_at
        if needs_information is not UNSET:
            field_dict["needs_information"] = needs_information
        if information_missing is not UNSET:
            field_dict["information_missing"] = information_missing

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        vendor_id = UUID(d.pop("vendor_id"))

        org_id = UUID(d.pop("org_id"))

        display_name = d.pop("display_name")

        vendor_state = VendorState(d.pop("vendor_state"))

        legal_name = d.pop("legal_name")

        dac7_complete = d.pop("dac7_complete")

        dac7_missing = cast(list[str], d.pop("dac7_missing"))

        def _parse_verification_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verification_id_type_0 = UUID(data)

                return verification_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        verification_id = _parse_verification_id(d.pop("verification_id", UNSET))

        def _parse_verification_state(data: object) -> MarketplaceVerificationState | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verification_state_type_1 = MarketplaceVerificationState(data)

                return verification_state_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MarketplaceVerificationState | None | Unset, data)

        verification_state = _parse_verification_state(d.pop("verification_state", UNSET))

        def _parse_track(data: object) -> MarketplaceVerificationTrack | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                track_type_1 = MarketplaceVerificationTrack(data)

                return track_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MarketplaceVerificationTrack | None | Unset, data)

        track = _parse_track(d.pop("track", UNSET))

        def _parse_submitted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                submitted_at_type_0 = datetime.datetime.fromisoformat(data)

                return submitted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        submitted_at = _parse_submitted_at(d.pop("submitted_at", UNSET))

        needs_information = d.pop("needs_information", UNSET)

        information_missing = cast(list[str], d.pop("information_missing", UNSET))

        admin_verification_queue_row = cls(
            vendor_id=vendor_id,
            org_id=org_id,
            display_name=display_name,
            vendor_state=vendor_state,
            legal_name=legal_name,
            dac7_complete=dac7_complete,
            dac7_missing=dac7_missing,
            verification_id=verification_id,
            verification_state=verification_state,
            track=track,
            submitted_at=submitted_at,
            needs_information=needs_information,
            information_missing=information_missing,
        )

        admin_verification_queue_row.additional_properties = d
        return admin_verification_queue_row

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
