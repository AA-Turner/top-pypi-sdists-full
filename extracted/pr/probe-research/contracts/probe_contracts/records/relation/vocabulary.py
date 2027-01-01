"""Lineage vocabulary: what a relation may connect, and the closed set of relations it may carry."""

from __future__ import annotations

from ...compat import StrEnum


class RelationEnd(StrEnum):
    """What a link can point at, as `relations` stores it: every word its CHECK allows."""

    RUN = "run"
    ARTIFACT = "artifact"
    ARTIFACT_VERSION = "artifact_version"
    PAPER = "paper"
    PROJECT = "project"
    #: 0305. Stored only: every answer says `project` (`app/projects/lineage/rows.py`).
    EXPERIMENT = "experiment"
    SOURCE = "source"


# What the API takes and sends: `RelationEnd` without `experiment`, which it calls a project.
class LineageEntityType(StrEnum):
    """The endpoints a lineage relation can connect (closed set)."""

    RUN = "run"
    ARTIFACT = "artifact"
    ARTIFACT_VERSION = "artifact_version"
    #: 0180. Papers share this relation table: 0166 spent a per-tenant backfill closing a split between two
    #: systems that said the same thing, and a second relation table would reopen it.
    PAPER = "paper"
    #: 0278 (lineage plan 2, L12): a project or experiment (both `projects` rows). Takes the relations in
    #: `PROJECT_END_RELATIONS` (app/lineage/schemas.py), plus `forked_from` via `create_fork_relation` only.
    PROJECT = "project"
    #: 0342 (data catalog): an external source (Hub dataset, bucket prefix, url, base model) at a chain's
    #: start (`external_sources`). Allowed relations: `RelationCreate._source_ends`; DESIGN.md (lineage.py).
    SOURCE = "source"


class LineageRelation(StrEnum):
    """The closed relation vocabulary.

    Two families, and the split is what the prompt teaches:

    GENEALOGY (run -> run) is "another attempt at the same thing". A run may have
    more than one such parent since 0275 (a retry of one run and a branch of
    another); the FIRST one is mirrored in `runs.parent_run_id`.
    DATAFLOW is "this used that", stays many-to-many, and is the only family with an
    artifact at either end today.

    `retried_from`/`branched_from` arrived in 0166 with run -> run genealogy;
    `retry` and `branch` were 18 of the 24 rows migrated out of
    `runs.parent_relation` and had no equivalent here at all.
    """

    # Dataflow (many-to-many).
    CONSUMES = "consumes"
    PRODUCES = "produces"
    EVALUATES_ON = "evaluates_on"
    PROMOTED_TO = "promoted_to"
    DERIVED_FROM = "derived_from"
    # Genealogy (run -> run; the first one is runs.parent_run_id).
    FORKED_FROM = "forked_from"
    RESUMED_FROM = "resumed_from"
    RETRIED_FROM = "retried_from"
    BRANCHED_FROM = "branched_from"
    # Discovery (paper -> paper, many-to-many).
    #: 0180. Source = the paper FOUND, target = the paper it was found FROM (genealogy's direction). Not
    #: `derived_from`, and not in GENEALOGY_RELATIONS (app/lineage/schemas.py): DESIGN.md (lineage.py).
    DISCOVERED_VIA = "discovered_via"
    # Replacement and sources (0276).
    #: Source REPLACES target (a rerun after a fix supersedes the buggy run); run -> run for now. Says
    #: which result to trust, not where it came from, so never touches `runs.parent_run_id`.
    SUPERSEDES = "supersedes"
    #: A run or file -> the paper whose method or finding it uses. Carries a
    #: provenance like every relation that touches a paper.
    INFORMED_BY = "informed_by"
    # How two papers relate (0357).
    #: Paper -> an EARLIER paper in the same project, with a reason (`paper add --relates-to`); no cycle check.
    #: Reason required by the API, never a CHECK: app/sessions/erasure.py nulls one that quotes a session.
    RELATES_TO = "relates_to"
    # Project -> project (0421: the links of 0153 / 0401, moved here).
    #: "This project drew on that one." Between two projects only.
    REFERENCES = "references"


class UseRole(StrEnum):
    """What a run used a dataset, source or checkpoint FOR (`meta.roles` on a
    `consumes` relation, R4). MLflow calls it the input's `context`."""

    TRAIN = "train"
    VALIDATION = "validation"
    TEST = "test"
    EVAL = "eval"
    #: The weights a run STARTED from: a Hub base model or another run's
    #: checkpoint (R15; never `base_model`, Q11).
    INIT = "init"
    TOKENIZER = "tokenizer"
    OTHER = "other"


class LineageProvenance(StrEnum):
    """How a link is known: every word `relations.provenance` may hold. A route takes the part that fits its links."""

    #: We saw the call: the SDK's, or an agent's own search.
    OBSERVED_CALL = "observed_call"
    #: Found in a reference or citation list (papers only).
    PROVIDER_CITATION = "provider_citation"
    #: A person said so.
    HUMAN = "human"
    #: A model concluded it.
    INFERRED = "inferred"
    #: A config line the run's code named as an input (a run's inputs only).
    DECLARED = "declared"
