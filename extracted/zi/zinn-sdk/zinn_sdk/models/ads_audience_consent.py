from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_audience_consent_ad_personalization import AdsAudienceConsentAdPersonalization
from ..models.ads_audience_consent_ad_user_data import AdsAudienceConsentAdUserData
from ..models.ads_audience_consent_recorded_by_kind_type_1 import AdsAudienceConsentRecordedByKindType1
from ..models.ads_audience_consent_recorded_by_kind_type_2_type_1 import AdsAudienceConsentRecordedByKindType2Type1
from ..models.ads_audience_consent_recorded_by_kind_type_3_type_1 import AdsAudienceConsentRecordedByKindType3Type1
from ..models.ads_audience_consent_terms_accepted_by_kind_type_1 import AdsAudienceConsentTermsAcceptedByKindType1
from ..models.ads_audience_consent_terms_accepted_by_kind_type_2_type_1 import (
    AdsAudienceConsentTermsAcceptedByKindType2Type1,
)
from ..models.ads_audience_consent_terms_accepted_by_kind_type_3_type_1 import (
    AdsAudienceConsentTermsAcceptedByKindType3Type1,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsAudienceConsent")


@_attrs_define
class AdsAudienceConsent:
    """
    Attributes:
        ad_user_data (AdsAudienceConsentAdUserData | Unset):
        ad_personalization (AdsAudienceConsentAdPersonalization | Unset):
        basis (str | Unset):
        recorded_by (str | Unset): Who last recorded the consent, by name (else e-mail) — set ONLY when
            `recorded_by_kind` is `person` (a current member of this org); empty otherwise. Never a raw `user:<id>` (VERIFY-
            ADSACTOR).
        recorded_by_kind (AdsAudienceConsentRecordedByKindType1 | AdsAudienceConsentRecordedByKindType2Type1 |
            AdsAudienceConsentRecordedByKindType3Type1 | None | Unset): Who recorded the consent, as a kind the screen
            translates — the same kinds as `AdsBudgetDecision.decided_by_kind` (`support` = our staff, including while
            impersonating). `null` when nobody has.
        recorded_at (datetime.datetime | None | Unset):
        terms_accepted_by (str | Unset): Who accepted the Customer Match terms — the same rule as `recorded_by`.
        terms_accepted_by_kind (AdsAudienceConsentTermsAcceptedByKindType1 |
            AdsAudienceConsentTermsAcceptedByKindType2Type1 | AdsAudienceConsentTermsAcceptedByKindType3Type1 | None |
            Unset): Who accepted the terms, as a kind (as `recorded_by_kind`); `null` when nobody has.
        terms_accepted_at (datetime.datetime | None | Unset):
    """

    ad_user_data: AdsAudienceConsentAdUserData | Unset = UNSET
    ad_personalization: AdsAudienceConsentAdPersonalization | Unset = UNSET
    basis: str | Unset = UNSET
    recorded_by: str | Unset = UNSET
    recorded_by_kind: (
        AdsAudienceConsentRecordedByKindType1
        | AdsAudienceConsentRecordedByKindType2Type1
        | AdsAudienceConsentRecordedByKindType3Type1
        | None
        | Unset
    ) = UNSET
    recorded_at: datetime.datetime | None | Unset = UNSET
    terms_accepted_by: str | Unset = UNSET
    terms_accepted_by_kind: (
        AdsAudienceConsentTermsAcceptedByKindType1
        | AdsAudienceConsentTermsAcceptedByKindType2Type1
        | AdsAudienceConsentTermsAcceptedByKindType3Type1
        | None
        | Unset
    ) = UNSET
    terms_accepted_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ad_user_data: str | Unset = UNSET
        if not isinstance(self.ad_user_data, Unset):
            ad_user_data = self.ad_user_data.value

        ad_personalization: str | Unset = UNSET
        if not isinstance(self.ad_personalization, Unset):
            ad_personalization = self.ad_personalization.value

        basis = self.basis

        recorded_by = self.recorded_by

        recorded_by_kind: None | str | Unset
        if isinstance(self.recorded_by_kind, Unset):
            recorded_by_kind = UNSET
        elif isinstance(self.recorded_by_kind, AdsAudienceConsentRecordedByKindType1):
            recorded_by_kind = self.recorded_by_kind.value
        elif isinstance(self.recorded_by_kind, AdsAudienceConsentRecordedByKindType2Type1):
            recorded_by_kind = self.recorded_by_kind.value
        elif isinstance(self.recorded_by_kind, AdsAudienceConsentRecordedByKindType3Type1):
            recorded_by_kind = self.recorded_by_kind.value
        else:
            recorded_by_kind = self.recorded_by_kind

        recorded_at: None | str | Unset
        if isinstance(self.recorded_at, Unset):
            recorded_at = UNSET
        elif isinstance(self.recorded_at, datetime.datetime):
            recorded_at = self.recorded_at.isoformat()
        else:
            recorded_at = self.recorded_at

        terms_accepted_by = self.terms_accepted_by

        terms_accepted_by_kind: None | str | Unset
        if isinstance(self.terms_accepted_by_kind, Unset):
            terms_accepted_by_kind = UNSET
        elif isinstance(self.terms_accepted_by_kind, AdsAudienceConsentTermsAcceptedByKindType1):
            terms_accepted_by_kind = self.terms_accepted_by_kind.value
        elif isinstance(self.terms_accepted_by_kind, AdsAudienceConsentTermsAcceptedByKindType2Type1):
            terms_accepted_by_kind = self.terms_accepted_by_kind.value
        elif isinstance(self.terms_accepted_by_kind, AdsAudienceConsentTermsAcceptedByKindType3Type1):
            terms_accepted_by_kind = self.terms_accepted_by_kind.value
        else:
            terms_accepted_by_kind = self.terms_accepted_by_kind

        terms_accepted_at: None | str | Unset
        if isinstance(self.terms_accepted_at, Unset):
            terms_accepted_at = UNSET
        elif isinstance(self.terms_accepted_at, datetime.datetime):
            terms_accepted_at = self.terms_accepted_at.isoformat()
        else:
            terms_accepted_at = self.terms_accepted_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if ad_user_data is not UNSET:
            field_dict["ad_user_data"] = ad_user_data
        if ad_personalization is not UNSET:
            field_dict["ad_personalization"] = ad_personalization
        if basis is not UNSET:
            field_dict["basis"] = basis
        if recorded_by is not UNSET:
            field_dict["recorded_by"] = recorded_by
        if recorded_by_kind is not UNSET:
            field_dict["recorded_by_kind"] = recorded_by_kind
        if recorded_at is not UNSET:
            field_dict["recorded_at"] = recorded_at
        if terms_accepted_by is not UNSET:
            field_dict["terms_accepted_by"] = terms_accepted_by
        if terms_accepted_by_kind is not UNSET:
            field_dict["terms_accepted_by_kind"] = terms_accepted_by_kind
        if terms_accepted_at is not UNSET:
            field_dict["terms_accepted_at"] = terms_accepted_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _ad_user_data = d.pop("ad_user_data", UNSET)
        ad_user_data: AdsAudienceConsentAdUserData | Unset
        if isinstance(_ad_user_data, Unset):
            ad_user_data = UNSET
        else:
            ad_user_data = AdsAudienceConsentAdUserData(_ad_user_data)

        _ad_personalization = d.pop("ad_personalization", UNSET)
        ad_personalization: AdsAudienceConsentAdPersonalization | Unset
        if isinstance(_ad_personalization, Unset):
            ad_personalization = UNSET
        else:
            ad_personalization = AdsAudienceConsentAdPersonalization(_ad_personalization)

        basis = d.pop("basis", UNSET)

        recorded_by = d.pop("recorded_by", UNSET)

        def _parse_recorded_by_kind(
            data: object,
        ) -> (
            AdsAudienceConsentRecordedByKindType1
            | AdsAudienceConsentRecordedByKindType2Type1
            | AdsAudienceConsentRecordedByKindType3Type1
            | None
            | Unset
        ):
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                recorded_by_kind_type_1 = AdsAudienceConsentRecordedByKindType1(data)

                return recorded_by_kind_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                recorded_by_kind_type_2_type_1 = AdsAudienceConsentRecordedByKindType2Type1(data)

                return recorded_by_kind_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                recorded_by_kind_type_3_type_1 = AdsAudienceConsentRecordedByKindType3Type1(data)

                return recorded_by_kind_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                AdsAudienceConsentRecordedByKindType1
                | AdsAudienceConsentRecordedByKindType2Type1
                | AdsAudienceConsentRecordedByKindType3Type1
                | None
                | Unset,
                data,
            )

        recorded_by_kind = _parse_recorded_by_kind(d.pop("recorded_by_kind", UNSET))

        def _parse_recorded_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                recorded_at_type_0 = datetime.datetime.fromisoformat(data)

                return recorded_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        recorded_at = _parse_recorded_at(d.pop("recorded_at", UNSET))

        terms_accepted_by = d.pop("terms_accepted_by", UNSET)

        def _parse_terms_accepted_by_kind(
            data: object,
        ) -> (
            AdsAudienceConsentTermsAcceptedByKindType1
            | AdsAudienceConsentTermsAcceptedByKindType2Type1
            | AdsAudienceConsentTermsAcceptedByKindType3Type1
            | None
            | Unset
        ):
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                terms_accepted_by_kind_type_1 = AdsAudienceConsentTermsAcceptedByKindType1(data)

                return terms_accepted_by_kind_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                terms_accepted_by_kind_type_2_type_1 = AdsAudienceConsentTermsAcceptedByKindType2Type1(data)

                return terms_accepted_by_kind_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                terms_accepted_by_kind_type_3_type_1 = AdsAudienceConsentTermsAcceptedByKindType3Type1(data)

                return terms_accepted_by_kind_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                AdsAudienceConsentTermsAcceptedByKindType1
                | AdsAudienceConsentTermsAcceptedByKindType2Type1
                | AdsAudienceConsentTermsAcceptedByKindType3Type1
                | None
                | Unset,
                data,
            )

        terms_accepted_by_kind = _parse_terms_accepted_by_kind(d.pop("terms_accepted_by_kind", UNSET))

        def _parse_terms_accepted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                terms_accepted_at_type_0 = datetime.datetime.fromisoformat(data)

                return terms_accepted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        terms_accepted_at = _parse_terms_accepted_at(d.pop("terms_accepted_at", UNSET))

        ads_audience_consent = cls(
            ad_user_data=ad_user_data,
            ad_personalization=ad_personalization,
            basis=basis,
            recorded_by=recorded_by,
            recorded_by_kind=recorded_by_kind,
            recorded_at=recorded_at,
            terms_accepted_by=terms_accepted_by,
            terms_accepted_by_kind=terms_accepted_by_kind,
            terms_accepted_at=terms_accepted_at,
        )

        ads_audience_consent.additional_properties = d
        return ads_audience_consent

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
