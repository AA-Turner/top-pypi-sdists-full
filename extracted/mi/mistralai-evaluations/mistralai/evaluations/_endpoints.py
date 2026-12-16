from __future__ import annotations

from typing import Any
from urllib.parse import quote, urlencode

from mistralai.evaluations._api import _ObservabilityAPI
from mistralai.evaluations._run_url import build_run_url_from_refs
from mistralai.evaluations.api_models import (
    AddEvaluatorsRequest,
    BulkCreateInputRecordsRequest,
    BulkCreateInputRecordsResponse,
    BulkCreateOutputRecordsRequest,
    BulkCreateOutputRecordsResponse,
    BulkCreateRunScoresRequest,
    CreateEvaluationRequest,
    CreateEvaluationRunRequest,
    CreateOptimizationRequest,
    CreateOptimizationTrialRequest,
    EvaluationResponse,
    EvaluationRunCreationResponse,
    EvaluationRunResponse,
    EvaluationRunWithRefsResponse,
    GetOrCreateEvaluationRequest,
    GetOrCreateProjectRequest,
    ListEvaluationRunRecordsResponse,
    ListEvaluationRunsResponse,
    ListEvaluationsResponse,
    ListProjectsResponse,
    ListRetryableEvaluationRunRecordsRequest,
    ListRetryableEvaluationRunRecordsResponse,
    OptimizationCreationResponse,
    OptimizationResponse,
    OptimizationTrialResponse,
    PatchFailedOutputRecordsResponse,
    PatchOptimizationRequest,
    PatchOptimizationTrialRequest,
    PatchOptimizationTrialRunRequest,
    ProjectResponse,
    ReplaceGenerationScoresRequest,
    ReplaceGenerationScoresResponse,
    SearchAllEvaluationRunsResponse,
    UpdateEvaluationRequest,
    UpdateEvaluationRunRequest,
    UpdateProjectRequest,
)


class _ObservabilityEndpoints:
    def __init__(self, api: _ObservabilityAPI) -> None:
        self._api = api

    async def create_dataset_records(self, dataset: str, records: list[dict[str, Any]]) -> list[str]:
        """Create up to 100 records in a dataset (UUID or slug), all or none.

        Every record carries its own ``id``: the endpoint returns a record whose ID already
        exists in the dataset instead of creating it again, so network errors are retried too.
        """
        response = await self._api.post(
            f"/datasets/{quote(dataset, safe='')}/records/bulk",
            {"records": records},
            retry_on_network_error=True,
        )
        return [str(record["id"]) for record in response["records"]]

    async def create_project(self, name: str, description: str | None) -> ProjectResponse:
        response = await self._api.post(
            "/projects",
            {"name": name, "description": description},
        )
        return ProjectResponse.model_validate(response)

    async def get_or_create_project(self, request: GetOrCreateProjectRequest) -> tuple[int, ProjectResponse]:
        status, response = await self._api.post_with_status(
            "/projects/get-or-create",
            request.model_dump(mode="json"),
        )
        return status, ProjectResponse.model_validate(response)

    async def list_projects(self, *, q: str | None, page: int, page_size: int) -> ListProjectsResponse:
        params: dict[str, Any] = {"page": page, "page_size": page_size}
        if q is not None:
            params["q"] = q
        response = await self._api.get(f"/projects?{urlencode(params)}")
        return ListProjectsResponse.model_validate(response)

    async def get_project(self, project_slug: str) -> ProjectResponse:
        response = await self._api.get(f"/projects/{project_slug}")
        return ProjectResponse.model_validate(response)

    async def update_project(self, project_slug: str, request: UpdateProjectRequest) -> ProjectResponse:
        response = await self._api.patch(
            f"/projects/{project_slug}",
            request.model_dump(mode="json", exclude_unset=True),
        )
        return ProjectResponse.model_validate(response)

    async def delete_project(self, project_slug: str) -> None:
        await self._api.delete(f"/projects/{project_slug}")

    async def create_evaluation(self, request: CreateEvaluationRequest) -> EvaluationResponse:
        response = await self._api.post("/evaluations_v2", request.model_dump(mode="json", exclude_none=True))
        return EvaluationResponse.model_validate(response)

    async def get_or_create_evaluation(self, request: GetOrCreateEvaluationRequest) -> tuple[int, EvaluationResponse]:
        status, response = await self._api.post_with_status(
            "/evaluations_v2/get-or-create",
            request.model_dump(mode="json"),
        )
        return status, EvaluationResponse.model_validate(response)

    async def list_evaluations(self, project_slug: str, *, page: int, page_size: int) -> ListEvaluationsResponse:
        query = urlencode({"page": page, "page_size": page_size})
        response = await self._api.get(f"/projects/{project_slug}/evaluations_v2?{query}")
        return ListEvaluationsResponse.model_validate(response)

    async def get_evaluation(self, evaluation_slug: str) -> EvaluationResponse:
        response = await self._api.get(f"/evaluations_v2/{evaluation_slug}")
        return EvaluationResponse.model_validate(response)

    async def update_evaluation(
        self,
        evaluation_slug: str,
        request: UpdateEvaluationRequest,
    ) -> EvaluationResponse:
        response = await self._api.patch(
            f"/evaluations_v2/{evaluation_slug}",
            request.model_dump(mode="json", exclude_unset=True),
        )
        return EvaluationResponse.model_validate(response)

    async def delete_evaluation(self, evaluation_slug: str) -> None:
        await self._api.delete(f"/evaluations_v2/{evaluation_slug}")

    async def create_run(
        self,
        evaluation_slug: str,
        request: CreateEvaluationRunRequest,
    ) -> EvaluationRunCreationResponse:
        response = await self._api.post(
            f"/evaluations_v2/{evaluation_slug}/runs",
            request.model_dump(mode="json", exclude_none=True),
        )
        run = EvaluationRunCreationResponse.model_validate(response)
        run.run_url = build_run_url_from_refs(self._api.console_base_url, run)
        return run

    async def get_run(self, run_id: str) -> EvaluationRunWithRefsResponse:
        response = await self._api.get(f"/evaluation-runs_v2/{run_id}")
        run = EvaluationRunWithRefsResponse.model_validate(response)
        run.run_url = build_run_url_from_refs(self._api.console_base_url, run)
        return run

    async def get_run_with_refs(self, run_id: str) -> EvaluationRunWithRefsResponse | None:
        # The cross-evaluation search is the one read that returns a run with its evaluation and project
        # slugs. None when the run is not visible from the caller's workspace.
        query = urlencode({"page": 1, "page_size": 1})
        # A read: safe to retry on server and network errors.
        response = await self._api.post(
            f"/evaluation-runs_v2/search?{query}", {"run_ids": [run_id]}, retry_on_network_error=True
        )
        runs = SearchAllEvaluationRunsResponse.model_validate(response).runs.results
        return runs[0] if runs else None

    async def find_run_location(self, run_id: str) -> tuple[str, str] | None:
        """The ``(evaluation_slug, project_slug)`` of a run, or None when no visible run has this id."""
        # A read: safe to retry on server and network errors.
        response = await self._api.post(
            "/evaluation-runs_v2/search?page=1&page_size=1", {"run_ids": [run_id]}, retry_on_network_error=True
        )
        for run in response.get("runs", {}).get("results", []):
            evaluation = run.get("evaluation") or {}
            project = run.get("project") or {}
            if evaluation.get("slug") and project.get("slug"):
                return str(evaluation["slug"]), str(project["slug"])
        return None

    async def compare_runs(
        self,
        evaluation_slug: str,
        baseline_run_id: str,
        candidate_run_ids: list[str],
    ) -> dict[str, Any]:
        # A read: safe to retry on server and network errors.
        return await self._api.post(
            f"/evaluations_v2/{quote(evaluation_slug, safe='')}/runs/compare",
            {"baseline_run_id": baseline_run_id, "candidate_run_ids": candidate_run_ids},
            retry_on_network_error=True,
        )

    async def compare_records(
        self,
        evaluation_slug: str,
        request: dict[str, Any],
        *,
        page: int,
        page_size: int,
    ) -> dict[str, Any]:
        # A read: safe to retry on server and network errors.
        query = urlencode({"page": page, "page_size": page_size})
        return await self._api.post(
            f"/evaluations_v2/{quote(evaluation_slug, safe='')}/runs/compare/records?{query}",
            request,
            retry_on_network_error=True,
        )

    async def recompute_run_statistics(self, run_id: str) -> None:
        # Idempotent finalization: rebuild run-level statistics + goal results from the persisted raw
        # scores (exact percentiles; rows for explicitly-declared evaluators even with no samples).
        await self._api.post(f"/evaluation-runs_v2/{run_id}/statistics/recompute", {})

    async def update_run(
        self,
        run_id: str,
        request: UpdateEvaluationRunRequest,
    ) -> EvaluationRunResponse:
        response = await self._api.patch(
            f"/evaluation-runs_v2/{run_id}",
            request.model_dump(mode="json", exclude_unset=True),
        )
        return EvaluationRunResponse.model_validate(response)

    async def delete_run(self, run_id: str) -> None:
        await self._api.delete(f"/evaluation-runs_v2/{run_id}")

    async def list_runs(
        self,
        evaluation_slug: str,
        *,
        page: int,
        page_size: int,
    ) -> ListEvaluationRunsResponse:
        query = urlencode({"page": page, "page_size": page_size})
        response = await self._api.post(f"/evaluations_v2/{evaluation_slug}/runs/search?{query}", {})
        return ListEvaluationRunsResponse.model_validate(response)

    async def list_records(
        self,
        run_id: str,
        *,
        page: int,
        page_size: int,
    ) -> ListEvaluationRunRecordsResponse:
        query = urlencode({"page": page, "page_size": page_size})
        response = await self._api.post(f"/evaluation-runs_v2/{run_id}/records/search?{query}", {})
        return ListEvaluationRunRecordsResponse.model_validate(response)

    async def upload_input_records(
        self,
        run_id: str,
        request: BulkCreateInputRecordsRequest,
    ) -> BulkCreateInputRecordsResponse:
        response = await self._api.post(
            f"/evaluation-runs_v2/{run_id}/input-records",
            request.model_dump(mode="json", exclude_none=True),
        )
        return BulkCreateInputRecordsResponse.model_validate(response)

    async def upload_output_records(
        self,
        run_id: str,
        request: BulkCreateOutputRecordsRequest,
    ) -> BulkCreateOutputRecordsResponse:
        response = await self._api.post(
            f"/evaluation-runs_v2/{run_id}/output-records",
            request.model_dump(mode="json"),
            # The uploader re-sends failed batches itself and needs to know when the outcome is unknown.
            retry_on_server_error=False,
        )
        return BulkCreateOutputRecordsResponse.model_validate(response)

    async def list_retryable_records(
        self,
        run_id: str,
        request: ListRetryableEvaluationRunRecordsRequest,
    ) -> ListRetryableEvaluationRunRecordsResponse:
        response = await self._api.post(
            f"/evaluation-runs_v2/{run_id}/records/retryable",
            request.model_dump(mode="json"),
        )
        return ListRetryableEvaluationRunRecordsResponse.model_validate(response)

    async def patch_failed_output_records(
        self,
        run_id: str,
        request: BulkCreateOutputRecordsRequest,
    ) -> PatchFailedOutputRecordsResponse:
        response = await self._api.post(
            f"/evaluation-runs_v2/{run_id}/failed-output-record-patches",
            request.model_dump(mode="json"),
            # The uploader re-sends failed batches itself and needs to know when the outcome is unknown.
            retry_on_server_error=False,
        )
        return PatchFailedOutputRecordsResponse.model_validate(response)

    async def upload_run_scores(
        self,
        run_id: str,
        request: BulkCreateRunScoresRequest,
    ) -> EvaluationRunResponse:
        payload = request.model_dump(mode="json")
        for score in payload["scores"]:
            # Scores without metrics keep the wire shape that predates them.
            if score.get("metrics") is None:
                score.pop("metrics", None)
        response = await self._api.post(f"/evaluation-runs_v2/{run_id}/run-scores", payload)
        return EvaluationRunResponse.model_validate(response)

    async def add_evaluators(
        self,
        run_id: str,
        request: AddEvaluatorsRequest,
    ) -> EvaluationRunResponse:
        response = await self._api.post(
            f"/evaluation-runs_v2/{run_id}/evaluators",
            request.model_dump(mode="json"),
        )
        return EvaluationRunResponse.model_validate(response)

    async def replace_generation_scores(
        self,
        run_id: str,
        request: ReplaceGenerationScoresRequest,
    ) -> ReplaceGenerationScoresResponse:
        response = await self._api.post(
            f"/evaluation-runs_v2/{run_id}/generation-scores",
            request.model_dump(mode="json"),
        )
        return ReplaceGenerationScoresResponse.model_validate(response)

    async def create_optimization(self, request: CreateOptimizationRequest) -> OptimizationCreationResponse:
        response = await self._api.post("/optimizations", request.model_dump(mode="json", exclude_none=True))
        return OptimizationCreationResponse.model_validate(response)

    async def patch_optimization(
        self,
        optimization_id: str,
        request: PatchOptimizationRequest,
    ) -> OptimizationResponse:
        response = await self._api.patch(
            f"/optimizations/{optimization_id}",
            request.model_dump(mode="json", exclude_none=True),
        )
        return OptimizationResponse.model_validate(response)

    async def create_optimization_trial(
        self,
        optimization_id: str,
        request: CreateOptimizationTrialRequest,
    ) -> OptimizationTrialResponse:
        response = await self._api.post(
            f"/optimizations/{optimization_id}/trials",
            request.model_dump(mode="json"),
        )
        return OptimizationTrialResponse.model_validate(response)

    async def patch_optimization_trial(
        self,
        trial_id: str,
        request: PatchOptimizationTrialRequest,
    ) -> OptimizationTrialResponse:
        # Flat route: the trial is identified by its own id (scoped server-side through its optimization).
        response = await self._api.patch(
            f"/optimization-trials/{trial_id}",
            request.model_dump(mode="json", exclude_unset=True),
        )
        return OptimizationTrialResponse.model_validate(response)

    async def patch_optimization_trial_run(
        self,
        run_id: str,
        request: PatchOptimizationTrialRunRequest,
    ) -> None:
        # Flat route: the observation link is unique per run_id (scoped server-side).
        await self._api.patch(
            f"/optimization-trial-runs/{run_id}",
            request.model_dump(mode="json"),
        )
