from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.adoption_counts import AdoptionCounts
    from ..models.adoption_line_row import AdoptionLineRow


T = TypeVar("T", bound="AdoptionFeature")


@_attrs_define
class AdoptionFeature:
    """
    Attributes:
        key (str):
        name (str): The feature in the customer's words.
        group (str): Heading this feature is listed under.
        instrumented (bool): `false` means we cannot see usage — either no signal is registered or the read failed.
            **Every count is then `null`, never `0`** (§2.44).
        not_instrumented_because (str): Why, when `instrumented` is false. Never blank in that case.
        signal (str): The table the counts came from, e.g. `hosting.SiteBackup`. Served so a disputed figure is answered
            with a query rather than an argument.
        entitlement (str): The boolean grant key gating it
        gated (bool): When false the feature is included for everyone, so `entitled` is `null` — NOT 100%. A percentage
            with no distinct population behind it is a number with no question behind it.
        lines (list[str]):
        estate (AdoptionCounts): Organisations in each state. The four states PARTITION the population exactly: `active
            + dormant + tried_once + never == population`, and `used_ever` is the first three. A fifth silent bucket is how
            an adoption percentage quietly under-reports.
        estate_rate (None | str):
        estate_active_rate (None | str):
        entitled (AdoptionCounts): Organisations in each state. The four states PARTITION the population exactly:
            `active + dormant + tried_once + never == population`, and `used_ever` is the first three. A fifth silent bucket
            is how an adoption percentage quietly under-reports.
        entitled_rate (None | str):
        entitled_active_rate (None | str):
        by_line (list[AdoptionLineRow]): One row per product line the estate touches. An organisation on several lines
            appears under EACH of them, so these sum to more than `estate`.
        paid (AdoptionCounts | None): Organisations that bought it. `null` when it is not sold separately.
        paying_not_using (int | None): Bought it and is NOT active. The churn list before it becomes a churn, and the
            reason the paid half of this report exists.
        paying_not_using_rate (None | str):
        unattributed (int): Rows in the signal carrying no organisation, so counted in nothing above. Reported rather
            than dropped: a truncation nobody states reads as a complete count.
    """

    key: str
    name: str
    group: str
    instrumented: bool
    not_instrumented_because: str
    signal: str
    entitlement: str
    gated: bool
    lines: list[str]
    estate: AdoptionCounts
    estate_rate: None | str
    estate_active_rate: None | str
    entitled: AdoptionCounts
    entitled_rate: None | str
    entitled_active_rate: None | str
    by_line: list[AdoptionLineRow]
    paid: AdoptionCounts | None
    paying_not_using: int | None
    paying_not_using_rate: None | str
    unattributed: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.adoption_counts import AdoptionCounts  # noqa: PLC0415

        key = self.key

        name = self.name

        group = self.group

        instrumented = self.instrumented

        not_instrumented_because = self.not_instrumented_because

        signal = self.signal

        entitlement = self.entitlement

        gated = self.gated

        lines = self.lines

        estate = self.estate.to_dict()

        estate_rate: None | str
        estate_rate = self.estate_rate

        estate_active_rate: None | str
        estate_active_rate = self.estate_active_rate

        entitled = self.entitled.to_dict()

        entitled_rate: None | str
        entitled_rate = self.entitled_rate

        entitled_active_rate: None | str
        entitled_active_rate = self.entitled_active_rate

        by_line = []
        for by_line_item_data in self.by_line:
            by_line_item = by_line_item_data.to_dict()
            by_line.append(by_line_item)

        paid: dict[str, Any] | None
        if isinstance(self.paid, AdoptionCounts):
            paid = self.paid.to_dict()
        else:
            paid = self.paid

        paying_not_using: int | None
        paying_not_using = self.paying_not_using

        paying_not_using_rate: None | str
        paying_not_using_rate = self.paying_not_using_rate

        unattributed = self.unattributed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "name": name,
                "group": group,
                "instrumented": instrumented,
                "not_instrumented_because": not_instrumented_because,
                "signal": signal,
                "entitlement": entitlement,
                "gated": gated,
                "lines": lines,
                "estate": estate,
                "estate_rate": estate_rate,
                "estate_active_rate": estate_active_rate,
                "entitled": entitled,
                "entitled_rate": entitled_rate,
                "entitled_active_rate": entitled_active_rate,
                "by_line": by_line,
                "paid": paid,
                "paying_not_using": paying_not_using,
                "paying_not_using_rate": paying_not_using_rate,
                "unattributed": unattributed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.adoption_counts import AdoptionCounts  # noqa: PLC0415
        from ..models.adoption_line_row import AdoptionLineRow  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        name = d.pop("name")

        group = d.pop("group")

        instrumented = d.pop("instrumented")

        not_instrumented_because = d.pop("not_instrumented_because")

        signal = d.pop("signal")

        entitlement = d.pop("entitlement")

        gated = d.pop("gated")

        lines = cast(list[str], d.pop("lines"))

        estate = AdoptionCounts.from_dict(d.pop("estate"))

        def _parse_estate_rate(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        estate_rate = _parse_estate_rate(d.pop("estate_rate"))

        def _parse_estate_active_rate(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        estate_active_rate = _parse_estate_active_rate(d.pop("estate_active_rate"))

        entitled = AdoptionCounts.from_dict(d.pop("entitled"))

        def _parse_entitled_rate(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        entitled_rate = _parse_entitled_rate(d.pop("entitled_rate"))

        def _parse_entitled_active_rate(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        entitled_active_rate = _parse_entitled_active_rate(d.pop("entitled_active_rate"))

        by_line = []
        _by_line = d.pop("by_line")
        for by_line_item_data in _by_line:
            by_line_item = AdoptionLineRow.from_dict(by_line_item_data)

            by_line.append(by_line_item)

        def _parse_paid(data: object) -> AdoptionCounts | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                paid_type_1 = AdoptionCounts.from_dict(data)

                return paid_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdoptionCounts | None, data)

        paid = _parse_paid(d.pop("paid"))

        def _parse_paying_not_using(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        paying_not_using = _parse_paying_not_using(d.pop("paying_not_using"))

        def _parse_paying_not_using_rate(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        paying_not_using_rate = _parse_paying_not_using_rate(d.pop("paying_not_using_rate"))

        unattributed = d.pop("unattributed")

        adoption_feature = cls(
            key=key,
            name=name,
            group=group,
            instrumented=instrumented,
            not_instrumented_because=not_instrumented_because,
            signal=signal,
            entitlement=entitlement,
            gated=gated,
            lines=lines,
            estate=estate,
            estate_rate=estate_rate,
            estate_active_rate=estate_active_rate,
            entitled=entitled,
            entitled_rate=entitled_rate,
            entitled_active_rate=entitled_active_rate,
            by_line=by_line,
            paid=paid,
            paying_not_using=paying_not_using,
            paying_not_using_rate=paying_not_using_rate,
            unattributed=unattributed,
        )

        adoption_feature.additional_properties = d
        return adoption_feature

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
