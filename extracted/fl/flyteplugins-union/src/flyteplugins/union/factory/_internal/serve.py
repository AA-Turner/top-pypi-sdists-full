"""Serve steps: record an app at deploy, deploy it with resolved artifacts at materialize.

At deploy the factory builds the app's image and code bundle and serializes the app the way
``flyte.deploy`` would, except that each parameter bound to an artifact holds a placeholder path.
The serialized app is stored on the serve step in the graph.

A materialization swaps each placeholder for the path of the artifact version it resolved, records
the version as the app's input (the lineage link from artifact to app), and creates or updates the
app. The factory task does this itself: the app's image and code were fixed at deploy, so no user
code runs and no pod is started for it. An app whose spec did not change is left alone.
"""

from __future__ import annotations

import base64
import dataclasses
import hashlib
import json
import logging
import re
from typing import TYPE_CHECKING, Any, Dict, Iterable, List, Mapping, Optional, Tuple

from flyteplugins.union.factory._internal.graph import AppBinding, Graph, TaskRef

if TYPE_CHECKING:
    from flyte.app import AppEnvironment, Parameter
    from flyte.remote import App
    from flyteidl2.app import app_definition_pb2

logger = logging.getLogger("flyte.factory")

#: Parameters are serialized into the app's command by the SDK under this flag.
_PARAMETERS_FLAG = "--parameters"
#: The artifact attr the HuggingFace prefetch writes: model geometry and how the weights were sharded.
SERVING_ATTR = "flyte.io/serving"


def placeholder(factory: str, app: str, param: str) -> str:
    return f"factory://{factory}/{app}/{param}"


def _placeholder_pattern(placeholders: Iterable[str]) -> "re.Pattern[str]":
    """Matches any of ``placeholders`` as a whole name: ``.../model`` never matches inside
    ``.../model_draft``. Longest first, so the alternation cannot stop at a shorter one."""
    ordered = sorted(placeholders, key=str.__len__, reverse=True)
    alts = "|".join(re.escape(p) for p in ordered)
    return re.compile(f"(?:{alts})(?![A-Za-z0-9_])")


# -- deploy time ---------------------------------------------------------------------------------


def prepare_serve(graph: Graph, *, dryrun: bool) -> None:
    """Serialize every serve step's app with placeholders and store it on the step. Mutates ``graph``."""
    for i, e in enumerate(graph.edges):
        if e.app is None:
            continue
        env = e.app.env
        assert env is not None, "a serve step built at authoring time carries its AppEnvironment"
        placeholders: Dict[str, str] = {}
        overrides: List["Parameter"] = []
        for p in env.parameters or []:
            q = e.artifact_inputs.get(p.name)
            if q is None:
                overrides.append(p)
                continue
            ph = placeholder(graph.name, e.app.name, p.name)
            placeholders[p.name] = ph
            overrides.append(dataclasses.replace(p, value=_path_value(graph.nodes[q.handle.name].type, ph)))
        # A dry run deploys nothing, so it neither builds the app's image nor serializes the app.
        spec = (
            ""
            if dryrun
            else base64.b64encode(
                build_app_spec(env, overrides, project=graph.project, domain=graph.domain).SerializeToString(
                    deterministic=True
                )
            ).decode()
        )
        gpu, gpus = _gpus(env)
        binding = dataclasses.replace(
            e.app,
            project=graph.project,
            domain=graph.domain,
            spec=spec,
            placeholders=placeholders,
            engine=env.type or "",
            gpu=gpu,
            gpus=gpus,
            replicas="{}-{}".format(*env.scaling.get_replicas()),
        )
        # The step's "task version" is the app definition: a changed app is a changed step.
        version = hashlib.sha256(spec.encode()).hexdigest()[:16]
        task = TaskRef(name=e.task.name, project=graph.project, domain=graph.domain, version=version)
        graph.edges[i] = dataclasses.replace(e, app=binding, task=task)


def _path_value(t: Any, path: str) -> Any:
    from flyte.io import Dir, File

    return File(path=path) if isinstance(t, type) and issubclass(t, File) else Dir(path=path)


def _gpus(env: "AppEnvironment") -> Tuple[str, int]:
    """The app's accelerator as written (``"T4:1"``) and how many it gets; ``("", 0)`` for none."""
    gpu = env.resources.gpu if env.resources is not None else None
    if gpu is None:
        return "", 0
    if isinstance(gpu, int):
        return str(gpu), gpu
    if isinstance(gpu, str):
        return gpu, int(gpu.rsplit(":", 1)[1]) if ":" in gpu else 1
    return f"{gpu.device}:{gpu.quantity}", int(gpu.quantity)


def build_app_spec(
    env: "AppEnvironment", overrides: List["Parameter"], *, project: Optional[str], domain: Optional[str]
) -> "app_definition_pb2.App":
    """Serialize ``env`` as ``flyte.deploy`` would, building its image and uploading its code bundle."""
    import flyte
    from flyte._code_bundle import build_code_bundle
    from flyte._code_bundle._includes import collect_env_include_files
    from flyte._initialize import get_init_config
    from flyte.app._deploy import _deploy_app
    from flyte.models import SerializationContext
    from flyte.syncify import syncify

    cfg = get_init_config()
    image_cache = flyte.build_images(env)
    code_bundle = syncify(build_code_bundle)(  # type: ignore[misc]
        from_dir=cfg.root_dir,
        dryrun=False,
        copy_style="loaded_modules",
        additional_files=collect_env_include_files([env]),
    )
    h = hashlib.md5()
    h.update(code_bundle.computed_version.encode())
    h.update(json.dumps(dict(image_cache.image_lookup), sort_keys=True).encode())
    sc = SerializationContext(
        project=project,
        domain=domain,
        org=cfg.org,
        code_bundle=code_bundle,
        version=h.hexdigest(),
        image_cache=image_cache,
        root_dir=cfg.root_dir,
    )
    # flyte.deploy's own serialization, stopped before it creates the app.
    app = syncify(_deploy_app)(env, sc, parameter_overrides=overrides, dryrun=True).pb2  # type: ignore[misc]
    if app.spec.HasField("pod"):
        raise ValueError(f"serve {env.name}: apps with a pod template are not supported by factories yet")
    return app


# -- materialize time ----------------------------------------------------------------------------


def patched_app(
    binding: AppBinding, values: Mapping[str, str], artifact_ids: Mapping[str, Any]
) -> "app_definition_pb2.App":
    """The stored app with each placeholder replaced by an artifact's path and recorded as its input."""
    from flyte.app._parameter import SerializableParameterCollection
    from flyteidl2.app import app_definition_pb2

    if not binding.spec:
        raise ValueError(f"serve {binding.name}: the factory was deployed as a dry run; deploy it to serve")
    app = app_definition_pb2.App()
    app.ParseFromString(base64.b64decode(binding.spec))
    swap = {binding.placeholders[p]: v for p, v in values.items() if p in binding.placeholders}
    missing = sorted(set(binding.placeholders) - set(values))
    if missing:
        raise ValueError(f"serve {binding.name}: no artifact resolved for parameter(s) {missing}")
    pattern = _placeholder_pattern(binding.placeholders.values())

    def sub(s: str) -> str:
        return pattern.sub(lambda m: swap[m.group(0)], s)

    def sub_list(items: Any) -> None:
        for i, a in enumerate(items):
            if i > 0 and items[i - 1] == _PARAMETERS_FLAG:
                coll = SerializableParameterCollection.from_transport(a)
                for p in coll.parameters:
                    p.value = sub(p.value)
                items[i] = SerializableParameterCollection(parameters=coll.parameters).to_transport
            else:
                items[i] = sub(a)

    c = app.spec.container
    sub_list(c.args)
    sub_list(c.command)
    for env in c.env:
        env.value = sub(env.value)
    for item in app.spec.inputs.items:
        if item.name in artifact_ids:
            item.artifact_id.CopyFrom(artifact_ids[item.name])
        elif item.WhichOneof("value") == "string_value":
            item.string_value = sub(item.string_value)
    leftover = sorted(set(pattern.findall(str(app))))
    if leftover:
        raise ValueError(f"serve {binding.name}: placeholders left in the app spec: {leftover}")
    return app


def check_serving(binding: AppBinding, artifact: Any, param: str) -> Optional[str]:
    """Why ``artifact`` cannot be served by this app, or None.

    A model sharded at prefetch can only be loaded at the tensor-parallel degree it was sharded for,
    and only by the engine that wrote the shards. The prefetch records both in ``flyte.io/serving``.
    """
    raw = dict(artifact.pb2.spec.info.user_metadata).get(SERVING_ATTR)
    if not raw:
        return None
    try:
        sharding = (json.loads(raw) or {}).get("sharding") or {}
    except ValueError:
        return None
    tp = int(sharding.get("tp") or 1)
    engine = str(sharding.get("engine") or "")
    gpus = binding.gpus
    if tp > 1 and gpus and gpus != tp:
        return (
            f"{param}={artifact.name}@{artifact.version} is sharded for {tp} GPUs but the app asks for {gpus} "
            f"({binding.gpu}); shard for {gpus} or give the app {tp} GPUs"
        )
    if tp > 1 and engine and binding.engine and engine.lower() != binding.engine.lower():
        return f"{param}={artifact.name}@{artifact.version} is sharded for {engine}; the app runs {binding.engine}"
    return None


async def current(app: "app_definition_pb2.App") -> Optional["App"]:
    """The app as deployed now, or None when it does not exist yet."""
    from flyte.remote import App

    from flyteplugins.union.factory._internal.registry import _is_not_found

    ident = app.metadata.id
    try:
        return await App.get.aio(name=ident.name, project=ident.project, domain=ident.domain)
    except Exception as e:
        if not _is_not_found(e):
            raise
        return None


def served_versions(app: "App") -> Dict[str, Tuple[str, str]]:
    """parameter -> (artifact name, version) the deployed app serves, from its recorded inputs."""
    out: Dict[str, Tuple[str, str]] = {}
    for item in app.pb2.spec.inputs.items:
        if item.HasField("artifact_id") and item.artifact_id.version:
            out[item.name] = (item.artifact_id.key.name, item.artifact_id.version)
    return out


async def deploy(app: "app_definition_pb2.App", before: Optional["App"]) -> Tuple["App", bool]:
    """Create or update the app. Returns the app and whether this call changed it.

    ``App.create`` falls back to ``App.replace`` for an app that exists, and ``replace`` compares
    the specs and skips the update when they match; an unchanged revision means nothing changed.
    """
    from flyte.remote import App

    after = await App.create.aio(app)
    changed = before is None or after.revision != before.revision
    return after, changed
