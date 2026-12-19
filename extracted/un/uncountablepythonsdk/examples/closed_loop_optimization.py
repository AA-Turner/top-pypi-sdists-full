import os
import sys
import time
from collections import defaultdict
from collections.abc import Callable
from decimal import Decimal
from enum import StrEnum
from typing import assert_never

import msgspec
from uncountable.core import AuthDetailsApiKey, Client
from uncountable.types import (
    async_jobs_t,
    base_t,
    create_recipes_t,
    edit_recipe_inputs_t,
    entity_t,
    get_suggest_results_t,
    recipe_workflow_steps_t,
    submit_async_job_t,
)
from uncountable.types.identifier_t import IdentifierKeyId

from pkgs.argument_parser import CachedParser

EXPERIMENTS_PER_ROUND = 4
EXPERIMENT_BUDGET = 12
MAX_ROUNDS = 3
MIN_ROUND_IMPROVEMENT = Decimal("0.5")
JOB_POLL_INTERVAL_SECONDS = 15
JOB_TIMEOUT_SECONDS = 60 * 60
MEASUREMENT_POLL_INTERVAL_SECONDS = 60
MEASUREMENT_TIMEOUT_SECONDS = 7 * 24 * 60 * 60
UNFINISHED_JOB_STATUSES = frozenset({
    async_jobs_t.AsyncJobStatus.QUEUED,
    async_jobs_t.AsyncJobStatus.IN_PROGRESS,
})


class TargetDirection(StrEnum):
    AT_LEAST = "at_least"
    AT_MOST = "at_most"


class StopReason(StrEnum):
    TARGET_REACHED = "target_reached"
    EXPERIMENT_BUDGET_SPENT = "experiment_budget_spent"
    IMPROVEMENT_BELOW_THRESHOLD = "improvement_below_threshold"
    ROUND_LIMIT_REACHED = "round_limit_reached"


class LoopInputs(msgspec.Struct, kw_only=True, frozen=True):
    project_id: base_t.ObjectId
    training_set_id: base_t.ObjectId
    spec_id: base_t.ObjectId
    constraint_set_id: base_t.ObjectId
    target_output_id: base_t.ObjectId
    target_value: Decimal
    target_direction: TargetDirection


def poll[T](
    *, read: Callable[[], T | None], interval_seconds: int, timeout_seconds: int
) -> T:
    deadline = time.monotonic() + timeout_seconds
    while (result := read()) is None:
        if time.monotonic() > deadline:
            raise TimeoutError(f"no result after {timeout_seconds} seconds")
        time.sleep(interval_seconds)
    return result


def submit_suggest_job(
    *, client: Client, loop_inputs: LoopInputs, experiment_count: int
) -> base_t.ObjectId:
    return client.submit_async_job(
        job=submit_async_job_t.MlJobRequestSuggest(
            project=IdentifierKeyId(id=loop_inputs.project_id),
            data_source=submit_async_job_t.TrainingSetDataSource(
                training_set=IdentifierKeyId(id=loop_inputs.training_set_id)
            ),
            spec_source=submit_async_job_t.SpecIdSource(
                spec=IdentifierKeyId(id=loop_inputs.spec_id)
            ),
            constraint_source=submit_async_job_t.ConstraintSetSource(
                constraint_set=IdentifierKeyId(id=loop_inputs.constraint_set_id)
            ),
            num_experiments=experiment_count,
        )
    ).async_job_id


def read_finished_job_status(
    *, client: Client, async_job_id: base_t.ObjectId
) -> async_jobs_t.AsyncJobStatus | None:
    job = client.get_entities_data(
        entity_ids=[async_job_id], entity_type=entity_t.EntityType.ASYNC_JOB
    ).entity_details[0]
    values_by_ref_name = {
        field.field_ref_name: field.value for field in job.field_values
    }
    status = CachedParser(async_jobs_t.AsyncJobStatus).parse_api(
        values_by_ref_name[async_jobs_t.ASYNC_JOB_STATUS_FIELD_REF_NAME]
    )
    return None if status in UNFINISHED_JOB_STATUSES else status


def set_formulation_inputs(
    *,
    client: Client,
    recipe_id: base_t.ObjectId,
    formulation: get_suggest_results_t.SuggestedFormulation,
) -> None:
    edits_by_workflow_step: defaultdict[
        base_t.ObjectId, list[edit_recipe_inputs_t.RecipeInputEdit]
    ] = defaultdict(list)
    for suggested_input in formulation.inputs:
        edits_by_workflow_step[suggested_input.input.workflow_step_id].append(
            edit_recipe_inputs_t.RecipeInputEditUpsertInput(
                ingredient_key=IdentifierKeyId(id=suggested_input.input.entity.id),
                value_numeric=suggested_input.value,
                clear_first=False,
            )
        )
    for workflow_step_id, edits in edits_by_workflow_step.items():
        client.edit_recipe_inputs(
            recipe_key=IdentifierKeyId(id=recipe_id),
            recipe_workflow_step_identifier=recipe_workflow_steps_t.RecipeWorkflowStepIdentifierWorkflowStep(
                workflow_step_key=IdentifierKeyId(id=workflow_step_id)
            ),
            edits=edits,
        )


def create_suggested_recipes(
    *,
    client: Client,
    loop_inputs: LoopInputs,
    suggest_results: get_suggest_results_t.Data,
    round_number: int,
) -> list[base_t.ObjectId]:
    created_recipes = client.create_recipes(
        material_family_id=suggest_results.material_family_id,
        project_id=loop_inputs.project_id,
        recipe_definitions=[
            create_recipes_t.CreateRecipeDefinition(
                workflow_id=suggest_results.workflow_id,
                name=f"Closed loop round {round_number} formulation {formulation_number}",
            )
            for formulation_number in range(1, len(suggest_results.formulations) + 1)
        ],
    ).recipes
    for created_recipe, formulation in zip(
        created_recipes, suggest_results.formulations, strict=True
    ):
        set_formulation_inputs(
            client=client, recipe_id=created_recipe.recipe_id, formulation=formulation
        )
    return [created_recipe.recipe_id for created_recipe in created_recipes]


def read_target_measurements(
    *, client: Client, recipe_ids: list[base_t.ObjectId], loop_inputs: LoopInputs
) -> list[Decimal] | None:
    values_by_recipe = {
        recipe.recipe_id: [
            output.quantity_dec
            for output in recipe.outputs
            if output.output_id == loop_inputs.target_output_id
            and output.quantity_dec is not None
        ]
        for recipe in client.get_recipes_data(recipe_ids=recipe_ids).recipes
    }
    if not all(values_by_recipe.values()):
        return None
    return [value for values in values_by_recipe.values() for value in values]


def score_in_target_direction(*, value: Decimal, loop_inputs: LoopInputs) -> Decimal:
    match loop_inputs.target_direction:
        case TargetDirection.AT_LEAST:
            return value
        case TargetDirection.AT_MOST:
            return -value
        case _:
            assert_never(loop_inputs.target_direction)


def run_round(
    *, client: Client, loop_inputs: LoopInputs, round_number: int, experiment_count: int
) -> list[Decimal]:
    async_job_id = submit_suggest_job(
        client=client, loop_inputs=loop_inputs, experiment_count=experiment_count
    )
    job_status = poll(
        read=lambda: read_finished_job_status(client=client, async_job_id=async_job_id),
        interval_seconds=JOB_POLL_INTERVAL_SECONDS,
        timeout_seconds=JOB_TIMEOUT_SECONDS,
    )
    if job_status != async_jobs_t.AsyncJobStatus.COMPLETED:
        raise RuntimeError(f"suggest job {async_job_id} ended with status {job_status}")
    recipe_ids = create_suggested_recipes(
        client=client,
        loop_inputs=loop_inputs,
        suggest_results=client.get_suggest_results(async_job_id=async_job_id),
        round_number=round_number,
    )
    return poll(
        read=lambda: read_target_measurements(
            client=client, recipe_ids=recipe_ids, loop_inputs=loop_inputs
        ),
        interval_seconds=MEASUREMENT_POLL_INTERVAL_SECONDS,
        timeout_seconds=MEASUREMENT_TIMEOUT_SECONDS,
    )


def run_closed_loop(*, client: Client, loop_inputs: LoopInputs) -> StopReason:
    target_score = score_in_target_direction(
        value=loop_inputs.target_value, loop_inputs=loop_inputs
    )
    remaining_budget = EXPERIMENT_BUDGET
    previous_best_score: Decimal | None = None
    for round_number in range(1, MAX_ROUNDS + 1):
        experiment_count = min(EXPERIMENTS_PER_ROUND, remaining_budget)
        remaining_budget -= experiment_count
        best_score = max(
            score_in_target_direction(value=value, loop_inputs=loop_inputs)
            for value in run_round(
                client=client,
                loop_inputs=loop_inputs,
                round_number=round_number,
                experiment_count=experiment_count,
            )
        )
        if best_score >= target_score:
            return StopReason.TARGET_REACHED
        if remaining_budget == 0:
            return StopReason.EXPERIMENT_BUDGET_SPENT
        if (
            previous_best_score is not None
            and best_score - previous_best_score < MIN_ROUND_IMPROVEMENT
        ):
            return StopReason.IMPROVEMENT_BELOW_THRESHOLD
        previous_best_score = best_score
    return StopReason.ROUND_LIMIT_REACHED


client = Client(
    base_url=os.environ["UNC_BASE_URL"],
    auth_details=AuthDetailsApiKey(
        api_id=os.environ["UNC_API_ID"], api_secret_key=os.environ["UNC_API_SECRET_KEY"]
    ),
)
stop_reason = run_closed_loop(
    client=client,
    loop_inputs=LoopInputs(
        project_id=int(os.environ["UNC_PROJECT_ID"]),
        training_set_id=int(os.environ["UNC_TRAINING_SET_ID"]),
        spec_id=int(os.environ["UNC_SPEC_ID"]),
        constraint_set_id=int(os.environ["UNC_CONSTRAINT_SET_ID"]),
        target_output_id=int(os.environ["UNC_TARGET_OUTPUT_ID"]),
        target_value=Decimal(os.environ["UNC_TARGET_VALUE"]),
        target_direction=TargetDirection(os.environ["UNC_TARGET_DIRECTION"]),
    ),
)
sys.stdout.write(f"stopped: {stop_reason}\n")
