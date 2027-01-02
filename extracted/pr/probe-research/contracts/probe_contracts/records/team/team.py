"""Team: the people, the plan they are on and what they have used of it."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar

from pydantic import Field

from ..field_facts import OPEN_FIELD, Column, FieldFacts, Unit, ValueType, Worked
from ..file import FileStorage
from ..records import Record
from .vocabulary import Tier


class Team(Record):
    """A team (a "customer" in the code and the API)."""

    table: ClassVar[str] = "customers"

    customer_id: Annotated[str, FieldFacts("Team", ValueType.TEXT)]
    display_name: Annotated[str, FieldFacts("Name", ValueType.NAME)]
    picture_sha256: Annotated[str | None, FieldFacts("Picture version", ValueType.TEXT)] = None
    picture_uri: Annotated[str | None, FieldFacts("Picture location", ValueType.LINK)] = None
    status: Annotated[str, FieldFacts("State", ValueType.STATUS)]
    plan: Annotated[Tier | None, FieldFacts("Plan", ValueType.CHOICE, home=Column("tier", table="org_tiers"))] = None
    seats: Annotated[int | None, FieldFacts("Seats", ValueType.COUNT, home=Column("seats", table="org_tiers"))] = None
    retention_days: Annotated[int | None, FieldFacts("Days data is kept", ValueType.COUNT, home=Column("retention_days", table="tier_entitlements"))] = None
    trial_ends_at: Annotated[datetime | None, FieldFacts("Trial ends", ValueType.TIME, home=Worked("app.accounts.billing.entitlements:resolve"))] = None
    limits: Annotated[dict | None, FieldFacts("Limits", ValueType.BLOCK, home=Worked("app.accounts.billing.entitlements:resolve"))] = None
    billing_status: Annotated[str | None, FieldFacts("Billing", ValueType.STATUS, home=Column("status", table="billing_accounts"))] = None
    current_period_end: Annotated[datetime | None, FieldFacts("Renews", ValueType.TIME, home=Column("current_period_end", table="billing_accounts"))] = None
    cancel_at: Annotated[datetime | None, FieldFacts("Ends", ValueType.TIME, home=Column("cancel_at", table="billing_accounts"))] = None
    extra_credits_limit_usd: Annotated[float | None, FieldFacts("Extra credit limit", ValueType.NUMBER, unit=Unit.USD, home=Column("extra_credits_limit_usd", table="billing_accounts"))] = None
    storage_bytes: Annotated[int | None, FieldFacts("Storage now", ValueType.NUMBER, unit=Unit.BYTE, home=Worked("app.accounts.billing.storage_guard:read_shown_usage"))] = None
    is_ai_paused: Annotated[bool | None, FieldFacts("AI paused", ValueType.YES_NO, home=Worked("app.accounts.billing.credits.credits:is_out_of_credits"))] = None
    is_upload_paused: Annotated[bool | None, FieldFacts("Uploads paused", ValueType.YES_NO, home=Worked("app.accounts.billing.storage_guard:is_upload_paused"))] = None
    billed_storage_bytes: Annotated[int | None, FieldFacts("Storage billed", ValueType.NUMBER, unit=Unit.BYTE, home=Column("bytes", table="storage_readings"))] = None
    generation_enabled: Annotated[bool | None, FieldFacts("Probe writes summaries", ValueType.YES_NO, home=Column("generation_enabled", table="tenant_settings"))] = None
    has_workspace: Annotated[bool | None, FieldFacts("Has a workspace", ValueType.YES_NO, home=Worked("app.projects.workspaces.first_workspace:has_own_workspace"))] = None
    file_storage: Annotated[FileStorage | None, FieldFacts("Files kept in", ValueType.CHOICE, home=Column("file_storage", table="tenant_settings"))] = None
    preferences: Annotated[dict, OPEN_FIELD] = Field(default_factory=dict)
    created_at: Annotated[datetime, FieldFacts("Joined", ValueType.TIME)]
