"""
Runtime governance: the rules a mission runs under once it has started, kept on its gateway profile and chosen for
it through its DNA. Plan: docs/plans/active/dna-governance-and-one-trace-2026-12-20.md (guardianhub), part A.

    GatewayProfile.runtime_policy   a RuntimePolicy (the profile also holds which gates run before execution)
    MissionBlueprintDNA.governance  a DNAGovernance: the profile it names (wins over the purpose / lineage match)
                                    and overrides that may only tighten that profile

Sutram resolves the profile once per run and stamps metadata.governance = {profile, matched_by, policy}; every
agent reads it through guardianhub.agents.governance.policy(metadata). Every part is optional: what a policy leaves
out comes from the agent's defaults, then the platform's.
"""
from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from guardianhub.models.registry.registry import register_model


class _Strict(BaseModel):
    # A misspelt rule must fail loudly: a dropped "hold_at" would quietly run on the default
    model_config = ConfigDict(extra="forbid")


class RiskPolicy(_Strict):
    hold_at: Optional[float] = Field(None, ge=0, le=1, description="The tactical audit's risk from which a person reviews the plan")
    halt_at: Optional[float] = Field(None, ge=0, le=1, description="The risk from which the mission ends")
    on_halt: Optional[Literal["review", "halt"]] = Field(
        None, description="review: an audit HALT below halt_at is held for a person; halt: every HALT ends the mission")


class BudgetPolicy(_Strict):
    usd: Optional[float] = Field(None, ge=0, description="LLM cost limit per run (0: none)")
    tokens: Optional[float] = Field(None, ge=0, description="LLM token limit per run (0: none)")
    on_over: Optional[Literal["warn", "hold"]] = Field(None, description="Past the limit: a card only, or hold for a person")


class PlanPolicy(_Strict):
    min_confidence: Optional[float] = Field(None, ge=0, le=1, description="A plan below this confidence is held")


class StepPolicy(_Strict):
    hold: Optional[List[Literal["write", "destructive", "external_send"]]] = Field(
        None, description="Tool risk classes whose steps wait for a person before they run")


class PurposePolicy(_Strict):
    required: Optional[bool] = Field(None, description="The mission holds at PURPOSE until it has a DPDP purpose")


class ReviewPolicy(_Strict):
    approver: Optional[str] = Field(None, description="Who clears a hold: a gate actor expression")
    timeout_hours: Optional[float] = Field(None, gt=0, description="No decision in this time is a rejection")


@register_model
class RuntimePolicy(_Strict):
    mode: Optional[Literal["shadow", "enforce"]] = Field(
        None, description="shadow: evaluate and record 'would hold'; enforce: hold as declared")
    risk: Optional[RiskPolicy] = None
    budget: Optional[BudgetPolicy] = None
    plan: Optional[PlanPolicy] = None
    steps: Optional[StepPolicy] = None
    purpose: Optional[PurposePolicy] = None
    review: Optional[ReviewPolicy] = None


Allowance = Literal["allow", "ask", "never"]


@register_model
class AbilitiesPolicy(_Strict):
    """What a mission may do, in words that hold for every agent (guardianhub.agents.abilities). ask: a person approves."""
    mode: Optional[Literal["shadow", "enforce"]] = Field(None, description="shadow: only record what would be refused")
    read_client_data: Optional[Allowance] = Field(None, description="A client's files, forms, mail")
    read_systems: Optional[Allowance] = Field(None, description="Logs, metrics, database reads")
    search_library: Optional[Allowance] = Field(None, description="The law and document libraries")
    search_web: Optional[Allowance] = Field(None, description="Web search, opening public pages")
    change_data: Optional[Allowance] = Field(None, description="Writes to a database, a ticket, a running system")
    delete_data: Optional[Allowance] = Field(None, description="Removing records or files")
    send_outside: Optional[Allowance] = Field(None, description="Mail, messages, pull requests, posts")
    run_commands: Optional[Allowance] = Field(None, description="Shell, code")


@register_model
class DNAGovernance(_Strict):
    profile: Optional[str] = Field(None, description="The gateway profile that governs missions of this DNA")
    overrides: Optional[RuntimePolicy] = Field(None, description="Tighter rules than the profile's; never looser")
