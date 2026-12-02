from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="TicketDeflectionAnswer")


@_attrs_define
class TicketDeflectionAnswer:
    """The AI answer in front of the ticket form (s1014 L39). ⛔ Never blocks the ticket: the form always offers "Still need
    help? Send it to the team" beside it.

        Attributes:
            text (str): In the customer's language. Empty when it failed.
            grounded (bool): False when the AI said the material does not cover the problem.
            cited_slugs (list[str]): Slugs of the KB articles it used (only ones we supplied).
            failure (str): Empty when it answered; otherwise the failure class (`provider_outage`, `rate_limited`,
                `refused`, `our_fault`, …) so the form can say which kind it was.
    """

    text: str
    grounded: bool
    cited_slugs: list[str]
    failure: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        text = self.text

        grounded = self.grounded

        cited_slugs = self.cited_slugs

        failure = self.failure

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "text": text,
                "grounded": grounded,
                "cited_slugs": cited_slugs,
                "failure": failure,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        text = d.pop("text")

        grounded = d.pop("grounded")

        cited_slugs = cast(list[str], d.pop("cited_slugs"))

        failure = d.pop("failure")

        ticket_deflection_answer = cls(
            text=text,
            grounded=grounded,
            cited_slugs=cited_slugs,
            failure=failure,
        )

        ticket_deflection_answer.additional_properties = d
        return ticket_deflection_answer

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
