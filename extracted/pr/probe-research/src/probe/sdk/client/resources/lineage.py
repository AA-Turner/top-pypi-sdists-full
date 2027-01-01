"""LineageResource (client.lineage, typed reads) and LineageMixin, Client's methods: relations, inputs,
outputs, upstream, by-hash, branches, records, versions
(twins: app/projects/lineage, app/runs/execution)."""

from __future__ import annotations
from ....generated.sdk_models import (
    ArtifactLineageOut,
    BranchesOut,
    ExecutionRecordOut,
    ExperimentManifestOut,
    HashLookupOut,
    IntentOut,
    LineageRelationOut,
    ProjectLineageOut,
    RunInputsOut,
    RunOutputsOut,
    RunUpstreamOut,
)
from ..resource import Resource
from .projects.papers import refuse_part_of
from typing import Any

from probe.generated.api_paths import (
    ARTIFACTS_BY_HASH_BY_CONTENT_HASH,
    ARTIFACT_LINEAGE,
    RELATION,
    RELATIONS,
    EXECUTION_RECORD,
    EXECUTION_RECORDS,
    INTENT_BY_ENTITY_TYPE_BY_ENTITY_ID,
    PROJECT_BRANCHES,
    PROJECT_EXPERIMENT_BRANCH,
    PROJECT_EXPERIMENT_LINEAGE,
    PROJECT_EXPERIMENT_VERSION,
    PROJECT_EXPERIMENT_VERSIONS,
    PROJECT_LINEAGE,
    PROJECT_PAPER_RELATIONS,
    RUN_RELATIONS,
    RUN_INPUTS,
    RUN_OUTPUTS,
    RUN_UPSTREAM,
    WORKSPACE_BRANCHES,
)
from ....models import (
    RelationCreate,
    ExecutionRecordCreate,
    ExperimentVersionMint)


#: What an unread end (`add_relation(unread_ends=...)`) is checked as: two, so a stand-in pair is never a self-relation.
_STAND_IN_IDS = {"source": "00000000-0000-4000-8000-000000000001", "target": "00000000-0000-4000-8000-000000000002"}


class LineageMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client."""

    # -- lineage relations (fold #2) -------------------------------------------
    def add_relation(
        self,
        *,
        source_type: str,
        source_id: str,
        relation: str,
        target_type: str,
        target_id: str,
        meta: dict | None = None,
        provenance: str | None = None,
        reason: str | None = None,
        strict: bool | None = None,
        unread_ends: frozenset[str] = frozenset(),
    ) -> dict | None:
        """POST /v1/relations. Closed vocab for types
        (run/artifact/artifact_version/paper/project -- `project` is a project
        or an experiment) and relation
        (consumes/produces/evaluates_on/discovered_via/supersedes/informed_by/...);
        the generated RelationCreate enforces it. A project end takes
        derived_from, supersedes or informed_by (-> a paper) only.

        ``provenance`` is REQUIRED on a paper relation and optional on a run or
        artifact relation, where it is stored and shown: ``observed_call`` (a tool
        was watched making it), ``human`` or ``inferred``. ``provider_citation``
        (you found the paper in a reference list) is paper-only and refused
        elsewhere; the literature fact "A's bibliography names B" is a
        ``cites`` link (:meth:`paper_citations`), not a relation.

        ``part_of`` between two projects was removed: it raises ``ValueError``
        before any request, as does a relation from one end to itself (the server's own rule).

        ``unread_ends``: the ends (``"source"``, ``"target"``) named by a slug or petname Probe did not look up
        (`probe lineage add` while Probe is down, outbox T9.12 D4). Checked with a stand-in id and sent as typed:
        the route refuses them and the outbox drain names them by id (`_resolve_queued_relation_ends`).
        """
        if source_type == target_type == "project":
            refuse_part_of(relation)
        typed = {"source": source_id, "target": target_id}
        if source_type == target_type and source_id == target_id:
            # The server's own rule (`RelationCreate._no_self_relation`), checked here so an end queued as typed is refused
            # now rather than dead-lettered at drain.
            raise ValueError("a lineage relation cannot connect an entity to itself")
        checked = {side: _STAND_IN_IDS[side] if side in unread_ends else ref for side, ref in typed.items()}
        model = RelationCreate(
            source_type=source_type,
            source_id=checked["source"],
            relation=relation,
            target_type=target_type,
            target_id=checked["target"],
            meta=meta or {},
            provenance=provenance,
            reason=reason,
        )
        body = {**model.model_dump(mode="json", exclude_none=True), **{f"{side}_id": typed[side] for side in unread_ends}}
        return self.write("POST", RELATIONS, body, strict=strict)

    def run_relations(self, run_id: str) -> list[dict]:
        return self.transport.get(RUN_RELATIONS.format(run_ref=run_id))

    # -- what runs READ (lineage, server 0255) -------------------------------
    def record_run_inputs(
        self,
        run_id: str,
        inputs: list[dict],
        *,
        coverage: dict | None = None,
        strict: bool | None = None,
    ) -> dict | None:
        """POST the files a run read (at most 2,000 per call). The read
        recorder journals these itself as non-blocking ops; this is the direct
        door for a caller holding its own list."""
        body: dict[str, Any] = {"inputs": inputs}
        if coverage is not None:
            body["coverage"] = coverage
        return self.write("POST", RUN_INPUTS.format(run_ref=run_id), body, strict=strict)

    def run_inputs(self, run_id: str) -> dict:
        """The files a run read, each with the catalog entries holding those
        bytes (`stored_as`; `matches` from an older server), and what the
        recorder could see."""
        return self.transport.get(RUN_INPUTS.format(run_ref=run_id))

    # -- what runs WROTE (lineage plan 3, server 0285) ------------------------
    def record_run_outputs(
        self,
        run_id: str,
        outputs: list[dict],
        *,
        coverage: dict | None = None,
        strict: bool | None = None,
    ) -> dict | None:
        """POST the files a run wrote (at most 2,000 per call; each row needs
        its ``observation_id``). The write recorder journals these itself as
        non-blocking ops; this is the direct door for a caller holding its
        own list."""
        body: dict[str, Any] = {"outputs": outputs}
        if coverage is not None:
            body["coverage"] = coverage
        return self.write("POST", RUN_OUTPUTS.format(run_ref=run_id), body, strict=strict)

    def run_outputs(self, run_id: str) -> dict:
        """The files a run recorded writing (path, host, hash, when first
        written and last modified), and what the recorder could see."""
        return self.transport.get(RUN_OUTPUTS.format(run_ref=run_id))

    def run_upstream(self, run_id: str, *, depth: int = 2) -> dict:
        """What a run built on, ``depth`` hops back: parents, runs it built
        on, and the writers of every file it read."""
        return self.transport.get(RUN_UPSTREAM.format(run_ref=run_id), params={"depth": depth})

    def artifact_lineage(self, artifact_id: str) -> dict:
        """Which run wrote a file (or only carried it) and which runs read it."""
        return self.transport.get(ARTIFACT_LINEAGE.format(artifact_id=artifact_id))

    def project_lineage(self, project_id: str, *, limit: int | None = None) -> dict:
        """A project's or experiment's OWN lineage (lineage plan 2, L12/L13/L18):
        its links in and out (stored, then "built on" derived from what its
        runs used, ``derived: true``), its ``origin``, and its direct children as
        ``nodes``, each with an origin (at most ``limit``, 1-1000; the server's
        default 200). The graph AMONG its runs and files is
        :meth:`experiment_relations`; an experiment's own lineage is
        :meth:`experiment_lineage`."""
        params = {"limit": limit} if limit is not None else None
        return self.transport.get(PROJECT_LINEAGE.format(project_ref=project_id), params=params)

    def experiment_lineage(
        self, experiment_id: str, *, limit: int | None = None, project_id: str | None = None
    ) -> dict:
        """An experiment's OWN lineage, in :meth:`project_lineage`'s shape: its
        links in and out, its ``origin`` and its direct children
        (``GET /v1/projects/{P}/experiments/{E}/lineage``)."""
        params = {"limit": limit} if limit is not None else None
        return self._on_experiment(
            lambda p, e: self.transport.get(
                PROJECT_EXPERIMENT_LINEAGE.format(project_ref=p, experiment_ref=e), params=params
            ),
            experiment_id,
            project_id,
        )

    def project_branches(self, project_id: str) -> dict:
        """The lines of work under a project: each one's
        best value on the declared metric, rank, effort, state, sessions and
        links (``GET /v1/projects/{P}/branches``)."""
        return self.transport.get(PROJECT_BRANCHES.format(project_ref=project_id))

    def experiment_branch(self, experiment_id: str, *, project_id: str | None = None) -> dict:
        """The experiment's line of work and the ones it split from, in
        :meth:`project_branches`' shape (``GET /v1/projects/{P}/experiments/{E}/branch``)."""
        return self._on_experiment(
            lambda p, e: self.transport.get(PROJECT_EXPERIMENT_BRANCH.format(project_ref=p, experiment_ref=e)),
            experiment_id,
            project_id,
        )

    def workspace_branches(self, workspace_id: str) -> dict:
        """A workspace's lines of work across its projects, ranked per metric,
        and its best pick (``GET /v1/workspaces/{W}/branches``)."""
        return self.transport.get(WORKSPACE_BRANCHES.format(workspace_id=workspace_id))

    def artifacts_by_hash(self, content_hash: str) -> dict:
        """Every stored copy of these bytes, its writer, and its readers."""
        return self.transport.get(ARTIFACTS_BY_HASH_BY_CONTENT_HASH.format(content_hash=content_hash))

    def paper_relations(self, project_id: str) -> list[dict]:
        """Every discovery relation among one project's papers, in one call.

        The whole chain, not one paper's parents: reading it per paper would be
        a request per card, and the shape a reader wants is the graph anyway.
        """
        return self.transport.get(PROJECT_PAPER_RELATIONS.format(project_id=project_id))

    def remove_relation(self, relation_id: str, *, strict: bool | None = None) -> dict | None:
        """DELETE /v1/relations/{id} — take back a relation that was wrong.

        Discovery relations are somebody's recollection of how they got somewhere,
        so being wrong is a normal outcome rather than an exceptional one, and a
        graph nobody can correct is one people stop trusting.
        """
        return self.write("DELETE", RELATION.format(relation_id=relation_id), None, strict=strict)

    def remove_relation_by_ends(
        self,
        *,
        source_type: str,
        source_id: str,
        relation: str,
        target_type: str,
        target_id: str,
    ) -> None:
        """DELETE /v1/relations?... -- the relation named as :meth:`add_relation` names it (ends by id), for a relation whose id
        no read shows, such as a run's parent (F15). 404 when no such relation. Never queued, nor resent once it may
        have reached Probe: a later send would remove whatever relation holds that name by then (D9: deletes never queue)."""
        ends = {"source_type": source_type, "source_id": source_id, "relation": relation,
                "target_type": target_type, "target_id": target_id}
        self.transport.request("DELETE", RELATIONS, params=ends, idempotent=False)

    # -- execution records (fold #7) ---------------------------------------
    def execution_record(
        self,
        *,
        code: dict | None = None,
        deps: dict | None = None,
        hardware: dict | None = None,
        settings: dict | None = None,
        paths: dict | None = None,
    ) -> dict:
        """POST /v1/execution-records (content-addressed, idempotent). Returns
        {content_hash, ...}."""
        model = ExecutionRecordCreate(
            code=code or {},
            deps=deps or {},
            hardware=hardware or {},
            settings=settings or {},
            paths=paths or {},
        )
        return self.transport.post(
            EXECUTION_RECORDS, model.model_dump(mode="json"), idempotent=True
        )

    def get_execution_record(self, content_hash: str) -> dict:
        return self.transport.get(EXECUTION_RECORD.format(content_hash=content_hash))

    # -- experiment versions (fold #6) -------------------------------------
    def experiment_version(
        self,
        experiment_id: str,
        *,
        label: str | None = None,
        as_of: str | None = None,
        exclude_run_ids: list[str] | None = None,
        strict: bool | None = None,
        project_id: str | None = None,
    ) -> dict | None:
        """POST /v1/projects/{P}/experiments/{E}/versions - mint an immutable
        launch-time manifest (a snapshot of the experiment's runs). This replaces
        the removed run-level `promote`; Probe rejected promotion tiers."""
        model = ExperimentVersionMint(
            label=label, as_of=as_of, exclude_run_ids=exclude_run_ids or []
        )
        body = model.model_dump(mode="json", exclude_none=True)
        return self._on_experiment(
            lambda p, e: self.write(
                "POST", PROJECT_EXPERIMENT_VERSIONS.format(project_ref=p, experiment_ref=e), body, strict=strict
            ),
            experiment_id,
            project_id,
            journaled=self._journals(strict=strict),
        )

    def list_experiment_versions(
        self, experiment_id: str, *, project_id: str | None = None
    ) -> list[dict]:
        return self._on_experiment(
            lambda p, e: self.transport.get(PROJECT_EXPERIMENT_VERSIONS.format(project_ref=p, experiment_ref=e)),
            experiment_id,
            project_id,
        )

    def get_experiment_version(
        self, experiment_id: str, version: int | str, *, project_id: str | None = None
    ) -> dict:
        return self._on_experiment(
            lambda p, e: self.transport.get(
                PROJECT_EXPERIMENT_VERSION.format(project_ref=p, experiment_ref=e, version=version)
            ),
            experiment_id,
            project_id,
        )

    def get_relation(self, relation_id: str) -> dict:
        """``GET /v1/relations/{id}``: one lineage relation (what fed what, and who said so)."""
        return self.transport.get(RELATION.format(relation_id=relation_id))

    def get_intent(self, entity_type: str, entity_id: str) -> dict:
        """``GET /v1/intent/{type}/{id}``: why a project, experiment or run exists, from the sessions that made it."""
        return self.transport.get(INTENT_BY_ENTITY_TYPE_BY_ENTITY_ID.format(entity_type=entity_type, entity_id=entity_id))


class LineageResource(Resource):
    """`client.lineage`: typed lineage, branch, execution-record and experiment-version reads."""

    __slots__ = ()

    def get_relation(self, relation_id: str) -> LineageRelationOut:
        """`Client.get_relation` as a `LineageRelationOut`."""
        return self._to_model(LineageRelationOut, self._client.get_relation(relation_id))

    def get_intent(self, entity_type: str, entity_id: str) -> IntentOut:
        """`Client.get_intent` as an `IntentOut`."""
        return self._to_model(IntentOut, self._client.get_intent(entity_type, entity_id))

    def list_run_relations(self, run_id: str) -> list[LineageRelationOut]:
        """`Client.run_relations` as `LineageRelationOut`s."""
        return self._to_models(LineageRelationOut, self._client.run_relations(run_id))

    def get_run_inputs(self, run_id: str) -> RunInputsOut:
        """`Client.run_inputs` as a `RunInputsOut`."""
        return self._to_model(RunInputsOut, self._client.run_inputs(run_id))

    def get_run_outputs(self, run_id: str) -> RunOutputsOut:
        """`Client.run_outputs` as a `RunOutputsOut`."""
        return self._to_model(RunOutputsOut, self._client.run_outputs(run_id))

    def get_run_upstream(self, run_id: str, *, depth: int = 2) -> RunUpstreamOut:
        """`Client.run_upstream` as a `RunUpstreamOut`."""
        return self._to_model(RunUpstreamOut, self._client.run_upstream(run_id, depth=depth))

    def get_artifact_lineage(self, artifact_id: str) -> ArtifactLineageOut:
        """`Client.artifact_lineage` as an `ArtifactLineageOut`."""
        return self._to_model(ArtifactLineageOut, self._client.artifact_lineage(artifact_id))

    def get_project_lineage(
        self, project_id: str, *, limit: int | None = None,
    ) -> ProjectLineageOut:
        """`Client.project_lineage` as a `ProjectLineageOut`."""
        return self._to_model(
            ProjectLineageOut,
            self._client.project_lineage(project_id, limit=limit),
        )

    def get_experiment_lineage(
        self, experiment_id: str, *, limit: int | None = None, project_id: str | None = None,
    ) -> ProjectLineageOut:
        """`Client.experiment_lineage` as a `ProjectLineageOut`."""
        return self._to_model(
            ProjectLineageOut,
            self._client.experiment_lineage(experiment_id, limit=limit, project_id=project_id),
        )

    def get_project_branches(self, project_id: str) -> BranchesOut:
        """`Client.project_branches` as a `BranchesOut`."""
        return self._to_model(BranchesOut, self._client.project_branches(project_id))

    def get_experiment_branch(
        self, experiment_id: str, *, project_id: str | None = None,
    ) -> BranchesOut:
        """`Client.experiment_branch` as a `BranchesOut`."""
        return self._to_model(
            BranchesOut,
            self._client.experiment_branch(experiment_id, project_id=project_id),
        )

    def get_workspace_branches(self, workspace_id: str) -> BranchesOut:
        """`Client.workspace_branches` as a `BranchesOut`."""
        return self._to_model(BranchesOut, self._client.workspace_branches(workspace_id))

    def find_artifacts_by_hash(self, content_hash: str) -> HashLookupOut:
        """`Client.artifacts_by_hash` as a `HashLookupOut`."""
        return self._to_model(HashLookupOut, self._client.artifacts_by_hash(content_hash))

    def list_paper_relations(self, project_id: str) -> list[LineageRelationOut]:
        """`Client.paper_relations` as `LineageRelationOut`s."""
        return self._to_models(LineageRelationOut, self._client.paper_relations(project_id))

    def get_execution_record(self, content_hash: str) -> ExecutionRecordOut:
        """`Client.get_execution_record` as an `ExecutionRecordOut`."""
        return self._to_model(ExecutionRecordOut, self._client.get_execution_record(content_hash))

    def list_experiment_versions(
        self, experiment_id: str, *, project_id: str | None = None,
    ) -> list[ExperimentManifestOut]:
        """`Client.list_experiment_versions` as `ExperimentManifestOut`s."""
        return self._to_models(
            ExperimentManifestOut,
            self._client.list_experiment_versions(experiment_id, project_id=project_id),
        )

    def get_experiment_version(
        self, experiment_id: str, version: int | str, *, project_id: str | None = None,
    ) -> ExperimentManifestOut:
        """`Client.get_experiment_version` as an `ExperimentManifestOut`."""
        return self._to_model(
            ExperimentManifestOut,
            self._client.get_experiment_version(experiment_id, version, project_id=project_id),
        )
