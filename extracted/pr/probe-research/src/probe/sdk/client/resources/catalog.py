"""CatalogResource (client.catalog, typed reads) and CatalogMixin, Client's methods: checkpoints,
sources, manifests, datasets, provenance, versions, pin impact, upload gc
(twin: app/files/catalog)."""

from __future__ import annotations
from ....generated.sdk_models import ArtifactPinImpact, ArtifactVersionOut, SourceListOut, SourceOut, UsageOut
from ..resource import Resource
import os
import warnings
from pathlib import Path
from typing import Any

from probe.generated.api_paths import (
    ARTIFACT,
    ARTIFACTS_UPLOADS_GC,
    ARTIFACT_CONFIRM,
    ARTIFACT_PIN_IMPACT,
    ARTIFACT_VERSIONS,
    ARTIFACT_VERSION_DOWNLOAD,
    CATALOG_CHECKPOINT,
    CATALOG_CHECKPOINTS,
    CATALOG_DATASET,
    CATALOG_DATASETS,
    CATALOG_DATASETS_UPLOADS,
    CATALOG_DATASET_FILES,
    CATALOG_DATASET_RUNS,
    CATALOG_ENVIRONMENT,
    CATALOG_ENVIRONMENTS,
    CATALOG_EVAL,
    CATALOG_EVALS,
    CATALOG_MANIFEST,
    CATALOG_SOURCES,
    CATALOG_USAGE,
    ENVIRONMENTS,
    EVALS,
    PROVENANCE,
    RUN_USES,
    SHARED_FILE_CONFIRM,
    SOURCE,
    SOURCES,
)
from ....models import (
    ArtifactVersionCreate,
    UploadGcRequest)
from ...run.readback import readback as _checkpoints
# scanning disabled: from .secret_gate import ArtifactRedactedWarning, check_upload, freeze_upload, prepare_upload
from ...secret_gate import ArtifactRedactedWarning
from ...values.stated_uri import get_stated_uri


class CatalogMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client."""

    # -- checkpoints (probe.sdk.run.readback.readback) ----------------------------------
    def checkpoint(
        self,
        run_id: str,
        which: str = "latest",
        *,
        callback: str | None = None,
        recoverable: bool = True,
    ) -> dict | None:
        """The run's ``"latest"`` (highest step) or ``"best"`` (``meta.best``)
        checkpoint row, or None. ``recoverable=True`` skips one whose bytes are
        gone: an upload with a file not (yet) stored, or a location known to be
        gone, so ``"latest"`` is the newest save that can be had. A save from a
        range a rewind abandoned (``meta.rewound``) is never picked. Two
        Lightning callbacks each marking a best raise ``AmbiguousCheckpoint``
        unless ``callback=`` names one."""
        row, _files = _checkpoints.find(self, run_id, which, callback=callback, recoverable_only=recoverable)
        return row

    def download_checkpoint(self, checkpoint: dict | str, dest: str | os.PathLike) -> dict:
        """Write a checkpoint's stored files under the folder ``dest`` (a row
        from :meth:`checkpoint`, or its id), each checked against its sha256.
        Raises ``CheckpointNotStored`` naming what is missing, or where a
        location-only checkpoint is, before writing anything."""
        row = self.get_artifact(checkpoint) if isinstance(checkpoint, str) else checkpoint
        result = _checkpoints.download(self, row, dest)
        if result.get("redacted"):
            warnings.warn(
                f"probe: checkpoint {result.get('checkpoint')} has files stored with a credential "
                f"masked, so they differ from what was saved: {', '.join(result['redacted'])}",
                ArtifactRedactedWarning,
                stacklevel=2,
            )
        return result

    # -- the data catalog (plan data-catalog C1-C11; probe.sdk.catalog) -------
    # Datasets, checkpoints and sources as first-class things. These are the
    # plain HTTP calls: they RAISE, for the CLI; with ``can_queue`` a send Probe did
    # not answer is queued (`Client.write`) and None returned (outbox T9.13). The SDK's training-side verbs
    # (`probe.source`, `Run.use_dataset`, `Run.log_dataset`, ...) live in
    # `probe.sdk.catalog`, which warns once and never raises into a job.

    def create_source(self, body: dict, *, can_queue: bool = False) -> dict | None:
        """``POST /v1/sources``: register an external source (a Hub dataset, a
        bucket, a URL, a base model) or get the one already registered for the
        same canonical uri and revision. ``{id, ref, canonical_key, provider,
        kind, revision, created}``."""
        if can_queue:
            return self.write("POST", SOURCES, body)
        return self.transport.post(SOURCES, body)

    def create_environment(self, body: dict) -> dict:
        """``POST /v1/environments``: register an RL environment version, or get the one registered under
        the same name@version. ``{id, ref, name, version, provider, tasks, created}``."""
        return self.transport.post(ENVIRONMENTS, body)

    def list_environments(self, **params: Any) -> dict:
        """``GET /v1/catalog/environments`` (``q``, ``tag``, ``cursor``, ``limit``): one row per name, its newest
        version, task counts and runs using it."""
        return self.transport.get(CATALOG_ENVIRONMENTS, params=_present(params))

    def get_environment(self, name: str, version: str | None = None) -> dict:
        """``GET /v1/catalog/environments/{name}``: the version asked for (else the newest), every version, the
        README and the runs that used it."""
        return self.transport.get(CATALOG_ENVIRONMENT.format(name=name.strip()), params=_present({"version": version}))

    def create_eval(self, body: dict, *, can_queue: bool = False) -> dict | None:
        """``POST /v1/evals``: register an eval version, or get the one registered under the same name@version
        (409 when its harness, prompt hash or dataset differ). ``{id, ref, name, version, harness, created}``."""
        if can_queue:
            return self.write("POST", EVALS, body)
        return self.transport.post(EVALS, body)

    def list_evals(self, **params: Any) -> dict:
        """``GET /v1/catalog/evals`` (``q``, ``tag``, ``cursor``, ``limit``): one row per name, its newest version
        and the runs using it."""
        return self.transport.get(CATALOG_EVALS, params=_present(params))

    def get_eval(self, name: str, version: str | None = None) -> dict:
        """``GET /v1/catalog/evals/{name}``: the version asked for (else the newest), every version, the README and
        the runs that used it with the scores that count for their version."""
        return self.transport.get(CATALOG_EVAL.format(name=name.strip()), params=_present({"version": version}))

    def get_source(self, ref: str) -> dict:
        """``GET /v1/sources/{ref}``: one source with its use counts."""
        return self.transport.get(SOURCE.format(source_ref=catalog_path_ref(ref)))

    def list_sources(self, **params: Any) -> dict:
        """``GET /v1/catalog/sources`` (``q``, ``provider``, ``kind``, ``cursor``, ``limit``)."""
        return self.transport.get(CATALOG_SOURCES, params=_present(params))

    def use_in_run(self, run_id: str, body: dict, *, can_queue: bool = False) -> dict | None:
        """``POST /v1/runs/{run}/uses``: what a run used, with its roles --
        ``{target, roles, share?}`` -- or a training mixture that replaces the
        run's train shares in one transaction, ``{mixture: [{target, share}],
        role}`` (V12)."""
        if can_queue:
            return self.write("POST", RUN_USES.format(run_ref=run_id), body)
        return self.transport.post(RUN_USES.format(run_ref=run_id), body)

    def put_manifest(self, digest: str, gz: bytes) -> None:
        """``PUT /v1/catalog/manifests/{sha256}``: a folder dataset's manifest,
        gzip JSON, keyed by its identity hash (idempotent: 204 either way)."""
        self.transport.request(
            "PUT",
            CATALOG_MANIFEST.format(content_hash=digest),
            content=gz,
            content_headers={"Content-Type": "application/json", "Content-Encoding": "gzip"},
            idempotent=True,
        )

    def host_dataset_uploads(self, name: str, manifest_hash: str) -> dict:
        """``POST /v1/catalog/datasets/uploads`` (C8): which of a manifest's
        files Probe already hosts (``have``) and an upload for each of the rest
        (``uploads: [{content_hash, artifact_id, size_bytes, url + headers +
        confirm | multipart}]``), at most 1,000 per call: ``deferred`` counts the
        ones still to send after these (`catalog.host` asks again). Safe to
        retry: asking again re-answers the same rows and resumes the same
        multipart uploads."""
        return self.transport.post(
            CATALOG_DATASETS_UPLOADS, {"name": name, "manifest_hash": manifest_hash}, idempotent=True
        )

    def confirm_hosted_blob(self, artifact_id: str, *, shared: bool = False) -> dict:
        """Confirm one hosted blob PUT through the existing confirm doors: the
        Shared folder's own when the upload names it, else the generic one
        (both delegate to the same core)."""
        if shared:
            return self.transport.post(SHARED_FILE_CONFIRM.format(artifact_id=artifact_id), None)
        return self.transport.post(ARTIFACT_CONFIRM.format(artifact_id=artifact_id), None)

    def register_dataset(self, body: dict, *, can_queue: bool = False) -> dict | None:
        """``POST /v1/catalog/datasets``: the next version of a team dataset,
        from a run's file, a reference or hosted bytes, in one request (Q9)."""
        if can_queue:
            return self.write("POST", CATALOG_DATASETS, body)
        return self.transport.post(CATALOG_DATASETS, body)

    def dataset(self, ref: str) -> dict:
        """``GET /v1/catalog/datasets/{ref}``: one dataset and every version."""
        return self.transport.get(CATALOG_DATASET.format(dataset_ref=catalog_path_ref(ref)))

    def list_datasets(self, **params: Any) -> dict:
        """``GET /v1/catalog/datasets`` (``q``, ``project``, ``registered``, ``cursor``, ``limit``)."""
        return self.transport.get(CATALOG_DATASETS, params=_present(params))

    def dataset_files(self, ref: str, *, cursor: str | None = None) -> dict:
        """``GET /v1/catalog/datasets/{ref}/files``: one version's files
        (``{relpath, artifact_id | null, size_bytes, rows, content_hash,
        fingerprint, preview_artifact_id, download: {artifact_id, version} |
        null}``). Bytes come by ``artifact_id`` through
        :meth:`presign_download_batch`, else by ``download`` through
        :meth:`presign_version_download` (an older version of a one-file team
        dataset); a file with neither is kept outside Probe."""
        return self.transport.get(
            CATALOG_DATASET_FILES.format(dataset_ref=catalog_path_ref(ref)), params=_present({"cursor": cursor})
        )

    def list_checkpoints(self, **params: Any) -> dict:
        """``GET /v1/catalog/checkpoints`` (``project``, ``experiment``, ``run``,
        ``best``, ``stored``, ``cursor``, ``limit``): every checkpoint team-wide."""
        return self.transport.get(CATALOG_CHECKPOINTS, params=_present(params))

    def get_catalog_checkpoint(self, ref: str) -> dict:
        """``GET /v1/catalog/checkpoints/{ref}``: one checkpoint by ``checkpoint:<id>`` or
        ``checkpoint:<run>@best|latest|step<N>`` (its ``id``, ``step``, run and saves)."""
        return self.transport.get(CATALOG_CHECKPOINT.format(checkpoint_ref=catalog_path_ref(ref)))

    def provenance(self, ref: str, direction: str = "upstream", depth: int = 4) -> dict:
        """``GET /v1/provenance``: the bounded graph up to the sources, or down
        to everything that used ``ref``."""
        return self.transport.get(
            PROVENANCE, params={"ref": ref, "direction": str(direction), "depth": int(depth)}
        )

    def provenance_steps(self, ref: str) -> dict:
        """``GET /v1/provenance?format=steps``: the methods view, source first."""
        return self.transport.get(PROVENANCE, params={"ref": ref, "format": "steps"})

    # -- artifact versions (an artifact's content history) ------------------
    def list_artifact_versions(self, artifact_id: str) -> list[dict]:
        """The artifact's version chain, newest first.

        An artifact is a named thing in a container; this is the chain of immutable,
        content-addressed versions behind that name. Immutability lives on the version,
        never the artifact, so renames and moves do not break a pin."""
        return self.transport.get(ARTIFACT_VERSIONS.format(artifact_id=artifact_id))

    def create_artifact_version(
        self,
        artifact_id: str,
        *,
        from_artifact_id: str | None = None,
        uri: str | None = None,
        content_hash: str | None = None,
        size_bytes: int | None = None,
        content_type: str | None = None,
        label: str | None = None,
        meta: dict | None = None,
        can_queue: bool = False,
    ) -> dict | None:
        """Append the next version. Exactly one source: promote an existing artifact
        (``from_artifact_id``, zero-copy -- pins its hash + uri + size, the R2 object is
        shared, never re-uploaded) or name a pointer directly (``uri``).

        Re-sending content identical to the artifact's current live content is a no-op
        that returns the existing version, so this is safe to retry. ``can_queue``: as the catalog
        calls' (outbox T9.13)."""
        uri = get_stated_uri(uri)  # a blank uri names no object: not a source
        if bool(from_artifact_id) == bool(uri):
            raise ValueError("create_artifact_version needs exactly one of from_artifact_id or uri")
        model = ArtifactVersionCreate(
            from_artifact_id=from_artifact_id,
            uri=uri,
            content_hash=content_hash,
            size_bytes=size_bytes,
            content_type=content_type,
            label=label,
            meta=meta,
        )
        if can_queue:
            return self.write(
                "POST", ARTIFACT_VERSIONS.format(artifact_id=artifact_id), model.model_dump(mode="json", exclude_none=True))
        return self.transport.post(
            ARTIFACT_VERSIONS.format(artifact_id=artifact_id),
            model.model_dump(mode="json", exclude_none=True),
        )

    def presign_version_download(self, artifact_id: str, version: int) -> str:
        """Presigned GET for one version's bytes -- the pin-resolution path.

        The one home for this route literal, mirroring :meth:`presign_download`, so the
        parity guard sees a single reachable call site. A force-deleted version raises
        410 WITH its deletion metadata, so a manifest can tell "deliberately destroyed"
        apart from "never existed"."""
        return self.transport.post(
            ARTIFACT_VERSION_DOWNLOAD.format(artifact_id=artifact_id, version=version), None
        )["download_url"]

    def download_artifact_version(self, artifact_id: str, version: int) -> bytes:
        """Fetch one version's bytes into memory. Use
        :meth:`download_artifact_version_to` for anything large -- this holds the whole
        blob at once."""
        return self.transport.get_url(self.presign_version_download(artifact_id, version))

    def download_artifact_version_to(self, artifact_id: str, version: int, dest: str) -> dict:
        """Stream one version's bytes to ``dest``, hashing as they land. Same partial-file
        guarantee as :meth:`download_artifact_to`: a mid-stream failure removes the file
        rather than leaving a truncated blob that looks like the artifact."""
        url = self.presign_version_download(artifact_id, version)
        ok = False
        try:
            size, digest = self.transport.download_to(url, dest)
            ok = True
        finally:
            if not ok:
                Path(dest).unlink(missing_ok=True)
        return {
            "artifact_id": artifact_id,
            "version": version,
            "dest": str(dest),
            "size_bytes": size,
            "sha256": digest,
        }

    def artifact_pin_impact(self, artifact_id: str) -> dict:
        """Which projects -- and which experiments within them -- pin this artifact's
        versions. What a delete confirmation should show a human before destroying
        something reproducible: not a count, but the work that would break."""
        return self.transport.get(ARTIFACT_PIN_IMPACT.format(artifact_id=artifact_id))

    def delete_artifact(self, artifact_id: str) -> None:
        """Delete an artifact row."""
        self.transport.delete(ARTIFACT.format(artifact_id=artifact_id))

    def gc_uploads(self, older_than: str) -> dict:
        """Sweep abandoned (never-confirmed) artifact uploads older than
        ``older_than``. Only ever touches pending rows; confirmed artifacts are
        untouched."""
        model = UploadGcRequest(older_than=older_than)
        return self.transport.post(ARTIFACTS_UPLOADS_GC, model.model_dump(mode="json"))

    def list_dataset_runs(
        self, dataset_ref: str, *, cursor: str | None = None, query: str | None = None,
        workspace_id: str | None = None, limit: int | None = None,
    ) -> dict:
        """``GET /v1/catalog/datasets/{ref}/runs``: the runs that read or wrote a dataset, a page at a time."""
        filters = {
            key: value
            for key, value in {"cursor": cursor, "q": query, "workspace_id": workspace_id, "limit": limit}.items()
            if value is not None
        }
        return self.transport.get(CATALOG_DATASET_RUNS.format(dataset_ref=dataset_ref), params=filters or None)

    def get_catalog_usage(self) -> dict:
        """``GET /v1/catalog/usage``: how much data the team keeps on Probe's storage."""
        return self.transport.get(CATALOG_USAGE)


class CatalogResource(Resource):
    """`client.catalog`: typed source and artifact-version reads. Datasets, checkpoints and
    provenance stay dicts: their routes declare no response model."""

    __slots__ = ()

    def get_source(self, ref: str) -> SourceOut:
        """`Client.get_source` as a `SourceOut`."""
        return self._to_model(SourceOut, self._client.get_source(ref))

    def list_sources(self, **params: Any) -> SourceListOut:
        """`Client.list_sources` as a `SourceListOut`."""
        return self._to_model(SourceListOut, self._client.list_sources(**params))

    def list_artifact_versions(self, artifact_id: str) -> list[ArtifactVersionOut]:
        """`Client.list_artifact_versions` as `ArtifactVersionOut`s."""
        return self._to_models(ArtifactVersionOut, self._client.list_artifact_versions(artifact_id))

    def get_usage(self) -> UsageOut:
        """`Client.get_catalog_usage` as a `UsageOut`."""
        return self._to_model(UsageOut, self._client.get_catalog_usage())

    def get_pin_impact(self, artifact_id: str) -> ArtifactPinImpact:
        """`Client.artifact_pin_impact` as an `ArtifactPinImpact`."""
        return self._to_model(ArtifactPinImpact, self._client.artifact_pin_impact(artifact_id))

from probe.sdk.client.ids import _present, catalog_path_ref  # noqa: E402 -- pieces need each other; the front door loads this one first
