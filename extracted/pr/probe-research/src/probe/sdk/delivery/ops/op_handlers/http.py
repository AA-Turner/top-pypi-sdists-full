"""HttpOpHandler: deliver http and rejected_http ops, placing an experiment child write at its experiment's project and an
unplaced pin at its scope's."""

from __future__ import annotations

from probe.generated.api_paths import PROJECT_PINS
from probe.generated.pins import PinAnchorKind, PinKind

from .... import errors, routes


def _placed(client, op: dict) -> dict | None:
    """Deliver a journaled experiment child write (or an unplaced pin, `_send_placed_pin`) at the project its
    experiment is filed in NOW (``client._on_experiment``: placed once per client, again on a 404 at a
    remembered project). None for any other op.

    A route-absent server (older than X21) is answered as its own 404, which
    dead-letters like any refusal, not as a capability error the drain would not classify."""
    pin_scope = routes.get_unplaced_pin_scope(op.get("path"))
    if pin_scope is not None:
        return {"response": _send_placed_pin(client, op, pin_scope)}
    unplaced = routes.unplaced_experiment(op.get("path"))
    if unplaced is None:
        return None
    experiment, rest = unplaced

    def send(project: str, experiment: str):
        return client.transport.request(
            op["method"],
            f"/v1/projects/{project}/experiments/{experiment}{rest}",
            json_body=op.get("body"),
        )

    try:
        return {"response": client._on_experiment(send, experiment)}
    except errors.CapabilityUnavailable as exc:
        if isinstance(exc.__cause__, errors.RosError):
            raise exc.__cause__ from None
        raise


def _send_placed_pin(client, op: dict, scope_id: str):
    """POST a pin queued before its scope was looked up (outbox T9.14) to that scope's project, its view anchored
    on the scope as it is. A scope Probe does not know is its 404: a dead letter."""
    scope = client.get_scope(scope_id)
    body = dict(op.get("body") or {})
    ref = dict(body.get("ref") or {})
    if "anchor" in ref:
        ref["anchor"] = {"kind": scope.get("kind"), "id": str(scope.get("id"))}
    elif ref.get("kind") == PinKind.RUN.value and scope.get("kind") == PinAnchorKind.RUN.value:
        raise errors.ValidationError("a run pin goes on its project; use the project as the destination", status=422)
    return client.transport.request("POST", PROJECT_PINS.format(project_id=scope['project_id']), json_body={**body, "ref": ref})
