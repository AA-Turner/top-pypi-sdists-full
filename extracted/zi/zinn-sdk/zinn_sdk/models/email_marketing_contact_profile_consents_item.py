from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_marketing_contact_profile_consents_item_evidence import (
        EmailMarketingContactProfileConsentsItemEvidence,
    )


T = TypeVar("T", bound="EmailMarketingContactProfileConsentsItem")


@_attrs_define
class EmailMarketingContactProfileConsentsItem:
    """
    Attributes:
        id (UUID):
        channel (str):
        basis (str):
        source (str):
        import_id (None | UUID):
        captured_at (datetime.datetime):
        recorded_at (datetime.datetime):
        double_opt_in_at (datetime.datetime | None):
        evidence (EmailMarketingContactProfileConsentsItemEvidence | Unset): Export only.
    """

    id: UUID
    channel: str
    basis: str
    source: str
    import_id: None | UUID
    captured_at: datetime.datetime
    recorded_at: datetime.datetime
    double_opt_in_at: datetime.datetime | None
    evidence: EmailMarketingContactProfileConsentsItemEvidence | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        channel = self.channel

        basis = self.basis

        source = self.source

        import_id: None | str
        if isinstance(self.import_id, UUID):
            import_id = str(self.import_id)
        else:
            import_id = self.import_id

        captured_at = self.captured_at.isoformat()

        recorded_at = self.recorded_at.isoformat()

        double_opt_in_at: None | str
        if isinstance(self.double_opt_in_at, datetime.datetime):
            double_opt_in_at = self.double_opt_in_at.isoformat()
        else:
            double_opt_in_at = self.double_opt_in_at

        evidence: dict[str, Any] | Unset = UNSET
        if not isinstance(self.evidence, Unset):
            evidence = self.evidence.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "channel": channel,
                "basis": basis,
                "source": source,
                "import_id": import_id,
                "captured_at": captured_at,
                "recorded_at": recorded_at,
                "double_opt_in_at": double_opt_in_at,
            }
        )
        if evidence is not UNSET:
            field_dict["evidence"] = evidence

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_contact_profile_consents_item_evidence import (
            EmailMarketingContactProfileConsentsItemEvidence,  # noqa: PLC0415
        )

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        channel = d.pop("channel")

        basis = d.pop("basis")

        source = d.pop("source")

        def _parse_import_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                import_id_type_0 = UUID(data)

                return import_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        import_id = _parse_import_id(d.pop("import_id"))

        captured_at = datetime.datetime.fromisoformat(d.pop("captured_at"))

        recorded_at = datetime.datetime.fromisoformat(d.pop("recorded_at"))

        def _parse_double_opt_in_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                double_opt_in_at_type_0 = datetime.datetime.fromisoformat(data)

                return double_opt_in_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        double_opt_in_at = _parse_double_opt_in_at(d.pop("double_opt_in_at"))

        _evidence = d.pop("evidence", UNSET)
        evidence: EmailMarketingContactProfileConsentsItemEvidence | Unset
        if isinstance(_evidence, Unset):
            evidence = UNSET
        else:
            evidence = EmailMarketingContactProfileConsentsItemEvidence.from_dict(_evidence)

        email_marketing_contact_profile_consents_item = cls(
            id=id,
            channel=channel,
            basis=basis,
            source=source,
            import_id=import_id,
            captured_at=captured_at,
            recorded_at=recorded_at,
            double_opt_in_at=double_opt_in_at,
            evidence=evidence,
        )

        email_marketing_contact_profile_consents_item.additional_properties = d
        return email_marketing_contact_profile_consents_item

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
