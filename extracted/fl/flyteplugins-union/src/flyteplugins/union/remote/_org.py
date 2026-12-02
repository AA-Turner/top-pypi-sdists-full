from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from flyte._initialize import ensure_client, get_client, get_init_config
from flyte.remote._common import ToJSONMixin
from flyte.syncify import syncify
from google.protobuf.descriptor import EnumDescriptor, FieldDescriptor
from google.protobuf.message import Message

from flyteplugins.union.internal.billing import definition_pb2 as billing_pb2
from flyteplugins.union.internal.common.identifier_pb2 import OrgIdentifier
from flyteplugins.union.internal.org import org_definition_pb2
from flyteplugins.union.internal.org.org_payload_pb2 import GetRequest
from flyteplugins.union.internal.org.org_service_connect import OrgServiceClient


def _enum_label(descriptor: EnumDescriptor, number: int, prefix: str) -> str:
    """``PLAN_TIER_V2_TEAM`` -> ``v2_team``; a value this client doesn't know yet -> its number."""
    value = descriptor.values_by_number.get(number)
    if value is None:
        return str(number)
    return value.name.removeprefix(prefix).lower()


def _is_deprecated(field: FieldDescriptor) -> bool:
    return field.GetOptions().deprecated


def _is_repeated(field: FieldDescriptor) -> bool:
    # protobuf 6.31+ has is_repeated and deprecates label; older releases have only label.
    is_repeated = getattr(field, "is_repeated", None)
    if is_repeated is not None:
        return bool(is_repeated)
    return field.label == FieldDescriptor.LABEL_REPEATED


def _field_value(msg: Message | None, field: FieldDescriptor) -> Any:
    """A field's value, or None when it is unset (or the message itself is absent).

    Limits and Entitlements use explicit presence (``optional``), so an unset field
    reads as None rather than as 0 / false. ``allowed_clouds`` is repeated and has no
    presence: empty reads as None too.
    """
    if msg is None:
        return None
    if _is_repeated(field):
        values = list(getattr(msg, field.name))
        return values or None
    if field.has_presence and not msg.HasField(field.name):
        return None
    return getattr(msg, field.name)


@dataclass(frozen=True)
class OrgLimitRow:
    """One limit or entitlement of an org: what it runs with, the tier default, and why they differ.

    ``value`` and ``tier_default`` are the raw proto values: an int for a limit (0 means
    unlimited), a bool for an entitlement, a list of strings for ``allowed_clouds``.
    ``tier_default`` is None when the org's plan has no tier defaults. ``status`` is
    ``"default"``, ``"lifted"`` (a per-org override above the tier default) or
    ``"enterprise"`` (gated to the Enterprise tier), or None when the server did not say.
    """

    name: str
    value: Any
    tier_default: Any
    status: str | None


@dataclass
class Org(ToJSONMixin):
    """A Union organization, with the limits and entitlements it runs with.

    Example:
        from flyteplugins.union.remote import Org

        org = Org.get()  # the org from flyte.init config
        org.plan_tier  # "v2_team"
        org.limits.max_concurrent_actions  # 0 means unlimited
        org.entitlements.private_control_plane_endpoint

        acme = Org.get(name="acme-prod")  # another org (Union-managed callers)
    """

    pb2: org_definition_pb2.Org

    @property
    def name(self) -> str:
        return self.pb2.info.id.name

    @property
    def _effective(self) -> org_definition_pb2.EffectiveLimits:
        return self.pb2.info.effective

    @property
    def plan_tier(self) -> str:
        """The org's billing plan, e.g. ``"v2_team"`` or ``"v2_enterprise"``; ``"unknown"`` when unset.

        Only Teams and Enterprise plans have tier defaults; for the others
        ``tier_defaults_version`` is empty.
        """
        tier = self.pb2.info.billing_info.billing_properties.plan_tier
        if tier == billing_pb2.PlanTier.PLAN_TIER_UNSPECIFIED:
            return "unknown"
        return _enum_label(billing_pb2.PlanTier.DESCRIPTOR, tier, "PLAN_TIER_")

    @property
    def tier_defaults_version(self) -> str:
        """The tier-defaults version the effective values were resolved against; empty without tier defaults."""
        return self._effective.tier_defaults_version

    @property
    def limits(self) -> org_definition_pb2.Limits:
        """The effective limits: each per-org override, else the tier default. 0 means unlimited."""
        return self._effective.limits

    @property
    def entitlements(self) -> org_definition_pb2.Entitlements:
        """The effective entitlements: each per-org override, else the tier default."""
        return self._effective.entitlements

    @property
    def tier_default_limits(self) -> org_definition_pb2.Limits | None:
        """The tier defaults for the org's plan, or None when the plan has none."""
        return self._effective.tier_default_limits if self._effective.HasField("tier_default_limits") else None

    @property
    def tier_default_entitlements(self) -> org_definition_pb2.Entitlements | None:
        """The tier-default entitlements for the org's plan, or None when the plan has none."""
        e = self._effective
        return e.tier_default_entitlements if e.HasField("tier_default_entitlements") else None

    @property
    def enterprise_triggers(self) -> list[str]:
        """What would move this org to Enterprise, e.g. ``["clusters", "private_networking"]``."""
        desc = org_definition_pb2.EnterpriseTrigger.DESCRIPTOR
        return [_enum_label(desc, t, "ENTERPRISE_TRIGGER_") for t in self._effective.enterprise_triggers]

    def limit_rows(self) -> list[OrgLimitRow]:
        """Every limit, in field-number order, skipping deprecated fields.

        Iterates the Limits descriptor, so a limit the server adds shows up once the
        stubs are regenerated, with no change here.
        """
        return self._rows(self.limits, self.tier_default_limits, self._effective.limit_status)

    def entitlement_rows(self) -> list[OrgLimitRow]:
        """Every entitlement, in field-number order, skipping deprecated fields."""
        return self._rows(self.entitlements, self.tier_default_entitlements, self._effective.entitlement_status)

    @staticmethod
    def _rows(effective: Message, tier_default: Message | None, statuses) -> list[OrgLimitRow]:
        status_desc = org_definition_pb2.LimitStatus.DESCRIPTOR
        rows = []
        descriptor = effective.DESCRIPTOR
        assert descriptor is not None
        for field in sorted(descriptor.fields, key=lambda f: f.number):
            if _is_deprecated(field):
                continue
            status = statuses.get(field.name)
            rows.append(
                OrgLimitRow(
                    name=field.name,
                    value=_field_value(effective, field),
                    tier_default=_field_value(tier_default, field),
                    status=None
                    if not status  # absent or UNSPECIFIED
                    else _enum_label(status_desc, status, "LIMIT_STATUS_"),
                )
            )
        return rows

    def __rich_repr__(self):
        yield "name", self.name
        yield "plan tier", self.plan_tier
        yield "tier defaults version", self.tier_defaults_version or "-"

    @syncify
    @classmethod
    async def get(cls, name: str | None = None) -> Org:
        """Get an org with its effective limits and entitlements.

        Args:
            name: The org to get. Defaults to the org in the flyte.init config. Reading
                another org needs a Union-managed identity.
        """
        ensure_client()
        client = get_client()
        name = name or get_init_config().org
        if not name:
            raise ValueError("No org given and none configured: pass name=, or set org in the flyte config.")
        svc = OrgServiceClient(**client.session_config.connect_kwargs())
        response = await svc.get(GetRequest(id=OrgIdentifier(name=name)))
        return cls(pb2=response.org)
