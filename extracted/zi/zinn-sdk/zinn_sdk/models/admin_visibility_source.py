from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_visibility_source_status import AdminVisibilitySourceStatus

if TYPE_CHECKING:
    from ..models.admin_connected_account import AdminConnectedAccount
    from ..models.admin_customer_campaign_delivery import AdminCustomerCampaignDelivery
    from ..models.admin_customer_dead_mailbox import AdminCustomerDeadMailbox
    from ..models.admin_customer_deploy import AdminCustomerDeploy
    from ..models.admin_customer_mail_outcome import AdminCustomerMailOutcome


T = TypeVar("T", bound="AdminVisibilitySource")


@_attrs_define
class AdminVisibilitySource:
    """One source's envelope. **Always present**, whatever happened — omitting an unreadable source launders a blind zero
    into a short list that looks complete.

        Attributes:
            key (str):
            status (AdminVisibilitySourceStatus): How a visibility source's read went. **Three values, deliberately** — an
                empty `items` under `ok` is a *positive assertion* that the customer holds nothing of this kind, and it must
                never be confused with a refusal or a failure. Collapsing these into a boolean re-creates the blind zero the
                endpoints exist to prevent.
            count (int | None): The number of rows read. `null` when the source was **not** read (`forbidden` or
                `unavailable`) — a `0` there would be exactly the lie this endpoint exists to stop, and no count is disclosed
                for a source the caller may not read.
            items (list[AdminConnectedAccount | AdminCustomerCampaignDelivery | AdminCustomerDeadMailbox |
                AdminCustomerDeploy | AdminCustomerMailOutcome]): The rows — `AdminConnectedAccount` on the connected-accounts
                endpoint, `AdminCustomerDeploy` on the deploys endpoint, `AdminCustomerMailOutcome` on the mail-outcomes
                endpoint (and `AdminCustomerCampaignDelivery` in its `campaign_deliveries` source). Always `[]` unless `status`
                is `ok`.
            detail (str): The missing permission key when `forbidden`; the exception when `unavailable`; empty when `ok`.
    """

    key: str
    status: AdminVisibilitySourceStatus
    count: int | None
    items: list[
        AdminConnectedAccount
        | AdminCustomerCampaignDelivery
        | AdminCustomerDeadMailbox
        | AdminCustomerDeploy
        | AdminCustomerMailOutcome
    ]
    detail: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_connected_account import AdminConnectedAccount  # noqa: PLC0415
        from ..models.admin_customer_campaign_delivery import AdminCustomerCampaignDelivery  # noqa: PLC0415
        from ..models.admin_customer_deploy import AdminCustomerDeploy  # noqa: PLC0415
        from ..models.admin_customer_mail_outcome import AdminCustomerMailOutcome  # noqa: PLC0415

        key = self.key

        status = self.status.value

        count: int | None
        count = self.count

        items = []
        for items_item_data in self.items:
            items_item: dict[str, Any]
            if isinstance(items_item_data, AdminConnectedAccount):
                items_item = items_item_data.to_dict()
            elif isinstance(items_item_data, AdminCustomerDeploy):
                items_item = items_item_data.to_dict()
            elif isinstance(items_item_data, AdminCustomerMailOutcome):
                items_item = items_item_data.to_dict()
            elif isinstance(items_item_data, AdminCustomerCampaignDelivery):
                items_item = items_item_data.to_dict()
            else:
                items_item = items_item_data.to_dict()

            items.append(items_item)

        detail = self.detail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "status": status,
                "count": count,
                "items": items,
                "detail": detail,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_connected_account import AdminConnectedAccount  # noqa: PLC0415
        from ..models.admin_customer_campaign_delivery import AdminCustomerCampaignDelivery  # noqa: PLC0415
        from ..models.admin_customer_dead_mailbox import AdminCustomerDeadMailbox  # noqa: PLC0415
        from ..models.admin_customer_deploy import AdminCustomerDeploy  # noqa: PLC0415
        from ..models.admin_customer_mail_outcome import AdminCustomerMailOutcome  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        status = AdminVisibilitySourceStatus(d.pop("status"))

        def _parse_count(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        count = _parse_count(d.pop("count"))

        items = []
        _items = d.pop("items")
        for items_item_data in _items:

            def _parse_items_item(
                data: object,
            ) -> (
                AdminConnectedAccount
                | AdminCustomerCampaignDelivery
                | AdminCustomerDeadMailbox
                | AdminCustomerDeploy
                | AdminCustomerMailOutcome
            ):
                try:
                    if not isinstance(data, dict):
                        raise TypeError()
                    items_item_type_0 = AdminConnectedAccount.from_dict(data)

                    return items_item_type_0
                except (TypeError, ValueError, AttributeError, KeyError):
                    pass
                try:
                    if not isinstance(data, dict):
                        raise TypeError()
                    items_item_type_1 = AdminCustomerDeploy.from_dict(data)

                    return items_item_type_1
                except (TypeError, ValueError, AttributeError, KeyError):
                    pass
                try:
                    if not isinstance(data, dict):
                        raise TypeError()
                    items_item_type_2 = AdminCustomerMailOutcome.from_dict(data)

                    return items_item_type_2
                except (TypeError, ValueError, AttributeError, KeyError):
                    pass
                try:
                    if not isinstance(data, dict):
                        raise TypeError()
                    items_item_type_3 = AdminCustomerCampaignDelivery.from_dict(data)

                    return items_item_type_3
                except (TypeError, ValueError, AttributeError, KeyError):
                    pass
                if not isinstance(data, dict):
                    raise TypeError()
                items_item_type_4 = AdminCustomerDeadMailbox.from_dict(data)

                return items_item_type_4

            items_item = _parse_items_item(items_item_data)

            items.append(items_item)

        detail = d.pop("detail")

        admin_visibility_source = cls(
            key=key,
            status=status,
            count=count,
            items=items,
            detail=detail,
        )

        admin_visibility_source.additional_properties = d
        return admin_visibility_source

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
