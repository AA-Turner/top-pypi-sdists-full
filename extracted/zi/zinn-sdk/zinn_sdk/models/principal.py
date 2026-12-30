from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_bounce import EmailBounce
    from ..models.email_warning import EmailWarning
    from ..models.membership import Membership
    from ..models.principal_account_restrictions_item import PrincipalAccountRestrictionsItem
    from ..models.principal_capabilities import PrincipalCapabilities
    from ..models.user import User


T = TypeVar("T", bound="Principal")


@_attrs_define
class Principal:
    """
    Attributes:
        user (User):
        capabilities (PrincipalCapabilities): What this **deployment** is wired to do — not what this person is
            permitted to do. ⛔ The two fail differently: a missing permission means the control is correctly absent, while a
            missing capability means the control is present, the person is entitled to press it, and the backend refuses
            **after** a confirmation dialog. A console gates its UI on both.

            `impersonation` — whether staff can open a customer's dashboard as them. True exactly when this deployment holds
            a grant signing key. Wired from the same object the feature uses, so it cannot drift from the behaviour it
            describes. Example: {'impersonation': True}.
        memberships (list[Membership]): The user's org memberships and roles.
        account_restrictions (list[PrincipalAccountRestrictionsItem] | Unset): The organisations this person reaches
            that are in **bad standing** and are therefore locked to billing. While an org is listed here every non-billing
            endpoint answers `403` with code `ACCOUNT_RESTRICTED` for it — tools, backup downloads, site moves, exports and
            the API/CLI alike — and only billing, subscriptions and the org's own record stay open. Empty for an account in
            good standing. Re-read on every request, so paying what is owed lifts it at once.
        email_warning (EmailWarning | None | Unset): This person's own address is a real mailbox whose inbox was FULL
            when they signed up, so our e-mails may bounce; the dashboard shows a banner asking them to clear it. `null`
            when there is nothing to say, and once the day-long check expires.
        email_bounce (EmailBounce | None | Unset): EMAILBOUNCE (owner plan 2026-12-15): our mail to this person's own
            address hard-bounced, so the dashboard shows a bar asking them to update it (the change sends its code to the
            NEW address only). `null` when the address is not flagged; the flag clears when they change it or a later re-
            check finds the mailbox deliverable.
        is_staff (bool | None | Unset): HOSTILE1116 (2026-11-16): whether this person is a member of a staff
            organisation, the same test the engine applies to every staff-only route. A membership `role` cannot answer it,
            because customer organisations have a `manager` role too. The admin console shows a "not a staff account" screen
            and calls no staff endpoint unless this is `true`; it fails closed, so `null` (the engine did not compute it) is
            treated as not staff.
        signup_device_wanted (bool | Unset): Whether the web console should send its browser id once, as `device_id` on
            `PATCH /v1/me`. `true` only for the owner of a new account while the platform has this switched on, and `false`
            again once the id is stored.
    """

    user: User
    capabilities: PrincipalCapabilities
    memberships: list[Membership]
    account_restrictions: list[PrincipalAccountRestrictionsItem] | Unset = UNSET
    email_warning: EmailWarning | None | Unset = UNSET
    email_bounce: EmailBounce | None | Unset = UNSET
    is_staff: bool | None | Unset = UNSET
    signup_device_wanted: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.email_bounce import EmailBounce  # noqa: PLC0415
        from ..models.email_warning import EmailWarning  # noqa: PLC0415

        user = self.user.to_dict()

        capabilities = self.capabilities.to_dict()

        memberships = []
        for memberships_item_data in self.memberships:
            memberships_item = memberships_item_data.to_dict()
            memberships.append(memberships_item)

        account_restrictions: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.account_restrictions, Unset):
            account_restrictions = []
            for account_restrictions_item_data in self.account_restrictions:
                account_restrictions_item = account_restrictions_item_data.to_dict()
                account_restrictions.append(account_restrictions_item)

        email_warning: dict[str, Any] | None | Unset
        if isinstance(self.email_warning, Unset):
            email_warning = UNSET
        elif isinstance(self.email_warning, EmailWarning):
            email_warning = self.email_warning.to_dict()
        else:
            email_warning = self.email_warning

        email_bounce: dict[str, Any] | None | Unset
        if isinstance(self.email_bounce, Unset):
            email_bounce = UNSET
        elif isinstance(self.email_bounce, EmailBounce):
            email_bounce = self.email_bounce.to_dict()
        else:
            email_bounce = self.email_bounce

        is_staff: bool | None | Unset
        if isinstance(self.is_staff, Unset):
            is_staff = UNSET
        else:
            is_staff = self.is_staff

        signup_device_wanted = self.signup_device_wanted

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "user": user,
                "capabilities": capabilities,
                "memberships": memberships,
            }
        )
        if account_restrictions is not UNSET:
            field_dict["account_restrictions"] = account_restrictions
        if email_warning is not UNSET:
            field_dict["email_warning"] = email_warning
        if email_bounce is not UNSET:
            field_dict["email_bounce"] = email_bounce
        if is_staff is not UNSET:
            field_dict["is_staff"] = is_staff
        if signup_device_wanted is not UNSET:
            field_dict["signup_device_wanted"] = signup_device_wanted

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_bounce import EmailBounce  # noqa: PLC0415
        from ..models.email_warning import EmailWarning  # noqa: PLC0415
        from ..models.membership import Membership  # noqa: PLC0415
        from ..models.principal_account_restrictions_item import PrincipalAccountRestrictionsItem  # noqa: PLC0415
        from ..models.principal_capabilities import PrincipalCapabilities  # noqa: PLC0415
        from ..models.user import User  # noqa: PLC0415

        d = dict(src_dict)
        user = User.from_dict(d.pop("user"))

        capabilities = PrincipalCapabilities.from_dict(d.pop("capabilities"))

        memberships = []
        _memberships = d.pop("memberships")
        for memberships_item_data in _memberships:
            memberships_item = Membership.from_dict(memberships_item_data)

            memberships.append(memberships_item)

        _account_restrictions = d.pop("account_restrictions", UNSET)
        account_restrictions: list[PrincipalAccountRestrictionsItem] | Unset = UNSET
        if _account_restrictions is not UNSET:
            account_restrictions = []
            for account_restrictions_item_data in _account_restrictions:
                account_restrictions_item = PrincipalAccountRestrictionsItem.from_dict(account_restrictions_item_data)

                account_restrictions.append(account_restrictions_item)

        def _parse_email_warning(data: object) -> EmailWarning | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                email_warning_type_0 = EmailWarning.from_dict(data)

                return email_warning_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(EmailWarning | None | Unset, data)

        email_warning = _parse_email_warning(d.pop("email_warning", UNSET))

        def _parse_email_bounce(data: object) -> EmailBounce | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                email_bounce_type_0 = EmailBounce.from_dict(data)

                return email_bounce_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(EmailBounce | None | Unset, data)

        email_bounce = _parse_email_bounce(d.pop("email_bounce", UNSET))

        def _parse_is_staff(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        is_staff = _parse_is_staff(d.pop("is_staff", UNSET))

        signup_device_wanted = d.pop("signup_device_wanted", UNSET)

        principal = cls(
            user=user,
            capabilities=capabilities,
            memberships=memberships,
            account_restrictions=account_restrictions,
            email_warning=email_warning,
            email_bounce=email_bounce,
            is_staff=is_staff,
            signup_device_wanted=signup_device_wanted,
        )

        principal.additional_properties = d
        return principal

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
