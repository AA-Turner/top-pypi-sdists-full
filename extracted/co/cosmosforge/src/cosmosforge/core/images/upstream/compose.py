"""Prepare literal Compose sources without changing the shared task snapshot."""

from time import monotonic
from uuid import uuid4

import yaml

from cosmosforge.core.environment.mirror_task import _mirror_values
from cosmosforge.core.images.upstream import acr, dockerfile


def prepare(path, original_task, staged_task, output, budget, aliases, *, default_main_build=True):
    try:
        document = yaml.safe_load(path.read_text())
    except (OSError, yaml.YAMLError):
        return None
    if not isinstance(document, dict) or document.get("include"):
        return None
    services = document.get("services")
    if not isinstance(services, dict):
        return None
    if default_main_build and "main" not in services:
        services = {"main": {}, **services}

    deadline = monotonic() + budget
    root = path.parent.resolve()
    original = root
    if original_task and staged_task and root.is_relative_to(staged_task.resolve()):
        original = original_task / root.relative_to(staged_task.resolve())
    registry = _mirror_values()[0]
    overrides = {}
    output.mkdir(parents=True, exist_ok=True)

    def remaining():
        return max(0, deadline - monotonic())

    pinned = {}

    def pin(local):
        if local in pinned:
            return pinned[local]
        from cosmosforge.core.images import builder
        alias = f"cf-runtime-upstream-{uuid4().hex}:v1"
        try:
            builder.run(["docker", "tag", local, alias], output / "compose-image-tag.log",
                        timeout=remaining())
        except (RuntimeError, builder.BuildTimeout):
            return None
        aliases.append(alias)
        pinned[local] = alias
        return alias

    for index, (name, service) in enumerate(services.items()):
        if not isinstance(service, dict) or service.get("extends"):
            continue
        platform = service.get("platform")
        if platform not in (None, "linux/amd64"):
            continue
        build = service.get("build")
        if build is None and name == "main" and default_main_build:
            build = {"context": "."}
        if isinstance(build, str):
            build = {"context": build}
        if isinstance(build, dict):
            _prepare_build(name, build, index, root, original, output, remaining, overrides, pin)
        elif isinstance(image := service.get("image"), str):
            # Compose owns the service image name and startup. Use a locally
            # cached alias so up does not try to pull that alias from Docker Hub.
            local = acr.fetch(image.removeprefix(registry + "/"), output, remaining(), preparation_budget=True)
            if local and (alias := pin(local)):
                overrides[name] = {"image": alias, "pull_policy": "never"}
    if not overrides:
        return None
    overlay = output / "upstream-compose.yaml"
    overlay.write_text(yaml.safe_dump({"services": overrides}))
    return overlay


def _prepare_build(name, build, index, root, original, output, remaining, overrides, pin):
    context = build.get("context", ".")
    filename = build.get("dockerfile", "Dockerfile")
    if isinstance(context, str) and (context == "${CONTEXT_DIR}" or context.startswith("${CONTEXT_DIR}/")):
        context = "." + context.removeprefix("${CONTEXT_DIR}")
    if (build.get("dockerfile_inline") or build.get("pull") or not isinstance(context, str)
            or not isinstance(filename, str) or "$" in context or "$" in filename):
        return
    source = (root / context / filename).resolve()
    if not source.is_relative_to(root):
        return
    preferred = dockerfile.prepare_file(original / source.relative_to(root), source,
                                        output / f"upstream-{index}.Dockerfile", output, remaining, pin=pin)
    if preferred:
        overrides[name] = {"build": {"dockerfile": str(preferred)}}
