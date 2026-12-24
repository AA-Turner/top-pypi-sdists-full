"""First-class Python API for Dreamscale custom deployments (``dreamscale.deployments``).

Mirrors ``dreamscale.datasets`` and ``dreamscale.trainings``:

    import dreamscale

    dep = dreamscale.deployments.create(
        "hf://org/towel-fold", preset="bimanual_yam", slug="towel-fold"
    )
    dep.wait()
    policy = dep.connect()

    # Iterate in-place without changing robot code:
    dep.promote("hf://org/towel-fold-v2", note="added recovery demos")
    dep.rollback()

    # Move regions in-place without rebuilding:
    dep.set_region("japan")
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from typing import Any

from dreamscale import errors
from dreamscale.config import load_config
from dreamscale.control import ControlPlaneClient


def _call(client_factory: Callable[..., Any], method: str, *args: Any, **kwargs: Any) -> Any:
    config = load_config()
    if not config.api_key:
        raise errors.catalog("not_configured")

    async def _run():
        client = client_factory(config.control_plane_url, config.api_key)
        try:
            return await getattr(client, method)(*args, **kwargs)
        finally:
            await client.close()

    return asyncio.run(_run())


@dataclass(frozen=True)
class DeploymentRevision:
    """One immutable checkpoint revision of a deployment."""

    data: dict[str, Any]

    @property
    def id(self) -> str:
        return str(self.data["id"])

    @property
    def deployment_id(self) -> str:
        return str(self.data["deployment_id"])

    @property
    def revision_number(self) -> int:
        return int(self.data["revision_number"])

    @property
    def status(self) -> str:
        return str(self.data["status"])

    @property
    def is_active(self) -> bool:
        return bool(self.data.get("is_active"))

    @property
    def source(self) -> dict[str, Any]:
        return dict(self.data.get("source") or {})

    @property
    def note(self) -> str | None:
        return self.data.get("note")

    @property
    def error(self) -> dict[str, Any] | None:
        return self.data.get("error")

    def __repr__(self) -> str:
        active = " active" if self.is_active else ""
        return f"DeploymentRevision(v{self.revision_number} {self.status}{active})"


class Deployment(Mapping[str, Any]):
    """A custom Dreamscale deployment handle.

    Implements ``Mapping[str, Any]`` so existing code reading dict keys (such as
    ``deployment["id"]`` or ``deployment["model"]`` from ``Training.deploy()``) continues to
    work seamlessly alongside typed attributes and methods.
    """

    def __init__(
        self,
        data: dict[str, Any],
        *,
        client_factory: Callable[..., Any] = ControlPlaneClient,
    ) -> None:
        self._data: dict[str, Any] = dict(data)
        self._client_factory = client_factory

    # Mapping protocol for backwards compatibility with dict callers
    def __getitem__(self, key: str) -> Any:
        return self._data[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self._data)

    def __len__(self) -> int:
        return len(self._data)

    @property
    def data(self) -> dict[str, Any]:
        return dict(self._data)

    @property
    def id(self) -> str:
        return str(self._data["id"])

    @property
    def name(self) -> str:
        return str(self._data.get("name") or self._data.get("slug") or self.id)

    @property
    def slug(self) -> str | None:
        return self._data.get("slug")

    @property
    def full_slug(self) -> str | None:
        return self._data.get("full_slug")

    @property
    def ref(self) -> str:
        return str(self.full_slug or self.slug or self.id)

    @property
    def model(self) -> str:
        return str(self._data["model"])

    @property
    def base_model(self) -> str:
        return str(self._data.get("base_model") or self._data["model"])

    @property
    def status(self) -> str:
        return str(self._data["status"])

    @property
    def region(self) -> str:
        return str(self._data.get("region") or "us-west")

    @property
    def fallback_region(self) -> str | None:
        return self._data.get("fallback_region")

    @property
    def region_fallback(self) -> bool:
        return self._data.get("region_fallback") is not False

    @property
    def keep_warm(self) -> str:
        return str(self._data.get("keep_warm") or "off")

    @property
    def keep_warm_robots(self) -> int:
        return int(self._data.get("keep_warm_robots") or 1)

    @property
    def rtc_method(self) -> str | None:
        return self._data.get("rtc_method")

    @property
    def archived(self) -> bool:
        return bool(self._data.get("archived"))

    @property
    def active_revision(self) -> int:
        return int(self._data.get("active_revision") or 1)

    @property
    def revision_count(self) -> int:
        return int(self._data.get("revision_count") or 1)

    @property
    def building_revision(self) -> int | None:
        val = self._data.get("building_revision")
        return int(val) if val is not None else None

    @property
    def warm(self) -> dict[str, Any] | None:
        w = self._data.get("warm")
        return dict(w) if isinstance(w, dict) else None

    @property
    def source(self) -> dict[str, Any]:
        return dict(self._data.get("source") or {})

    @property
    def error(self) -> dict[str, Any] | None:
        return self._data.get("error")

    def __repr__(self) -> str:
        return f"Deployment({self.ref!r}, status={self.status!r}, region={self.region!r})"

    def refresh(self) -> Deployment:
        """Fetch the latest deployment state from the control plane."""
        self._data = _call(self._client_factory, "get_checkpoint", self.id)
        return self

    def wait(
        self,
        *,
        quiet: bool = False,
        poll_s: float = 5.0,
        sleep: Callable[[float], None] = time.sleep,
    ) -> Deployment:
        """Wait until the deployment finishes building (or a background revision finishes)."""
        while self.status == "building" or self.building_revision is not None:
            if not quiet:
                phase = (self._data.get("progress") or {}).get("phase") or "building"
                print(f"[{self.ref}] {phase}...", flush=True)
            sleep(poll_s)
            self.refresh()
        if self.status == "failed":
            err = self.error or {}
            raise errors.DreamscaleError(
                errors.ErrorInfo(
                    code=str(err.get("code") or "deployment_failed"),
                    problem=str(err.get("message") or f"Deployment {self.ref} failed"),
                    cause="the deployment build failed",
                    fix=str(err.get("fix") or "Inspect the checkpoint and try again."),
                )
            )
        return self

    def connect(self, **kwargs: Any):
        """Connect to this deployment and return a live ``Policy``."""
        import dreamscale

        return dreamscale.connect(self.ref, **kwargs)

    async def aconnect(self, **kwargs: Any):
        """Connect asynchronously to this deployment and return an ``AsyncPolicy``."""
        import dreamscale

        return await dreamscale.aconnect(self.ref, **kwargs)

    def set_region(self, region: str) -> Deployment:
        """Move this deployment to another live region without rebuilding."""
        self._data = _call(self._client_factory, "set_deployment_region", self.id, region)
        return self

    def set_keep_warm(
        self,
        value: str,
        *,
        robots: int | None = None,
        now: bool = False,
        take_over_from: str | Deployment | None = None,
    ) -> Deployment:
        """Configure keep-warm (``'off'``, ``'10m'``..``'12h'``, ``'always'``)."""
        source = take_over_from.id if isinstance(take_over_from, Deployment) else take_over_from
        self._data = _call(
            self._client_factory,
            "set_deployment_keep_warm",
            self.id,
            value,
            take_over_from=source,
            robots=robots,
            now=now,
        )
        return self

    def set_rtc(self, method: str, *, max_delay: int | None = None) -> Deployment:
        """Change real-time chunking for new sessions without rebuilding."""
        self._data = _call(
            self._client_factory, "set_deployment_rtc", self.id, method, max_delay=max_delay
        )
        return self

    def set_fallback(self, enabled: bool) -> Deployment:
        """Enable or disable automatic region fallback for new servers."""
        self._data = _call(
            self._client_factory, "set_deployment_region_fallback", self.id, enabled
        )
        return self

    def rename(self, slug: str) -> Deployment:
        """Rename this deployment's slug (old slug stays valid as a redirect)."""
        self._data = _call(self._client_factory, "rename_deployment", self.id, slug=slug)
        return self

    def restart(self) -> Deployment:
        """Restart running servers so connected robots pick up new settings on reconnect."""
        self._data = _call(self._client_factory, "restart_deployment", self.id)
        return self

    def stop(self) -> Deployment:
        """Stop running servers now and turn keep-warm off."""
        self._data = _call(self._client_factory, "stop_deployment", self.id)
        return self

    def archive(self) -> Deployment:
        """Soft-archive this deployment (stops servers and hides from default list)."""
        self._data = _call(self._client_factory, "set_deployment_archived", self.id, True)
        return self

    def unarchive(self) -> Deployment:
        """Restore an archived deployment back into the active list."""
        self._data = _call(self._client_factory, "set_deployment_archived", self.id, False)
        return self

    def sessions(self) -> builtins_list[dict[str, Any]]:
        """Return currently active sessions and live latency/transport telemetry."""
        return builtins_list(_call(self._client_factory, "list_deployment_sessions", self.id))

    def revisions(self) -> list[DeploymentRevision]:
        """Return this deployment's immutable revision history, newest first."""
        payload = _call(self._client_factory, "list_deployment_revisions", self.id)
        return [DeploymentRevision(row) for row in payload.get("revisions") or []]

    def promote(
        self,
        source: str | None = None,
        *,
        training_run_id: str | None = None,
        step: int | None = None,
        from_deployment: str | Deployment | None = None,
        revision: str | None = None,
        path: str | None = None,
        note: str | None = None,
        hf_token: str | None = None,
        auto_activate: bool = True,
        wait: bool = True,
    ) -> Deployment:
        """Promote a new checkpoint onto this deployment without downtime."""
        from_id = (
            from_deployment.id if isinstance(from_deployment, Deployment) else from_deployment
        )
        result = _call(
            self._client_factory,
            "promote_deployment",
            self.id,
            repo=source,
            revision=revision,
            source_path=path,
            hf_token=hf_token,
            training_run_id=training_run_id,
            step=step,
            from_deployment_id=from_id,
            note=note,
            auto_activate=auto_activate,
        )
        if isinstance(result.get("deployment"), dict):
            self._data = result["deployment"]
        rev = result.get("revision") or {}
        if rev.get("status") == "failed":
            self._raise_revision_failed(rev)
        if wait and not result.get("instant"):
            rev_id = rev.get("id")
            rev_num = rev.get("revision_number")
            while True:
                revs = self.revisions()
                cur = next(
                    (
                        r
                        for r in revs
                        if (rev_id and r.id == rev_id)
                        or (rev_num is not None and r.revision_number == rev_num)
                    ),
                    None,
                )
                if cur is None or cur.status != "building":
                    self.refresh()
                    if cur is not None and cur.status == "failed":
                        self._raise_revision_failed(cur.data)
                    break
                time.sleep(5.0)
        return self

    def _raise_revision_failed(self, rev: Mapping[str, Any]) -> None:
        err = rev.get("error") or {}
        num = rev.get("revision_number")
        raise errors.DreamscaleError(
            errors.ErrorInfo(
                code=str(err.get("code") or "revision_failed"),
                problem=str(
                    err.get("message")
                    or f"Revision v{num} for {self.ref} failed (previous revision remains live)"
                ),
                cause="the revision build failed; your previous revision is still serving",
                fix=str(err.get("fix") or "Inspect the checkpoint and try promoting again."),
            )
        )

    def rollback(self, revision: int | str | None = None) -> Deployment:
        """Roll back to the previous ready revision (or an explicit revision number/ID)."""
        result = _call(self._client_factory, "rollback_deployment", self.id, revision=revision)
        if isinstance(result.get("deployment"), dict):
            self._data = result["deployment"]
        return self

    def delete(self) -> None:
        """Permanently delete this deployment (owners only)."""
        _call(self._client_factory, "delete_checkpoint", self.id)


def get(ref: str, *, client_factory: Callable[..., Any] = ControlPlaneClient) -> Deployment:
    """Look up a deployment by ``<account>/<slug>``, bare slug, or ``ckpt_...`` ID."""
    return Deployment(_call(client_factory, "get_checkpoint", ref), client_factory=client_factory)


def list(
    model: str | None = None,
    *,
    include_archived: bool = False,
    client_factory: Callable[..., Any] = ControlPlaneClient,
) -> builtins_list[Deployment]:
    """List your organization's deployments."""
    payload = _call(
        client_factory, "list_checkpoints", model, include_archived=include_archived
    )
    rows = payload.get("checkpoints") or payload.get("deployments") or []
    return [Deployment(row, client_factory=client_factory) for row in rows]


def inspect(
    repo: str,
    *,
    base: str = "auto",
    revision: str | None = None,
    path: str | None = None,
    hf_token: str | None = None,
    client_factory: Callable[..., Any] = ControlPlaneClient,
) -> dict[str, Any]:
    """Inspect a Hugging Face repo or local checkpoint folder without uploading weights."""
    from dreamscale.checkpoints_cmd import run_inspect

    return run_inspect(
        repo=repo,
        base=base,
        revision=revision,
        path=path,
        hf_token=hf_token,
        client_factory=client_factory,
        print_fn=lambda _: None,
    )


def create(
    repo: str | None = None,
    *,
    base: str | None = None,
    preset: str | None = None,
    embodiment: dict[str, Any] | None = None,
    slug: str | None = None,
    region: str = "auto",
    revision: str | None = None,
    path: str | None = None,
    rtc: str | None = None,
    rtc_max_delay: int | None = None,
    keep_warm: str | None = None,
    region_fallback: bool | None = None,
    official: str | None = None,
    hf_token: str | None = None,
    wait: bool = True,
    client_factory: Callable[..., Any] = ControlPlaneClient,
) -> Deployment:
    """Create a deployment from a Hugging Face repo, local folder, or official checkpoint."""
    from dreamscale.checkpoints_cmd import (
        AUTO_REGION,
        _inspect_local,
        check_region,
        local_source,
        parse_base,
        parse_rtc,
        run_add,
        upload_checkpoint,
    )

    resolved_base = parse_base(base)
    spec = dict(embodiment) if embodiment is not None else (
        {"preset": preset} if preset is not None else None
    )
    resolved_region = (
        check_region(client_factory, resolved_base, resolved_base, region, print_fn=lambda _: None)
        if region == AUTO_REGION
        else region
    )
    extra: dict[str, Any] = {}
    repo_arg = repo
    source_path_arg = path
    if repo is not None and official is None:
        folder = local_source(repo, resolved_base)
        if folder is not None:
            found = _inspect_local(
                client_factory, folder, print_fn=lambda _: None, path=path
            )
            upload_id = upload_checkpoint(
                client_factory,
                folder,
                found,
                print_fn=lambda _: None,
                base_model=resolved_base,
            )
            repo_arg = None
            extra["upload_id"] = upload_id
            extra["shown"] = str(folder.root)
            if found.get("source_format"):
                extra["source_format"] = found["source_format"]
            if source_path_arg is None and (found.get("request") or {}).get("source_path"):
                source_path_arg = found["request"]["source_path"]
    row = run_add(
        repo=repo_arg,
        model=resolved_base,
        revision=revision,
        hf_token=hf_token,
        embodiment=spec,
        region=resolved_region,
        wait=wait,
        client_factory=client_factory,
        print_fn=lambda _: None,
        slug=slug,
        source_path=source_path_arg,
        rtc_method=parse_rtc(rtc),
        rtc_max_delay=rtc_max_delay,
        keep_warm=keep_warm,
        region_fallback=region_fallback,
        official=official,
        **extra,
    )
    return Deployment(row, client_factory=client_factory)


def delete(ref: str, *, client_factory: Callable[..., Any] = ControlPlaneClient) -> None:
    """Permanently delete a deployment by name or ID."""
    _call(client_factory, "delete_checkpoint", ref)


builtins_list = __builtins__["list"] if isinstance(__builtins__, dict) else __builtins__.list

__all__ = [
    "Deployment",
    "DeploymentRevision",
    "create",
    "delete",
    "get",
    "inspect",
    "list",
]
