"""PinsMixin, Client's methods: pin a view to the top of a project's or a run's page for the whole team,
list and unpin them; the views a coding agent may pin (twin: app/projects/pins)."""

from __future__ import annotations
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import quote
from uuid import UUID

from probe.generated.api_paths import PINNED_PROJECTS, PROJECT_PIN, PROJECT_PINS
from probe.generated.metric_vocabulary import MetricKind

from probe.generated.pins import MAX_METRIC_KIND_CHARS, PinAnchorKind, PinKind

from .... import errors
from ....errors import CapabilityUnavailable

#: The feature `GET /v1/server/features` lists on a server with the pins routes.
PINS_FEATURE = "pins"
#: What a server without them is told (a 404 on the route reads like an unknown project).
_PREDATES_PINS = "This Probe server doesn't support pins yet."
#: The features a server declares once it takes run and experiment pins.
RUN_PINS_FEATURE = "project_run_pins"
EXPERIMENT_PINS_FEATURE = "project_experiment_pins"


@dataclass(frozen=True)
class PinScope:
    """Where a view lives, as the caller named it: its project (which holds the pin) and the anchor,
    the project itself, one of its experiments or one of its runs (whose own page shows its pins), and the
    experiment it is in (an experiment's own id, a run's experiment; None for a project or a run in none)."""

    name: str
    project_id: str
    anchor_kind: PinAnchorKind
    anchor_id: str
    experiment_id: str | None = None

    def to_anchor(self) -> dict[str, str]:
        """The ref's `anchor`: `{kind, id}`."""
        return {"kind": self.anchor_kind.value, "id": self.anchor_id}

    def to_page_query(self) -> dict[str, str]:
        """The list's query for this scope's page: a run's own, else the project's (none)."""
        return {"run_id": self.anchor_id} if self.anchor_kind is PinAnchorKind.RUN else {}


class PinnedView:
    """A view to pin (the dashboard's `ViewRef`): each kind builds its ref for the scope it is on."""

    def build_ref(self, client: Any, scope: PinScope) -> dict[str, Any]:
        """The ref `POST .../pins` takes for this view on `scope`."""
        raise NotImplementedError

    def get_item(self) -> tuple[PinAnchorKind, str] | None:
        """``(kind, id)`` of the run or experiment this view pins itself, else None (a view of a scope)."""
        return None


@dataclass(frozen=True)
class PaneView(PinnedView):
    """A pane on the scope, by its slug (the pin keeps the pane's id: a rename of the slug keeps it).
    ``pane_id``, when you hold it (``save_pane`` returns it), pins that pane without reading it again."""

    slug: str
    pane_id: str | None = None

    def build_ref(self, client: Any, scope: PinScope) -> dict[str, Any]:
        if self.pane_id:
            return {"kind": PinKind.PANE.value, "pane_id": str(self.pane_id)}
        try:
            pane = client.get_pane(scope.anchor_id, self.slug)
        except errors.NotFoundError:
            raise errors.NotFoundError(f"no pane {self.slug!r} on {scope.name!r}") from None
        return {"kind": PinKind.PANE.value, "pane_id": str(pane["id"])}


@dataclass(frozen=True)
class ChartView(PinnedView):
    """One metric's line chart over the scope's runs. `kind` is the metric's, as it was logged:
    `model` (what your code logs), `hardware` (a machine reading) or your
    own (sent lowercase, as the server keys it). The server checks a run there draws it."""

    metric: str
    kind: str = MetricKind.MODEL.value

    def __post_init__(self) -> None:
        if not str(self.metric).strip():
            raise ValueError("name the chart's metric key, e.g. 'train/loss'")
        if not 0 < len(str(self.kind).strip()) <= MAX_METRIC_KIND_CHARS:
            raise ValueError(f"a chart's metric kind is 1 to {MAX_METRIC_KIND_CHARS} characters, e.g. 'model'")

    def build_ref(self, client: Any, scope: PinScope) -> dict[str, Any]:
        return {"kind": PinKind.METRIC_CHART.value, "anchor": scope.to_anchor(),
                "metric_kind": str(self.kind).strip().lower(), "metric_key": self.metric}


@dataclass(frozen=True)
class KeyMetricsView(PinnedView):
    """The scope's whole Key metrics block."""

    def build_ref(self, client: Any, scope: PinScope) -> dict[str, Any]:
        return {"kind": PinKind.KEY_METRICS.value, "anchor": scope.to_anchor()}


@dataclass(frozen=True)
class ParallelView(PinnedView):
    """The scope's parallel coordinates plot."""

    def build_ref(self, client: Any, scope: PinScope) -> dict[str, Any]:
        return {"kind": PinKind.PARALLEL_COORDINATES.value, "anchor": scope.to_anchor()}


@dataclass(frozen=True)
class RunPinView(PinnedView):
    """A run, pinned on its project for the whole team. Its scope is the project, the run's experiment or the run
    itself."""

    run_id: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "run_id", _to_item_id(self.run_id, "a run pin takes the run's id: a UUID, or id:<uuid>"))

    def build_ref(self, client: Any, scope: PinScope) -> dict[str, Any]:
        _refuse_other_item(client, scope, self)
        if not client.supports_feature(RUN_PINS_FEATURE):
            raise CapabilityUnavailable(RUN_PINS_FEATURE, "This Probe server does not accept project run pins yet.")
        return self.to_ref()

    def get_item(self) -> tuple[PinAnchorKind, str]:
        return PinAnchorKind.RUN, self.run_id

    def to_ref(self) -> dict[str, Any]:
        """The run pin's ref, as the server keeps it."""
        return {"kind": PinKind.RUN.value, "run_id": self.run_id}


@dataclass(frozen=True)
class ExperimentPinView(PinnedView):
    """An experiment, pinned on its project for the whole team. Its scope is the project, the experiment itself or
    one of its runs."""

    experiment_id: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "experiment_id", _to_item_id(
            self.experiment_id, "an experiment pin takes the experiment's id: a UUID, or id:<uuid>"))

    def build_ref(self, client: Any, scope: PinScope) -> dict[str, Any]:
        _refuse_other_item(client, scope, self)
        if not client.supports_feature(EXPERIMENT_PINS_FEATURE):
            raise CapabilityUnavailable(EXPERIMENT_PINS_FEATURE, "This Probe server doesn't support experiment pins yet.")
        return self.to_ref()

    def get_item(self) -> tuple[PinAnchorKind, str]:
        return PinAnchorKind.EXPERIMENT, self.experiment_id

    def to_ref(self) -> dict[str, Any]:
        """The experiment pin's ref, as the server keeps it."""
        return {"kind": PinKind.EXPERIMENT.value, "experiment_id": self.experiment_id}


def _to_item_id(value: str, refusal: str) -> str:
    """A run's or experiment's id as the server spells it (lowercase, hyphenated); `id:` taken off."""
    try:
        return str(UUID(str(value).strip().removeprefix("id:")))
    except ValueError:
        raise ValueError(refusal) from None


def _refuse_other_item(client: Any, scope: PinScope, view: PinnedView) -> None:
    """A run or experiment pin goes on its project. Its scope may name that project, the item itself, a run's own
    experiment or one of an experiment's runs; never another run or experiment, nor an experiment the run is not in
    (`probe pin add <experiment> --run R` worked before the item shortcuts, D1)."""
    kind, item_id = view.get_item()
    if scope.anchor_kind is PinAnchorKind.PROJECT or (scope.anchor_kind is kind and scope.anchor_id == item_id):
        return
    if kind is PinAnchorKind.EXPERIMENT and scope.anchor_kind is PinAnchorKind.RUN:
        if scope.experiment_id == item_id:
            return
        raise errors.ValidationError(
            f"run {scope.name!r} is not in experiment {item_id}: pin the experiment on its project, or name the "
            "experiment itself or one of its runs"
        )
    if kind is PinAnchorKind.RUN and scope.anchor_kind is PinAnchorKind.EXPERIMENT:
        if client._resolve_item_scope(view).experiment_id == scope.anchor_id:
            return
        raise errors.ValidationError(
            f"run {item_id} is not in experiment {scope.name!r}: pin the run on its project or its own experiment, "
            "or name the run itself"
        )
    raise errors.ValidationError(
        f"{scope.name!r} names another {scope.anchor_kind.value}: pin the {kind.value} on its project, or name the "
        f"{kind.value} itself"
    )


@dataclass(frozen=True)
class Pin:
    """One pin as the server keeps it (`PinOut`): the view's ref and where it lives, oldest first. A
    pane pin also names its pane's slug."""

    id: str
    project_id: str
    kind: str
    ref: Mapping[str, Any] = field(hash=False)  # a dict: hashing a Pin hashes the rest
    ref_key: str
    anchor_kind: str
    anchor_id: str
    position: int
    created_at: str
    pane_slug: str | None = None
    run: Mapping[str, Any] | None = field(default=None, hash=False)

    @classmethod
    def from_answer(cls, answer: Mapping[str, Any]) -> Pin:
        """A pin from the server's JSON."""
        anchor = answer.get("anchor") or {}
        return cls(
            id=str(answer["id"]), project_id=str(answer["project_id"]), kind=str(answer["kind"]),
            ref=dict(answer.get("ref") or {}), ref_key=str(answer.get("ref_key") or ""),
            anchor_kind=str(anchor.get("kind") or ""), anchor_id=str(anchor.get("id") or ""),
            position=int(answer.get("position") or 0), created_at=str(answer.get("created_at") or ""),
            pane_slug=answer.get("pane_slug"), run=answer.get("run"),
        )

    def get_page(self) -> tuple[str, str]:
        """``(kind, id)`` of the dashboard page that shows it: its run's for a run's view, else its project's."""
        if self.anchor_kind == PinAnchorKind.RUN.value:
            return PinAnchorKind.RUN.value, self.anchor_id
        return PinAnchorKind.PROJECT.value, self.project_id

    def to_dict(self) -> dict[str, Any]:
        """The server's shape again, for printing."""
        return {
            "id": self.id, "project_id": self.project_id, "kind": self.kind, "ref": dict(self.ref),
            "ref_key": self.ref_key, "anchor": {"kind": self.anchor_kind, "id": self.anchor_id},
            "pane_slug": self.pane_slug, "position": self.position, "created_at": self.created_at,
            **({"run": dict(self.run)} if self.run is not None else {}),
        }


class PinsMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client."""

    # -- pins (a project's Pinned area, shared by the team) ---------------------
    #
    # A pin lives on a PROJECT (`/v1/projects/{P}/pins`); a view on one of its
    # experiments or runs is pinned there with that experiment or run as its
    # anchor (a run's pins show on the run's page, not the project's). `scope` is
    # a project or experiment slug, or a project's, experiment's or run's uuid
    # (`id:<uuid>` too). Pin rarely, never from a script: pins sit at the top of
    # the page for everyone.

    def add_pin(self, scope: str | None, view: PinnedView, *, can_queue: bool = False) -> Pin | None:
        """``POST /v1/projects/{P}/pins``: pin ``view`` (a ``PaneView``, ``ChartView``, ``KeyMetricsView``,
        ``ParallelView``, ``RunPinView`` or ``ExperimentPinView``) of ``scope`` to its project. ``scope`` None: a run's
        or experiment's own (``NotFoundError`` "not in Probe yet" before it is filed). Pinning a view again
        returns its existing pin. ``ValidationError``: 422 ``pins_full`` at the cap (24),
        ``unknown_metric`` for a chart no run there draws; ``NotFoundError`` for a pane, project or
        experiment that isn't there. ``can_queue``: a pin Probe does not answer is queued (`Client.write`; pinning
        twice answers the one pin) and None returned (outbox T9.14); so is one whose features read Probe did not
        answer, and one named by ``id:<uuid>`` whose scope it did not look up: the drain places that one. A run or
        experiment pin is never queued: an unpin could not cancel it, so it would come back (pin DESIGN.md, D15)."""
        if not isinstance(view, PinnedView):
            raise TypeError("pin a PaneView, ChartView, KeyMetricsView, ParallelView, RunPinView or ExperimentPinView")
        can_queue = can_queue and view.get_item() is None
        self._require_pins(can_queue=can_queue)
        found = self._resolve_item_scope(view) if scope is None else self._resolve_pin_scope(scope, can_queue=can_queue)
        ref = view.build_ref(self, found)
        if can_queue:
            from ....delivery.sender.sender import as_command_writes

            with as_command_writes():
                if found.project_id == UNPLACED_PROJECT:  # the drain places it (`routes.get_unplaced_pin_scope`)
                    answer = self.write("POST", f"/v1/projects/{UNPLACED_PROJECT}/pins?scope={found.anchor_id}", {"ref": ref})
                else:
                    answer = self.write("POST", PROJECT_PINS.format(project_id=found.project_id), {"ref": ref})
            return None if answer is None else Pin.from_answer(answer)
        answer = self.transport.post(PROJECT_PINS.format(project_id=found.project_id), {"ref": ref}, idempotent=True)
        return Pin.from_answer(answer)

    def list_pinned_projects(self, *, workspace_id: str | None = None) -> list[str]:
        """IDs of team-pinned projects visible to you, optionally filtered to one workspace."""
        query = {"workspace_id": workspace_id} if workspace_id else None
        return self.transport.get(PINNED_PROJECTS, params=query)["project_ids"]

    def set_project_pins(self, project_ids: list[str], *, is_pinned: bool, workspace_id: str | None = None) -> None:
        """Pin or unpin projects for the team. Requires edit access to every selected project."""
        self.transport.put(PINNED_PROJECTS, {
            "project_ids": project_ids, "is_pinned": is_pinned, "workspace_id": workspace_id,
        })

    def list_pins(self, project: str) -> list[Pin]:
        """``GET /v1/projects/{P}/pins``: the project's pins, oldest first (an experiment names its
        project's; a run its own page's, ``?run_id=``)."""
        self._require_pins()
        found = self._resolve_pin_scope(project)
        answer = self.transport.get(PROJECT_PINS.format(project_id=found.project_id), params=found.to_page_query() or None)
        return [Pin.from_answer(row) for row in (answer or {}).get("pins") or []]

    def set_inherited_pane_pin(self, run: str, pane_id: str, *, is_pinned: bool) -> None:
        """Show or hide an inherited pane on one run's Overview for the team. The pane stays in Metrics."""
        self._require_pins()
        scope = self._resolve_pin_scope(run)
        if scope.anchor_kind is not PinAnchorKind.RUN:
            raise errors.ValidationError("name a run to change its inherited pane pin")
        try:
            self.transport.put(
                PROJECT_PINS.format(project_id=scope.project_id),
                {"run_id": scope.anchor_id, "pane_id": pane_id, "is_pinned": is_pinned},
            )
        except errors.RosError as exc:
            if exc.status == 405:
                raise CapabilityUnavailable("inherited pane pins", "This Probe server can't pin inherited panes yet.") from None
            raise

    def remove_pin(self, project: str, pin_id: str) -> None:
        """``DELETE /v1/projects/{P}/pins/{pin_id}``: unpin; the view itself stays. ``NotFoundError``
        (``pin_not_found``) for a pin that isn't on the project."""
        bare = str(pin_id).strip().removeprefix("id:")
        if not _is_uuid(bare):
            raise errors.ValidationError(f"a pin id is a uuid (`probe pin list` prints them), not {pin_id!r}")
        self._require_pins()
        project_id = self._resolve_pin_scope(project).project_id
        self.transport.delete(PROJECT_PIN.format(project_id=project_id, pin_id=quote(bare, safe='')))

    def remove_item_pin(self, view: PinnedView) -> Pin:
        """Unpin a run or experiment (``view``: its ``RunPinView`` or ``ExperimentPinView``) from its project: read
        the project's pins, ``DELETE`` the one of that item. ``NotFoundError``: not in Probe yet, or not pinned."""
        self._require_pins()
        found = self._resolve_item_scope(view)
        ref = view.build_ref(self, found)  # an experiment's: only on a server that takes experiment pins (D17)
        answer = self.transport.get(PROJECT_PINS.format(project_id=found.project_id))
        pins = [Pin.from_answer(row) for row in (answer or {}).get("pins") or []]
        pinned = [pin for pin in pins if dict(pin.ref) == ref]
        if not pinned:
            kind, item_id = view.get_item()
            raise errors.NotFoundError(f"{kind.value} {item_id} is not pinned")
        try:
            self.transport.delete(PROJECT_PIN.format(project_id=found.project_id, pin_id=quote(pinned[0].id, safe='')))
        except errors.NotFoundError:
            pass  # gone already: a retried DELETE whose first answer was lost, or an unpin at the same moment
        return pinned[0]

    def _require_pins(self, *, can_queue: bool = False) -> None:
        """Ask the server first: a 404 on the pins route can't be told from an unknown project. ``can_queue``: a
        read Probe does not answer is skipped, as the pin is queued (a server without pins refuses it when sent)."""
        from ....delivery.sender.resend_rule import is_queueable

        try:
            is_on = self.supports_feature(PINS_FEATURE)
        except Exception as exc:
            if can_queue and is_queueable(exc):
                return
            raise
        if not is_on:
            raise CapabilityUnavailable(PINS_FEATURE, _PREDATES_PINS)

    def _resolve_item_scope(self, view: PinnedView) -> PinScope:
        """The scope of the run or experiment ``view`` pins: the item itself, by its id (``GET /v1/scopes/{id}``)."""
        item = view.get_item()
        if item is None:
            raise errors.ValidationError("name the scope: only a run or an experiment pins without one")
        kind, item_id = item
        try:
            found = self._resolve_pin_scope(f"id:{item_id}")
        except errors.NotFoundError:
            raise errors.NotFoundError(f"{kind.value} {item_id} is not in Probe yet") from None
        if found.anchor_kind is not kind:
            raise errors.ValidationError(f"{item_id} is not a {kind.value}: its kind in Probe is {found.anchor_kind.value}")
        return found

    def _resolve_pin_scope(self, scope: str, *, can_queue: bool = False) -> PinScope:
        """The project that holds a scope's pins and the anchor its views live on: one
        ``GET /v1/scopes``: by id for ``id:<uuid>`` or a bare uuid in its printed form (`_id_ref`;
        a 32-hex slug stays a slug), else by slug (``slug:`` taken off, whatever follows). ``can_queue``: an id
        Probe did not look up is unplaced (`UNPLACED_PROJECT`), its anchor's kind set when the drain places it."""
        name = str(scope).strip()
        is_id = _id_ref(name)
        bare = name.removeprefix("id:") if is_id else name.removeprefix("slug:")
        if not bare:
            raise errors.ValidationError("name the project or experiment (a slug or id:<uuid>), or a run (id:<uuid>)")
        try:
            if is_id:
                found = self.get_scope(quote(bare, safe=""))
            else:
                found = self.get_scope_by_slug(bare)
        except errors.NotFoundError:
            raise errors.NotFoundError(f"no project, experiment or run {name!r}") from None
        except Exception as exc:
            from ....delivery.sender.resend_rule import is_queueable

            if not (can_queue and is_id and _is_uuid(bare) and is_queueable(exc)):
                raise
            # Hyphenated, as the drain matches it (`routes.get_unplaced_pin_scope`): `id:` takes any uuid spelling.
            return PinScope(name=name, project_id=UNPLACED_PROJECT, anchor_kind=PinAnchorKind.PROJECT,
                            anchor_id=str(UUID(bare)))
        try:
            anchor_kind = PinAnchorKind(found.get("kind"))
        except ValueError:
            raise errors.ValidationError(
                f"{name!r} is a {found.get('kind')}: name a project, an experiment or a run"
            ) from None
        experiment_id = found.get("experiment_id")
        return PinScope(name=name, project_id=str(found["project_id"]), anchor_kind=anchor_kind,
                        anchor_id=str(found["id"]), experiment_id=None if experiment_id is None else str(experiment_id))


from probe.sdk.routes import UNPLACED_PROJECT  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.client.ids import _id_ref, _is_uuid  # noqa: E402 -- pieces need each other; the front door loads this one first
