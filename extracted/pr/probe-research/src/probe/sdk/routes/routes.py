"""Routes: the API routes the SDK writes to, in both directions. `path_for` builds a run write's
path from its WriteOp; `classify` reads any path back. The only place a route's shape lives."""

from __future__ import annotations

import functools
import re
import uuid
from dataclasses import dataclass
from urllib.parse import quote, unquote

from probe.generated.api_paths import (
    INGEST_V1_RUNS,
    PROJECT_EXPERIMENT_RELATIONS,
    PROJECT_PAPER_RELATIONS,
    PROJECT_RELATIONS,
    RELATIONS,
    RUN_RELATIONS,
    RUN_STEPS_BATCH,
)

from ...foundation.compat.compat import StrEnum
from .. import errors


class WriteOp(StrEnum):
    """What a write is, as far as delivery cares."""

    METRICS = "metrics"  # POST /v1/runs/{run}/metrics: points, merged into one POST by the drain
    STEPS = "steps"  # POST /v1/runs/{run}/steps: one step record; many go as one /steps/batch
    TIMELINE_EVENTS = "timeline_events"  # POST /v1/runs/{run}/timeline/events: NULs in event text are escaped, not refused
    SAMPLES = "samples"  # POST /v1/runs/{run}/samples/batch: RL samples, seals, plans; many ops go as one
    SAMPLE_POINTS = "sample_points"  # POST /v1/runs/{run}/samples/points: per-sample metrics; never merged with SAMPLES
    RUN_PATCH = "run_patch"  # PATCH /v1/runs/{run}: the run's row; a terminal status closes it
    #: POST /v1/runs/{run}/execution-record: the run's execution record, which also sets its env_ref (T9.11)
    EXECUTION_RECORD = "execution_record"
    WRITER_RELEASE = "writer_release"  # POST /v1/runs/{run}/writers/{session}/release: closes a `leases` run
    CHART_TITLE = "chart_title"
    KEY_METRICS = "key_metrics"  # PUT /v1/runs/{run}/key-metrics: the script's pinned metrics for its run type
    INGEST_RUNS = "ingest_runs"  # /ingest/v1/runs: a batch of runs with their timeline_events
    INGEST = "ingest"  # any other /ingest route: sent with the ingest token
    OTHER = "other"


#: The run writes a writer may build with `path_for`: their path is the run id and nothing else.
BUILDABLE = frozenset({WriteOp.METRICS, WriteOp.STEPS, WriteOp.TIMELINE_EVENTS, WriteOp.SAMPLES, WriteOp.SAMPLE_POINTS,
                       WriteOp.RUN_PATCH, WriteOp.KEY_METRICS, WriteOp.CHART_TITLE, WriteOp.EXECUTION_RECORD})
_SUFFIX = {
    WriteOp.METRICS: "/metrics",
    WriteOp.STEPS: "/steps",
    WriteOp.TIMELINE_EVENTS: "/timeline/events",
    WriteOp.SAMPLES: "/samples/batch",
    WriteOp.SAMPLE_POINTS: "/samples/points",
    WriteOp.RUN_PATCH: "",
    WriteOp.KEY_METRICS: "/key-metrics",
    WriteOp.CHART_TITLE: "/chart-title",
    WriteOp.EXECUTION_RECORD: "/execution-record",
}
_RUN_POSTS = {"metrics": WriteOp.METRICS, "steps": WriteOp.STEPS}


@dataclass(frozen=True)
class Route:
    """A path read back. ``run``: the run segment as written (an id, a `local:` key, a slug).
    ``exact``: the path is the route's own shape, with no query, fragment or trailing slash;
    the drain merges and batches only exact paths, as it always has."""

    op: WriteOp
    run: str | None = None
    exact: bool = True


def classify(method: str, path: str | None) -> Route:
    """What ``method path`` writes. One rule for every reader: the query, the fragment and one
    trailing slash do not change what a write is (``exact`` says whether there were any)."""
    raw = path if isinstance(path, str) else ""  # a corrupt op's path reads as no route, never a crash
    bare = raw.split("?", 1)[0].split("#", 1)[0]
    trimmed = bare[:-1] if len(bare) > 1 and bare.endswith("/") else bare
    exact = trimmed == raw
    verb = (method or "").upper()
    if trimmed.startswith("/ingest"):
        return Route(WriteOp.INGEST_RUNS if trimmed == INGEST_V1_RUNS else WriteOp.INGEST, None, exact)
    parts = trimmed.split("/")
    if len(parts) >= 4 and parts[:3] == ["", "v1", "runs"] and parts[3]:
        run, tail = parts[3], parts[4:]
        if not tail:
            op = WriteOp.RUN_PATCH if verb == "PATCH" else WriteOp.OTHER
        elif verb == "POST" and len(tail) == 1 and tail[0] in _RUN_POSTS:
            op = _RUN_POSTS[tail[0]]
        elif verb == "POST" and tail == ["timeline", "events"]:
            op = WriteOp.TIMELINE_EVENTS
        elif verb == "POST" and tail == ["samples", "batch"]:
            op = WriteOp.SAMPLES
        elif verb == "POST" and tail == ["samples", "points"]:
            op = WriteOp.SAMPLE_POINTS
        elif verb == "PUT" and tail == ["chart-title"]:
            op = WriteOp.CHART_TITLE
        elif verb == "POST" and tail == ["execution-record"]:
            op = WriteOp.EXECUTION_RECORD
        elif verb == "PUT" and tail == ["key-metrics"]:
            op = WriteOp.KEY_METRICS
        elif verb == "POST" and len(tail) == 3 and tail[0] == "writers" and tail[1] and tail[2] == "release":
            op = WriteOp.WRITER_RELEASE
        else:
            op = WriteOp.OTHER
        return Route(op, run, exact)
    return Route(WriteOp.OTHER, None, exact)


def path_for(op: WriteOp, run: str) -> str:
    """The path of a run write (one of `BUILDABLE`)."""
    if op not in BUILDABLE:
        raise ValueError(f"{op} is not built from a run id alone")
    return f"/v1/runs/{run}{_SUFFIX[op]}"


def batch_path(op: WriteOp, path: str) -> str:
    """Where many ``op`` writes go as one request, from one of their (already bound) paths: a
    `local:` run key is rewritten in the path, never in `run_ref`, so the path is the address."""
    route = classify("POST", path)
    if op is not WriteOp.STEPS or route.op is not op or not route.exact:
        raise ValueError(f"no batch route for {op} at {path!r}")
    return RUN_STEPS_BATCH.format(run_ref=route.run)


# -- the two readers that shape an op file's bytes ----------------------------------------------
# Older drainers share the outbox, so these keep their exact old shapes (review of #3826): a NUL
# escaped here is an event batch an older worker would have refused, and vice versa.
def is_metrics_post(method: str, path: str) -> bool:
    """A metrics POST whose unstorable points are dropped before queueing: a query is ignored,
    a fragment is not."""
    return classify(method, path).op is WriteOp.METRICS and "#" not in path.split("?", 1)[0]


def is_timeline_batch(method: str, path: str) -> bool:
    """A POST whose event text may carry escaped NULs: a run's timeline_events or an ingest batch of runs,
    with no query or fragment."""
    timeline_events = classify(method, path).op in (WriteOp.TIMELINE_EVENTS, WriteOp.INGEST_RUNS)
    return (method or "").upper() == "POST" and timeline_events and "?" not in path and "#" not in path


# -- the run a path addresses -------------------------------------------------------------------
_RUN_PATH = re.compile(r"^/v1/runs/([^/]+)(?:/|$)")
#: The routes whose address holds a project's, thread's or workspace's name. None takes one with a slash in it.
_NAMING_ROUTE = re.compile(r"/v1/(?:projects|threads|workspaces)(?:/|$)")
_DOTS = frozenset((".", ".."))
#: A letter, digit, `-`, `_` or `~` written as `%73`: the same address either way, and the rules read the plain one.
_NEEDLESS_CODE = re.compile(r"%(?:2D|5F|7E|3\d|[46][1-9A-F]|[57][0-9A])", re.IGNORECASE)
#: A path `get_plain_path` may change; a whole address is left alone.
_UNPLAIN = re.compile(r"(?!https?://)(?:[^/]|//|[^?#]*/\.{1,2}(?:[/?#]|$)|[^?#]*%|[^#]*#)")


_ARTIFACT_WRITE = "POST /v1/runs/{run}/artifacts"


def is_artifact_write(method: str, path: str | None) -> bool:
    """A run file's write: a POST to `/v1/runs/{run}/artifacts` or an upload door under it, whose answer may name
    the coordinate the file kept (`kept_coordinate`)."""
    template = get_route_template(method, path)
    return template == _ARTIFACT_WRITE or template.startswith(_ARTIFACT_WRITE + "/")


#: The tails of the routes whose answer hands out storage URLs, `None` for one id: a presigned upload
#: (`.../artifacts/uploads`, `/batch`, `/many`; `/v1/catalog/datasets/uploads`), a multipart grant (its start, its
#: status, more parts) and a presigned download (`.../download`, `/v1/artifacts/download/batch`).
_STORAGE_GRANT_TAILS = (("uploads",), ("uploads", "batch"), ("uploads", "many"), ("multipart",),
                        ("multipart", None), ("multipart", None, "parts"), ("download",), ("download", "batch"))


def is_storage_grant(method: str, path: str | None) -> bool:
    """Does `method path` (a URL's path: anything before `/v1` is the API's own prefix) hand out storage URLs?
    The only answers the service's relay learns a storage host from (N1, D-N1-6): any other 2xx could echo
    a URL a sandboxed caller wrote."""
    if (method or "").upper() not in ("GET", "POST"):
        return False
    bare = (path if isinstance(path, str) else "").split("?", 1)[0].split("#", 1)[0].rstrip("/")
    segments = bare.split("/")
    if "v1" not in segments:
        return False
    segments = segments[segments.index("v1") + 1:]
    for tail in _STORAGE_GRANT_TAILS:
        if len(segments) > len(tail) and all(
                (want is None and bool(got)) or want == got for want, got in zip(tail, segments[-len(tail):])):
            return True
    return False


def get_plain_path(path: str) -> str:
    """``path`` in the one spelling every rule reads: a leading slash, no `#fragment`, no letter encoded (`%73essions`),
    and in an address that holds a name nothing encoded that need not be (the server reads `%2F` as a slash). A part `.` or
    `..` is refused: the HTTP client would drop it with the part before, and a write that takes off the reference `..`
    would delete the project."""
    if not _UNPLAIN.match(path):
        return path
    bare, mark, query = path.partition("#")[0].partition("?")
    parts = _NEEDLESS_CODE.sub(lambda code: unquote(code[0]), bare).lstrip("/").split("/")
    read = unquote(bare).lstrip("/").split("/")
    if _NAMING_ROUTE.match("/" + "/".join(part for part in read if part not in _DOTS)):
        parts = [quote(part, safe="") for part in read]
    if not _DOTS.isdisjoint(parts):
        raise errors.ValidationError(f"`.` and `..` name nothing in an address ({path[:200]!r}); nothing was sent", status=422)
    return "/" + "/".join(parts) + mark + query


def run_ref_of(path: str) -> str | None:
    """The run a v1 path addresses, as written (a query stays on the segment): the lane and
    barrier key stamped on every op, so it keeps the shape older releases stamped."""
    match = _RUN_PATH.match(path)
    return match.group(1) if match else None


# -- the run a write is for, and a route's shape -------------------------------------------------
def _parse_uuid(value: object) -> uuid.UUID | None:
    """``value`` as a uuid by the server's own rule (`uuid.UUID`: hyphenated, 32 hex, braces or a
    `urn:uuid:` prefix), else None."""
    return _parse_uuid_text(value) if isinstance(value, str) else None


@functools.lru_cache(maxsize=1024)
def _parse_uuid_text(value: str) -> uuid.UUID | None:
    """Cached: a status scoped to one run asks it of every queued write, and a queue holds few distinct runs."""
    try:
        return uuid.UUID(value)
    except ValueError:
        return None


def is_run_id(value: object) -> bool:
    """A run's server id (a uuid, in any spelling the server takes), not a slug or a `local:` key."""
    return _parse_uuid(value) is not None


def is_same_run(ref: object, run_ref: str) -> bool:
    """Whether a queued write's ``ref`` names ``run_ref``: as typed, or one run id in two spellings (a writer stamps
    the id as it was given: `run_ref_of`)."""
    if ref == run_ref:
        return True
    ref_id = _parse_uuid(ref)
    return ref_id is not None and ref_id == _parse_uuid(run_ref)


def is_foreign_run(own_run: str | None, target: object) -> bool:
    """A per-run token's process writing ANOTHER run by id, which the server answers 404. A slug,
    a `local:` key or no target is never compared: nothing proves which run it is."""
    target_id = _parse_uuid(target)
    if not own_run or target_id is None:
        return False
    own_id = _parse_uuid(own_run)
    return target_id != own_id if own_id is not None else str(target).lower() != own_run.lower()


# A repository, thread or cluster can have one of these names. Keep it only at a known route.
_RELATION_ROUTES = frozenset({
    RELATIONS,
    PROJECT_RELATIONS.format(project_id="{id}"),
    PROJECT_PAPER_RELATIONS.format(project_id="{id}"),
    PROJECT_EXPERIMENT_RELATIONS.format(project_ref="{id}", experiment_ref="{id}"),
    RUN_RELATIONS.format(run_ref="{run}"),
})
_RELATION_WORDS = frozenset(path.rsplit("/", 1)[1] for path in _RELATION_ROUTES)

#: Every literal word of a route the SDK sends (its writes, uploads and reads). A route's shape
#: keeps only these; anything else in a path (a project slug, a pane or dataset name) is a name.
ROUTE_WORDS = frozenset("""
    by-creation-key
    v1 ingest imports runs projects experiments artifacts uploads multipart parts confirm complete batch
    many points samples steps timeline import metrics metric key-metrics chart-title chart-settings
    writers release heartbeat beat log-chunks traces delivery-stalled writer-gone interruptions hardware
    files file content groups grouped notes sub-notes team-note edit sessions workspaces workspace
    workspace-files manifests versions edges lineage catalog datasets
    environments evals panes visuals overview summary execution-record execution-records events messages sent check-in
    transcript trajectory status title data series inputs outputs references citations citation-graph
    papers paper-edges paragraph checkpoints commits branches branch code code-sources sources
    compute clusters machines nodes integrations wandb wandb-sources google-docs github accounts
    members teams team scopes scope-options tokens service-tokens enrollment-tokens enrollment-token credentials
    capture-credential companion-credential credential-attachment-grants access-groups
    client-installations agents agent-actions-paused launches trials rules run-alerts subscriptions
    unnamed-runs decisions directions intent features capabilities deployment onboarding settings options me server
    shared share unshare undelete restore retire retry revert revoke renew reopen reproduce fork move
    mark pins pinned-projects pin-impact claim cancel extend end refresh reconnect sync poll apply copied created
    counts current latest live default deletion download downloads export preview diff digest query read
    search sql browse gallery filing tree subtree upstream provenance usage uses views web wide
    work templates bundle by-hash coordinates contributors chart-opening base-state
    sandbox-state backfills best brief candidates commands compare connections edits example
    failures fields gc inherited keep media mirror name pulls readme releases
    ack activity agent-settings deployment answer applied availability bundles capture capture-repair chat
    check client client-version command-check companion completions curve device-state
    diagnostics directives documents enroll episode-dataset-scores episode-rewards episode-task-coverage episode-task-history episode-task-totals episode-tasks episodes evidence failure feedback find
    gated-skills gpus head hints import-jobs imports ingest-state key-drops keys links logs machine-curves machine-key owners people
    pings plan plans points-store profile projects-search publish queue-jobs records replies reports
    repositories settings-request stages stats stints tasks turns uninstall uninstalled
    update-reports updates verdict watch weights queue queue-access idle-alerts idle-action insights
    agent-session job-runs goodbye billing checkout old-copy
    threads neighbors link-targets comments attempts at-step
""".split()) | _RELATION_WORDS
#: A segment after one of these names one thing (an id, a slug, a digest): never kept, even
#: when it happens to spell a route word.
_COLLECTIONS = frozenset({"runs", "projects", "experiments", "artifacts", "writers", "groups",
                          "manifests", "files", "uploads", "sessions", "workspaces", "notes", "parts",
                          "datasets", "environments", "evals", "panes", "relations"})
#: Everything after this is a file's path in a workspace: names only, however they are spelled.
_PATH_PREFIX = "workspace-files"


def get_route_template(method: str, path: str | None) -> str:
    """``"POST /v1/runs/{run}/timeline/events"``: a route's shape with every id, slug and query gone, so
    telemetry can name it without a name or key. A segment stays only when it is one of the
    SDK's own route words (`ROUTE_WORDS`) and does not follow a collection; the one after
    `runs` is ``{run}``, any other ``{id}``, and every one after `workspace-files` ``{id}``."""
    bare = (path if isinstance(path, str) else "").split("?", 1)[0].split("#", 1)[0].strip("/")
    shaped: list[str] = []
    previous = ""
    for segment in bare.split("/") if bare else []:
        if previous == "runs":
            shaped.append("{run}")
        elif segment in _RELATION_WORDS:
            shaped.append(segment if f"/{'/'.join(shaped)}/{segment}" in _RELATION_ROUTES else "{id}")
        elif _PATH_PREFIX not in shaped and previous not in _COLLECTIONS and segment in ROUTE_WORDS:
            shaped.append(segment)
        else:
            shaped.append("{id}")
        previous = shaped[-1]  # as shaped: a name never decides what follows it
    return f"{(method or '').upper()} /{'/'.join(shaped)}"[:120]


# -- tokens ---------------------------------------------------------------------------------
def is_ingest(path: str | None) -> bool:
    """Whether a request goes out with the INGEST token."""
    return bool(path) and str(path).startswith("/ingest")


def is_public(path: str) -> bool:
    """Whether a request is a public read that carries no credential."""
    return path.startswith("/public/")


# -- experiment children ------------------------------------------------------------------------
#: The project segment of an experiment child path queued before its project is known:
#: `/v1/projects/~/experiments/{E}/...`. The drain asks where the experiment is filed. `~`
#: cannot be a project slug or id, so an older drainer sends it to a 404 and dead-letters it.
UNPLACED_PROJECT = "~"
_UUID = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
_PLACED_EXPERIMENT_PATH = re.compile(rf"/v1/projects/{_UUID}/experiments/({_UUID})((?:/[^?#]*)?)")
_UNPLACED_EXPERIMENT_PATH = re.compile(r"/v1/projects/~/experiments/([^/?#]+)((?:/[^?#]*)?)")


def unplaced_experiment_path(path: str) -> str:
    """``path`` with an experiment child route's project replaced by `UNPLACED_PROJECT`; any
    other path unchanged."""
    match = _PLACED_EXPERIMENT_PATH.fullmatch(path or "")
    if match is None:
        return path
    return f"/v1/projects/{UNPLACED_PROJECT}/experiments/{match.group(1)}{match.group(2)}"


def unplaced_experiment(path: str | None) -> tuple[str, str] | None:
    """(experiment, rest of the path) of a queued unplaced experiment child write, else None."""
    match = _UNPLACED_EXPERIMENT_PATH.fullmatch(path or "")
    return (match.group(1), match.group(2)) if match else None


# -- pins ---------------------------------------------------------------------------------------
#: A pin queued before its scope is known (outbox T9.14): `/v1/projects/~/pins?scope={id}`. The drain asks what the
#: scope is and posts to its project; an older drainer gets a 422 for `~` and dead-letters it.
_UNPLACED_PINS_PATH = re.compile(rf"/v1/projects/~/pins\?scope=({_UUID})")


def get_unplaced_pin_scope(path: str | None) -> str | None:
    """The scope id of a queued unplaced pin, else None."""
    match = _UNPLACED_PINS_PATH.fullmatch(path or "")
    return match.group(1) if match else None
