from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.email_marketing_cold_texts_refused import EmailMarketingColdTextsRefused
    from ..models.email_marketing_cold_texts_results import EmailMarketingColdTextsResults


T = TypeVar("T", bound="EmailMarketingColdTexts")


@_attrs_define
class EmailMarketingColdTexts:
    """Whom the text steps of a cold sequence reach, what they cost and how they went.

    Attributes:
        open_ (bool): Whether this account can send texts now.
        from_hour (int):
        to_hour (int):
        people (int): Active leads with a phone number and a yes to texts. The others get only the e-mails.
        people_no_price (int): Said yes, but in a country we do not send texts to.
        cost_usd_micros (int): All text steps to all of `people`, before merge fields are filled in.
        results (EmailMarketingColdTextsResults): Texts per state (`queued`, `sending`, `sent`, `refused`, `unknown`).
        refused (EmailMarketingColdTextsRefused): Texts not sent, per reason.
        can_retry (int): Texts not sent that can be started again.
        retry_cost_usd_micros (int): The most that starting those again takes from the credit.
    """

    open_: bool
    from_hour: int
    to_hour: int
    people: int
    people_no_price: int
    cost_usd_micros: int
    results: EmailMarketingColdTextsResults
    refused: EmailMarketingColdTextsRefused
    can_retry: int
    retry_cost_usd_micros: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        open_ = self.open_

        from_hour = self.from_hour

        to_hour = self.to_hour

        people = self.people

        people_no_price = self.people_no_price

        cost_usd_micros = self.cost_usd_micros

        results = self.results.to_dict()

        refused = self.refused.to_dict()

        can_retry = self.can_retry

        retry_cost_usd_micros = self.retry_cost_usd_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "open": open_,
                "from_hour": from_hour,
                "to_hour": to_hour,
                "people": people,
                "people_no_price": people_no_price,
                "cost_usd_micros": cost_usd_micros,
                "results": results,
                "refused": refused,
                "can_retry": can_retry,
                "retry_cost_usd_micros": retry_cost_usd_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_cold_texts_refused import EmailMarketingColdTextsRefused  # noqa: PLC0415
        from ..models.email_marketing_cold_texts_results import EmailMarketingColdTextsResults  # noqa: PLC0415

        d = dict(src_dict)
        open_ = d.pop("open")

        from_hour = d.pop("from_hour")

        to_hour = d.pop("to_hour")

        people = d.pop("people")

        people_no_price = d.pop("people_no_price")

        cost_usd_micros = d.pop("cost_usd_micros")

        results = EmailMarketingColdTextsResults.from_dict(d.pop("results"))

        refused = EmailMarketingColdTextsRefused.from_dict(d.pop("refused"))

        can_retry = d.pop("can_retry")

        retry_cost_usd_micros = d.pop("retry_cost_usd_micros")

        email_marketing_cold_texts = cls(
            open_=open_,
            from_hour=from_hour,
            to_hour=to_hour,
            people=people,
            people_no_price=people_no_price,
            cost_usd_micros=cost_usd_micros,
            results=results,
            refused=refused,
            can_retry=can_retry,
            retry_cost_usd_micros=retry_cost_usd_micros,
        )

        email_marketing_cold_texts.additional_properties = d
        return email_marketing_cold_texts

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
