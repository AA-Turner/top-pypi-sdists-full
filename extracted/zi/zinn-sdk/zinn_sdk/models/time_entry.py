from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.time_entry_rate_kind import TimeEntryRateKind
from ..models.time_entry_rate_scope import TimeEntryRateScope
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.time_entry_proof import TimeEntryProof


T = TypeVar("T", bound="TimeEntry")


@_attrs_define
class TimeEntry:
    """
    Attributes:
        id (UUID):
        project_id (UUID):
        work_date (datetime.date):
        minutes (int): ⛔ An INTEGER of minutes. There is no `hours` field on this API: an hours-as-float duration re-
            enters the money through the rate and no rounding point can recover it.
        duration_label (str): Presentational only — never multiplied by anything. Example: 2h 30m.
        billable (bool):
        created_at (datetime.datetime):
        user_id (None | Unset | UUID):
        user_name (None | str | Unset): The team member who logged it (name, or e-mail when no name is set).
        proofs (list[TimeEntryProof] | Unset):
        project_name (str | Unset):
        task_id (None | Unset | UUID):
        task_name (str | Unset):
        client_id (None | Unset | UUID):
        board_card_id (None | Unset | UUID): The Boards card this time was logged against, if any.
        description (str | Unset):
        billing_run_id (None | Unset | UUID): The run that invoiced this entry. `null` means it is still outstanding.
        billed_rate_minor_per_hour (int | None | Unset):
        billed_amount_minor (int | None | Unset): What was actually charged, frozen at billing time so the document can
            be re-derived years later even if every rate card has since changed.
        billed_currency (None | str | Unset):
        billed_under_fixed_price (bool | Unset): TRUE when these minutes were rolled into a task's FIXED price rather
            than charged by the hour. `billed_amount_minor` is then 0 and that zero is correct — read this flag, not the
            amount.
        rate_minor_per_hour (int | None | Unset): The rate that WOULD apply, resolved against this entry's own
            `work_date`, for an entry not yet billed. ⛔ `null` means **unpriced**, not free: work with no rate card is never
            invoiced at zero, because that would take it out of the unbilled pool for ever.
        rate_scope (TimeEntryRateScope | Unset): Which rate card won, so a surprising invoice can be explained.
        rate_kind (TimeEntryRateKind | Unset):
    """

    id: UUID
    project_id: UUID
    work_date: datetime.date
    minutes: int
    duration_label: str
    billable: bool
    created_at: datetime.datetime
    user_id: None | Unset | UUID = UNSET
    user_name: None | str | Unset = UNSET
    proofs: list[TimeEntryProof] | Unset = UNSET
    project_name: str | Unset = UNSET
    task_id: None | Unset | UUID = UNSET
    task_name: str | Unset = UNSET
    client_id: None | Unset | UUID = UNSET
    board_card_id: None | Unset | UUID = UNSET
    description: str | Unset = UNSET
    billing_run_id: None | Unset | UUID = UNSET
    billed_rate_minor_per_hour: int | None | Unset = UNSET
    billed_amount_minor: int | None | Unset = UNSET
    billed_currency: None | str | Unset = UNSET
    billed_under_fixed_price: bool | Unset = UNSET
    rate_minor_per_hour: int | None | Unset = UNSET
    rate_scope: TimeEntryRateScope | Unset = UNSET
    rate_kind: TimeEntryRateKind | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        project_id = str(self.project_id)

        work_date = self.work_date.isoformat()

        minutes = self.minutes

        duration_label = self.duration_label

        billable = self.billable

        created_at = self.created_at.isoformat()

        user_id: None | str | Unset
        if isinstance(self.user_id, Unset):
            user_id = UNSET
        elif isinstance(self.user_id, UUID):
            user_id = str(self.user_id)
        else:
            user_id = self.user_id

        user_name: None | str | Unset
        if isinstance(self.user_name, Unset):
            user_name = UNSET
        else:
            user_name = self.user_name

        proofs: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.proofs, Unset):
            proofs = []
            for proofs_item_data in self.proofs:
                proofs_item = proofs_item_data.to_dict()
                proofs.append(proofs_item)

        project_name = self.project_name

        task_id: None | str | Unset
        if isinstance(self.task_id, Unset):
            task_id = UNSET
        elif isinstance(self.task_id, UUID):
            task_id = str(self.task_id)
        else:
            task_id = self.task_id

        task_name = self.task_name

        client_id: None | str | Unset
        if isinstance(self.client_id, Unset):
            client_id = UNSET
        elif isinstance(self.client_id, UUID):
            client_id = str(self.client_id)
        else:
            client_id = self.client_id

        board_card_id: None | str | Unset
        if isinstance(self.board_card_id, Unset):
            board_card_id = UNSET
        elif isinstance(self.board_card_id, UUID):
            board_card_id = str(self.board_card_id)
        else:
            board_card_id = self.board_card_id

        description = self.description

        billing_run_id: None | str | Unset
        if isinstance(self.billing_run_id, Unset):
            billing_run_id = UNSET
        elif isinstance(self.billing_run_id, UUID):
            billing_run_id = str(self.billing_run_id)
        else:
            billing_run_id = self.billing_run_id

        billed_rate_minor_per_hour: int | None | Unset
        if isinstance(self.billed_rate_minor_per_hour, Unset):
            billed_rate_minor_per_hour = UNSET
        else:
            billed_rate_minor_per_hour = self.billed_rate_minor_per_hour

        billed_amount_minor: int | None | Unset
        if isinstance(self.billed_amount_minor, Unset):
            billed_amount_minor = UNSET
        else:
            billed_amount_minor = self.billed_amount_minor

        billed_currency: None | str | Unset
        if isinstance(self.billed_currency, Unset):
            billed_currency = UNSET
        else:
            billed_currency = self.billed_currency

        billed_under_fixed_price = self.billed_under_fixed_price

        rate_minor_per_hour: int | None | Unset
        if isinstance(self.rate_minor_per_hour, Unset):
            rate_minor_per_hour = UNSET
        else:
            rate_minor_per_hour = self.rate_minor_per_hour

        rate_scope: str | Unset = UNSET
        if not isinstance(self.rate_scope, Unset):
            rate_scope = self.rate_scope.value

        rate_kind: str | Unset = UNSET
        if not isinstance(self.rate_kind, Unset):
            rate_kind = self.rate_kind.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "project_id": project_id,
                "work_date": work_date,
                "minutes": minutes,
                "duration_label": duration_label,
                "billable": billable,
                "created_at": created_at,
            }
        )
        if user_id is not UNSET:
            field_dict["user_id"] = user_id
        if user_name is not UNSET:
            field_dict["user_name"] = user_name
        if proofs is not UNSET:
            field_dict["proofs"] = proofs
        if project_name is not UNSET:
            field_dict["project_name"] = project_name
        if task_id is not UNSET:
            field_dict["task_id"] = task_id
        if task_name is not UNSET:
            field_dict["task_name"] = task_name
        if client_id is not UNSET:
            field_dict["client_id"] = client_id
        if board_card_id is not UNSET:
            field_dict["board_card_id"] = board_card_id
        if description is not UNSET:
            field_dict["description"] = description
        if billing_run_id is not UNSET:
            field_dict["billing_run_id"] = billing_run_id
        if billed_rate_minor_per_hour is not UNSET:
            field_dict["billed_rate_minor_per_hour"] = billed_rate_minor_per_hour
        if billed_amount_minor is not UNSET:
            field_dict["billed_amount_minor"] = billed_amount_minor
        if billed_currency is not UNSET:
            field_dict["billed_currency"] = billed_currency
        if billed_under_fixed_price is not UNSET:
            field_dict["billed_under_fixed_price"] = billed_under_fixed_price
        if rate_minor_per_hour is not UNSET:
            field_dict["rate_minor_per_hour"] = rate_minor_per_hour
        if rate_scope is not UNSET:
            field_dict["rate_scope"] = rate_scope
        if rate_kind is not UNSET:
            field_dict["rate_kind"] = rate_kind

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.time_entry_proof import TimeEntryProof  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        project_id = UUID(d.pop("project_id"))

        work_date = datetime.date.fromisoformat(d.pop("work_date"))

        minutes = d.pop("minutes")

        duration_label = d.pop("duration_label")

        billable = d.pop("billable")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_user_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                user_id_type_0 = UUID(data)

                return user_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        user_id = _parse_user_id(d.pop("user_id", UNSET))

        def _parse_user_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        user_name = _parse_user_name(d.pop("user_name", UNSET))

        _proofs = d.pop("proofs", UNSET)
        proofs: list[TimeEntryProof] | Unset = UNSET
        if _proofs is not UNSET:
            proofs = []
            for proofs_item_data in _proofs:
                proofs_item = TimeEntryProof.from_dict(proofs_item_data)

                proofs.append(proofs_item)

        project_name = d.pop("project_name", UNSET)

        def _parse_task_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                task_id_type_0 = UUID(data)

                return task_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        task_id = _parse_task_id(d.pop("task_id", UNSET))

        task_name = d.pop("task_name", UNSET)

        def _parse_client_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                client_id_type_0 = UUID(data)

                return client_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        client_id = _parse_client_id(d.pop("client_id", UNSET))

        def _parse_board_card_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                board_card_id_type_0 = UUID(data)

                return board_card_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        board_card_id = _parse_board_card_id(d.pop("board_card_id", UNSET))

        description = d.pop("description", UNSET)

        def _parse_billing_run_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                billing_run_id_type_0 = UUID(data)

                return billing_run_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        billing_run_id = _parse_billing_run_id(d.pop("billing_run_id", UNSET))

        def _parse_billed_rate_minor_per_hour(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        billed_rate_minor_per_hour = _parse_billed_rate_minor_per_hour(d.pop("billed_rate_minor_per_hour", UNSET))

        def _parse_billed_amount_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        billed_amount_minor = _parse_billed_amount_minor(d.pop("billed_amount_minor", UNSET))

        def _parse_billed_currency(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        billed_currency = _parse_billed_currency(d.pop("billed_currency", UNSET))

        billed_under_fixed_price = d.pop("billed_under_fixed_price", UNSET)

        def _parse_rate_minor_per_hour(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        rate_minor_per_hour = _parse_rate_minor_per_hour(d.pop("rate_minor_per_hour", UNSET))

        _rate_scope = d.pop("rate_scope", UNSET)
        rate_scope: TimeEntryRateScope | Unset
        if isinstance(_rate_scope, Unset):
            rate_scope = UNSET
        else:
            rate_scope = TimeEntryRateScope(_rate_scope)

        _rate_kind = d.pop("rate_kind", UNSET)
        rate_kind: TimeEntryRateKind | Unset
        if isinstance(_rate_kind, Unset):
            rate_kind = UNSET
        else:
            rate_kind = TimeEntryRateKind(_rate_kind)

        time_entry = cls(
            id=id,
            project_id=project_id,
            work_date=work_date,
            minutes=minutes,
            duration_label=duration_label,
            billable=billable,
            created_at=created_at,
            user_id=user_id,
            user_name=user_name,
            proofs=proofs,
            project_name=project_name,
            task_id=task_id,
            task_name=task_name,
            client_id=client_id,
            board_card_id=board_card_id,
            description=description,
            billing_run_id=billing_run_id,
            billed_rate_minor_per_hour=billed_rate_minor_per_hour,
            billed_amount_minor=billed_amount_minor,
            billed_currency=billed_currency,
            billed_under_fixed_price=billed_under_fixed_price,
            rate_minor_per_hour=rate_minor_per_hour,
            rate_scope=rate_scope,
            rate_kind=rate_kind,
        )

        return time_entry
