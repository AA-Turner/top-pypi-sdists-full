"""Compiling a factory graph into a deployable Flyte task of type ``factory``.

The task is reconstructed at run time by the SDK's ``InternalTaskResolver`` from two
strings: the factory name and the graph. That matters because pip-installed plugin
code is not part of the user's code bundle; the task image carries the plugin and the
resolver rebuilds the task object from its arguments.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Union

import flyte
from flyte._internal.resolvers.internal import InternalTaskResolver
from flyte.extend import AsyncFunctionTaskTemplate, TaskPluginRegistry
from flyte.models import SerializationContext

from flyteplugins.union.factory._internal.graph import TIME_INPUT, TRIGGER_INPUT, Graph, partition_input

FACTORY_TASK_TYPE = "factory"
FACTORY_FUNCTION_NAME = "materialize"
FACTORY_IMAGE_ENV = "FLYTE_FACTORY_IMAGE"
FACTORY_WHEEL_ENV = "FLYTE_FACTORY_WHEEL"
_BUILDER = "flyteplugins.union.factory._internal.task.build_factory_task"


@dataclass(frozen=True)
class _FactoryPlugin:
    """Selects ``FactoryTaskTemplate`` through the task plugin registry and carries the graph."""

    graph_json: str


@dataclass(kw_only=True)
class FactoryTaskTemplate(AsyncFunctionTaskTemplate):
    plugin_config: _FactoryPlugin
    task_type: str = FACTORY_TASK_TYPE
    task_type_version: int = 1

    def custom_config(self, sctx: SerializationContext) -> Dict[str, Any]:
        # Lands in TaskTemplate.custom (a Struct): what the console renders as the definition graph.
        return json.loads(self.plugin_config.graph_json)


TaskPluginRegistry.register(_FactoryPlugin, FactoryTaskTemplate)


def factory_image() -> Any:
    """The image the factory task runs in. It must contain this plugin.

    ``FLYTE_FACTORY_IMAGE`` pins a prebuilt image. ``FLYTE_FACTORY_WHEEL`` builds a dev
    image from the default base plus local wheels, which is how devbox testing works
    before a release: one path, or several separated by ``os.pathsep`` (``:``), for example the
    flyteplugins-union wheel together with unreleased flyte and flyteidl2 wheels. The
    wheels are installed in one step so they resolve against each other, and the base
    image is built without its own flyte install so the wheel's version is the one in the
    image. Otherwise the released plugin is installed from PyPI on the default base image.
    """
    override = os.environ.get(FACTORY_IMAGE_ENV)
    if override:
        return override
    wheels = dev_wheels()
    if wheels:
        image = flyte.Image.from_debian_base(name="factory-dev", install_flyte=False)
        for whl in wheels:
            image = image.with_source_file(whl, dst="/opt/factory/")
        names = " ".join(f"/opt/factory/{w.name}" for w in wheels)
        # The local builder creates /opt/venv in its base layers; the remote builder does not
        # when flyte is not installed, so make sure it exists before installing into it.
        py = "{}.{}".format(*image.python_version)
        return image.with_commands(
            [
                f"[ -x /opt/venv/bin/python ] || uv venv /opt/venv --python {py}",
                f"uv pip install --python /opt/venv/bin/python --no-cache {names}",
            ]
        )
    return flyte.Image.from_debian_base(name="factory").with_pip_packages("flyteplugins-union")


def dev_wheels() -> list:
    """The local wheels named by ``FLYTE_FACTORY_WHEEL``, resolved; empty when unset.

    Several wheels are separated by ``os.pathsep`` (``:`` on POSIX, ``;`` on Windows), like PATH.
    """
    from pathlib import Path

    raw = os.environ.get(FACTORY_WHEEL_ENV, "")
    out = []
    for item in raw.split(os.pathsep):
        if not item.strip():
            continue
        whl = Path(item.strip()).expanduser().resolve()
        if not whl.exists():
            raise FileNotFoundError(f"{FACTORY_WHEEL_ENV}={whl} does not exist")
        out.append(whl)
    return out


def factory_task_name(name: str) -> str:
    return f"{name}.{FACTORY_FUNCTION_NAME}"


def graph_version(graph: Graph, image: Any) -> str:
    """Deterministic task version: the graph, the image recipe, and, for dev images, the wheel bytes."""
    h = hashlib.sha256()
    h.update(graph.to_json().encode())
    h.update(str(image).encode())
    for whl in dev_wheels():
        with open(whl, "rb") as f:
            h.update(f.read())
    override = os.environ.get(FACTORY_IMAGE_ENV)
    if override:
        h.update(override.encode())
    return "f" + h.hexdigest()[:15]


def build_factory_task(name: str, graph: str, **_: Any) -> Any:
    """Resolver entry point: rebuild the factory task from its name and base64 graph."""
    return compile_factory(Graph.from_b64(graph), name=name).tasks[factory_task_name(name)]


def compile_factory(graph: Graph, name: Optional[str] = None, image: Any = None) -> flyte.TaskEnvironment:
    """Create the TaskEnvironment holding the single ``materialize`` task for this graph."""
    from flyteplugins.union.factory._internal.driver import make_materialize

    name = name or graph.name
    img = image if image is not None else factory_image()
    env = flyte.TaskEnvironment(
        name=name,
        image=img,
        resources=flyte.Resources(cpu="1", memory="1Gi"),
        description=graph.description or f"Factory {name}: materializes {', '.join(graph.produces)}",
        plugin_config=_FactoryPlugin(graph_json=graph.to_json()),
    )
    resolver = InternalTaskResolver(task_builder=_BUILDER, name=name, graph=graph.to_b64())
    env.task(task_resolver=resolver, triggers=tuple(compile_triggers(graph)))(make_materialize(graph))
    return env


def compile_triggers(graph: Graph) -> List[flyte.Trigger]:
    """One ``flyte.Trigger`` per (``factory.on``, target) on the factory task.

    A source event binds the new version's partition values to the ``at_<dim>`` inputs; a schedule
    binds its fire time to ``at``. ``trigger`` names the trigger, so the driver can find its lag and
    the run can say what started it.
    """
    from flyteplugins.union.factory._internal.partitions import k8s_label

    out = []
    for t in graph.triggers:
        for target in t.targets:
            inputs: Dict[str, Any] = {"target": target, TRIGGER_INPUT: t.name}
            if t.kind == "source":
                automation: Union[flyte.OnArtifact, flyte.Cron, flyte.FixedRate] = flyte.OnArtifact(
                    t.source, partitions=dict(t.filter) or None
                )
                for d in graph.nodes[t.source].partitions:
                    inputs[partition_input(d)] = flyte.TriggeredPartition(d)
            elif t.kind == "cron":
                automation = flyte.Cron(t.cron, timezone=t.timezone)
                inputs[TIME_INPUT] = flyte.TriggerTime
            else:
                automation = flyte.FixedRate(t.interval_minutes)
                inputs[TIME_INPUT] = flyte.TriggerTime
            out.append(
                flyte.Trigger(
                    name=t.compiled_name(target),
                    automation=automation,
                    description=f"{t.event_label}: materialize {target}",
                    inputs=inputs,
                    labels={
                        "factory": k8s_label(graph.name),
                        "target": k8s_label(target),
                        "trigger": k8s_label(t.name),
                    },
                )
            )
    return out


def graph_from_task_details(details: Any) -> Graph:
    """Read the graph a deployed factory task carries in ``TaskTemplate.custom``."""
    from google.protobuf.json_format import MessageToDict

    tmpl = details.pb2.spec.task_template
    if tmpl.type != FACTORY_TASK_TYPE:
        raise ValueError(f"{details.name} is a {tmpl.type!r} task, not a factory")
    return Graph.from_dict(MessageToDict(tmpl.custom))
