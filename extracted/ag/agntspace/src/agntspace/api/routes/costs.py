"""Cost tracking API — usage, budgets, and spending dashboard."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

router = APIRouter(prefix="/costs", tags=["costs"])


class BudgetUpdate(BaseModel):
    daily: float | None = Field(default=None, ge=0)
    monthly: float | None = Field(default=None, ge=0)
    enforce: bool | None = None


class InferenceBudgetPolicyUpdate(BaseModel):
    task_budget: float | None = Field(default=None, ge=0)
    independent_task_budget: float | None = Field(default=None, ge=0)
    project_budgets: dict[str, float] = Field(default_factory=dict, max_length=200)


def _inference_budget_policy(request: Request) -> dict:
    costs = request.app.state.settings_service.get_section("costs") or {}
    projects = costs.get("project_budgets")
    if not isinstance(projects, dict):
        projects = {}
    return {
        "task_budget": float(costs.get("task_budget", 0) or 0),
        "independent_task_budget": float(costs.get("independent_task_budget", 0) or 0),
        "project_budgets": {
            str(key): float(value)
            for key, value in projects.items()
            if str(key).strip() and float(value) >= 0
        },
    }


class EvaluationRubricCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    dimensions: list[str] = Field(min_length=1, max_length=12)
    acceptance_threshold: float = Field(ge=0, le=100)
    quality_regression_margin: float = Field(ge=0, le=100)


class EvaluationCall(BaseModel):
    kind: str
    latency_ms: int = Field(ge=0)
    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)
    cost_usd: float | None = Field(default=None, ge=0)
    cost_basis: str = "unavailable"


class EvaluationOutcomeCreate(BaseModel):
    comparison_id: str
    task_class: str
    scope_id: str = "global"
    rubric_id: str
    role: str
    target_id: str
    model: str
    execution_location: str
    status: str
    quality_score: float | None = Field(default=None, ge=0, le=100)
    latency_ms: int = Field(ge=0)
    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)
    cost_usd: float | None = Field(default=None, ge=0)
    cost_basis: str = "unavailable"
    correction_count: int = Field(default=0, ge=0)
    local_limitation: str = Field(default="", max_length=240)
    calls: list[EvaluationCall] = Field(default_factory=list, max_length=32)


@router.get("/skills")
async def skill_costs(request: Request, days: int = 30) -> dict:
    from agntspace.skills.costs import skill_cost_report

    return await skill_cost_report(request.app.state, days=days)


@router.post("/skills/review")
async def review_unused_skills(request: Request) -> dict:
    """Create bounded retirement proposals; archive only through existing approval."""
    detector = getattr(request.app.state, "stale_skill_detector", None)
    if detector is None:
        raise HTTPException(status_code=503, detail="Skill retirement detector unavailable")
    report = await detector.detect_and_propose()
    if report.get("error") or report.get("write_errors"):
        raise HTTPException(status_code=503, detail=report)
    return report


@router.get("")
async def get_usage(request: Request, days: int = 7) -> dict:
    """Get usage summary for the last N days."""
    tracker = request.app.state.cost_tracker
    return await tracker.get_usage_summary(days=days)


@router.get("/budget")
async def check_budget(request: Request) -> dict:
    """Check current budget status."""
    tracker = request.app.state.cost_tracker
    return await tracker.check_budget()


@router.put("/budget")
async def update_budget(request: Request, body: BudgetUpdate) -> dict:
    """Update daily/monthly budget limits."""
    tracker = request.app.state.cost_tracker
    tracker.set_budgets(daily=body.daily, monthly=body.monthly)
    if body.enforce is not None:
        tracker._enforce_budget = body.enforce

    # Persist to settings
    request.app.state.settings_service.update_section("costs", {
        "daily_budget": tracker._daily_budget,
        "monthly_budget": tracker._monthly_budget,
        "enforce_budget": tracker._enforce_budget,
    })

    return await tracker.check_budget()


@router.get("/inference-budget-policy")
async def get_inference_budget_policy(request: Request) -> dict:
    """Return user-visible per-task and per-project inference caps."""
    return _inference_budget_policy(request)


@router.put("/inference-budget-policy")
async def update_inference_budget_policy(
    request: Request, body: InferenceBudgetPolicyUpdate,
) -> dict:
    """Persist scoped caps without changing account-wide budget semantics."""
    project_budgets: dict[str, float] = {}
    for raw_key, value in body.project_budgets.items():
        key = raw_key.strip()
        if not key or len(key) > 80:
            raise HTTPException(status_code=422, detail="Project IDs must be 1 to 80 characters")
        project_budgets[key] = float(value)
    request.app.state.settings_service.update_section("costs", {
        "task_budget": float(body.task_budget or 0),
        "independent_task_budget": float(body.independent_task_budget or 0),
        "project_budgets": project_budgets,
    })
    return _inference_budget_policy(request)


@router.get("/today")
async def today_cost(request: Request) -> dict:
    """Get today's spending."""
    tracker = request.app.state.cost_tracker
    return {"cost": await tracker.get_daily_cost()}


@router.get("/bill/daily")
async def daily_bill(request: Request, date: str | None = None) -> dict:
    """Get itemized daily bill — cost breakdown by action and model.

    Shows every LLM call made on a given day with model, tokens, cost.
    Grouped by action type (chat, compile, briefing, etc.) and by model.
    """
    tracker = request.app.state.cost_tracker
    return await tracker.get_daily_bill(date=date)


@router.get("/bill/monthly")
async def monthly_bill(request: Request, month: str | None = None) -> dict:
    """Get monthly bill — daily totals + model and action breakdown.

    Shows cost per day, totals by model, totals by action type, budget status.
    """
    tracker = request.app.state.cost_tracker
    return await tracker.get_monthly_bill(month=month)


@router.get("/cache-stats")
async def cache_stats(request: Request, days: int = 7) -> dict:
    """P1.6 (2026-05-09): Anthropic prompt-cache effectiveness.

    Returns per-model breakdown of cache_read / cache_write / input
    tokens plus hit_ratio and estimated_savings_usd. Lets the user
    verify that ``_build_messages`` cache_control directives are
    actually firing — empty hit_ratio across the period means the
    cache isn't hitting (likely cache key drift or system message
    too short to qualify for caching).

    The ``days`` window defaults to 7. Pass ``days=1`` to see today,
    ``days=30`` for monthly view, etc.
    """
    tracker = request.app.state.cost_tracker
    return await tracker.get_cache_stats(days=days)


@router.get("/prompt-cache")
async def prompt_cache(request: Request, days: int = 30) -> dict:
    """The prompt-cache replay (ARMS Phase 5): what the conversation calls of
    the last ``days`` cost against a keep-warm ping and a longer cache, and how
    long each model's cache has really lasted here."""
    from agntspace.infra.timezone import now_local
    from agntspace.llm import cache_status

    cfg = cache_status.load_config(getattr(request.app.state, "skills", None))
    return await cache_status.cache_report(request.app.state.cost_tracker, cfg, now_local(), days=max(1, min(days, 366)))


@router.get("/cost-routing-stats")
async def cost_routing_stats(request: Request, days: int = 7) -> dict:
    """P4.3 follow-up (2026-05-16): cost-routing effectiveness dashboard.

    Reads the persisted ``tier_requested`` / ``tier_resolved`` /
    ``cost_routing_rule`` columns (added in the P4.3 observability ship)
    and aggregates over the period to surface:

    - How many calls were ACTUALLY downgraded by cost_routing (vs the
      legacy path).
    - Which rules fired most + estimated $ saved per rule.
    - Which callers benefit most (top 10 by routed_calls).
    - Tier-shift distribution (e.g. ``capable→fast`` count).

    Pure read; never raises on missing data — empty cost log returns a
    zero-shaped dict. Telemetry columns default to empty strings on
    pre-P4.3 rows so legacy traffic correctly classifies as ``noop``.

    The ``days`` window defaults to 7. Pass ``days=1`` to see today,
    ``days=30`` for monthly view, etc. Clamped to >=1 internally.
    """
    tracker = request.app.state.cost_tracker
    return await tracker.get_cost_routing_stats(days=days)


@router.post("/model-evaluation/rubrics", status_code=201)  # ui-exempt:background - execution setup writes evidence; the UI reads the report
async def create_model_evaluation_rubric(
    request: Request, body: EvaluationRubricCreate,
) -> dict:
    """Predeclare the acceptance rubric before any compared outcome lands."""
    try:
        return await request.app.state.model_evaluation.create_rubric(**body.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/model-evaluation/outcomes", status_code=201)  # ui-exempt:background - execution paths ingest telemetry; users do not hand-enter it
async def record_model_evaluation_outcome(
    request: Request, body: EvaluationOutcomeCreate,
) -> dict:
    """Record bounded observed evidence. This endpoint never starts inference."""
    data = body.model_dump()
    data["calls"] = [call.model_dump() for call in body.calls]
    try:
        return await request.app.state.model_evaluation.record_outcome(**data)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/model-evaluation")
async def model_evaluation_report(
    request: Request, days: int = 30, scope_id: str = "global",
) -> dict:
    """Compare measured whole-task outcomes without making provider calls."""
    try:
        return await request.app.state.model_evaluation.report(scope_id=scope_id, days=days)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
