from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_ask_status import AdsAskStatus

if TYPE_CHECKING:
    from ..models.ads_ask_error_type_0 import AdsAskErrorType0
    from ..models.ads_ask_fact import AdsAskFact
    from ..models.ads_ask_fix_type_0 import AdsAskFixType0


T = TypeVar("T", bound="AdsAsk")


@_attrs_define
class AdsAsk:
    """One "Ask your ads" question and its checked answer (za-N7, docs/1006 §ASKADS).

    Attributes:
        id (UUID):
        question (str):
        locale (str):
        days (int):
        connection_id (None | UUID):
        status (AdsAskStatus):
        answer (str): Empty unless `answered`. Fact ids appear in square brackets after the figures they back.
        cites (list[str]):
        facts (list[AdsAskFact]):
        fix (AdsAskFixType0 | None):
        error (AdsAskErrorType0 | None):
        created_at (datetime.datetime):
    """

    id: UUID
    question: str
    locale: str
    days: int
    connection_id: None | UUID
    status: AdsAskStatus
    answer: str
    cites: list[str]
    facts: list[AdsAskFact]
    fix: AdsAskFixType0 | None
    error: AdsAskErrorType0 | None
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_ask_error_type_0 import AdsAskErrorType0  # noqa: PLC0415
        from ..models.ads_ask_fix_type_0 import AdsAskFixType0  # noqa: PLC0415

        id = str(self.id)

        question = self.question

        locale = self.locale

        days = self.days

        connection_id: None | str
        if isinstance(self.connection_id, UUID):
            connection_id = str(self.connection_id)
        else:
            connection_id = self.connection_id

        status = self.status.value

        answer = self.answer

        cites = self.cites

        facts = []
        for facts_item_data in self.facts:
            facts_item = facts_item_data.to_dict()
            facts.append(facts_item)

        fix: dict[str, Any] | None
        if isinstance(self.fix, AdsAskFixType0):
            fix = self.fix.to_dict()
        else:
            fix = self.fix

        error: dict[str, Any] | None
        if isinstance(self.error, AdsAskErrorType0):
            error = self.error.to_dict()
        else:
            error = self.error

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "question": question,
                "locale": locale,
                "days": days,
                "connection_id": connection_id,
                "status": status,
                "answer": answer,
                "cites": cites,
                "facts": facts,
                "fix": fix,
                "error": error,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_ask_error_type_0 import AdsAskErrorType0  # noqa: PLC0415
        from ..models.ads_ask_fact import AdsAskFact  # noqa: PLC0415
        from ..models.ads_ask_fix_type_0 import AdsAskFixType0  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        question = d.pop("question")

        locale = d.pop("locale")

        days = d.pop("days")

        def _parse_connection_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                connection_id_type_0 = UUID(data)

                return connection_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        connection_id = _parse_connection_id(d.pop("connection_id"))

        status = AdsAskStatus(d.pop("status"))

        answer = d.pop("answer")

        cites = cast(list[str], d.pop("cites"))

        facts = []
        _facts = d.pop("facts")
        for facts_item_data in _facts:
            facts_item = AdsAskFact.from_dict(facts_item_data)

            facts.append(facts_item)

        def _parse_fix(data: object) -> AdsAskFixType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                fix_type_0 = AdsAskFixType0.from_dict(data)

                return fix_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsAskFixType0 | None, data)

        fix = _parse_fix(d.pop("fix"))

        def _parse_error(data: object) -> AdsAskErrorType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                error_type_0 = AdsAskErrorType0.from_dict(data)

                return error_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsAskErrorType0 | None, data)

        error = _parse_error(d.pop("error"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        ads_ask = cls(
            id=id,
            question=question,
            locale=locale,
            days=days,
            connection_id=connection_id,
            status=status,
            answer=answer,
            cites=cites,
            facts=facts,
            fix=fix,
            error=error,
            created_at=created_at,
        )

        ads_ask.additional_properties = d
        return ads_ask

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
