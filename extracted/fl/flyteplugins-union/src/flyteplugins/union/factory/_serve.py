"""``factory.serve(name).using(app, **params)``: end a factory in a running app."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, Mapping

from flyteplugins.union.factory._granularity import DimensionType
from flyteplugins.union.factory._internal.handle import DNS_LABEL_RE, ArtifactHandle, Query
from flyteplugins.union.factory._internal.step import Step

if TYPE_CHECKING:
    from flyte.app import AppEnvironment

    from flyteplugins.union.factory._internal.graph import Build


class ServeSpec(Step):
    """The app a serve step deploys. Call ``.using(app, **params)`` to say which app and what it serves."""

    verb = "serve"

    def __init__(self, name: str, *, description: str) -> None:
        if not isinstance(name, str) or not DNS_LABEL_RE.match(name):
            raise ValueError(f"serve({name!r}): an app name is lowercase letters, digits and '-'")
        super().__init__([name])
        self.description = description

    def using(self, app: "AppEnvironment", **params: ArtifactHandle | Query) -> ArtifactHandle:
        """Bind the app and its parameters. Each parameter takes one artifact. Nothing is deployed.

        Returns the endpoint's handle. Pass it to ``Factory(...)`` to produce it; a build cannot read it.
        """
        (handle,) = self._bind(app, params)
        return handle

    def _check_input(self, param: str, value: Any) -> None:
        if not isinstance(value, Query) or value.is_list:
            raise TypeError(f"{self}: {param}= takes one artifact, a handle or handle.select(...); got {value!r}")

    def _make(
        self, target: Any, inputs: Dict[str, Any], dims: Mapping[str, DimensionType], unresolved: bool
    ) -> "Build":
        from flyte.app import AppEnvironment

        from flyteplugins.union.factory._internal.graph import AppBinding, Build, TaskRef

        if not isinstance(target, AppEnvironment):
            hint = "; to run a task, use factory.build(...).using(task)" if hasattr(target, "native_interface") else ""
            raise TypeError(f"{self}.using() takes a flyte.app.AppEnvironment; got {type(target).__name__}{hint}")
        if target.name != self.names[0]:
            raise ValueError(
                f"{self}.using() was given the app {target.name!r}; the name serve() takes is the app's name"
            )
        declared = [p.name for p in (target.parameters or [])]
        unknown = sorted(set(inputs) - set(declared))
        if unknown:
            raise ValueError(f"{self}: the app has no parameter {unknown[0]!r}; its parameters are {declared}")
        if not inputs:
            raise ValueError(f"{self}: bind at least one app parameter to an artifact")
        return Build(
            task=TaskRef(name=target.name),
            inputs=inputs,
            outputs=[target.name],
            app=AppBinding(name=target.name, env=target),
        )

    def _handle(self, name: str, dims: Mapping[str, DimensionType], build: "Build", unresolved: bool) -> ArtifactHandle:
        return ArtifactHandle(
            name=name,
            endpoint=True,
            partitions=dict(dims),
            description=self.description or (build.app.env.description if build.app and build.app.env else "") or "",
            producer=build,
            registry=unresolved,
        )


def serve(name: str, *, description: str = "") -> ServeSpec:
    """Name the app a factory ends in. Follow with ``.using(app, **params)``.

    ``name`` is the app's name. Each keyword binds one of the app's parameters to an artifact,
    the way ``build(...).using(task, **args)`` binds task arguments::

        chat = VLLMAppEnvironment(name="qwen3-chat", model_path=ArtifactValue("qwen3-approved"), ...)
        endpoint = factory.serve("qwen3-chat").using(chat, model_path=approved)
        qwen = factory.Factory("qwen3", endpoint)

    A materialization deploys the app with each parameter set to the artifact version it resolved,
    and leaves an app whose spec did not change alone. An endpoint is one app: materializing a range
    of partitions deploys the newest one. The app keeps whatever the definition says about its image,
    resources and scaling.
    """
    return ServeSpec(name, description=description)
