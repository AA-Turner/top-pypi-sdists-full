"""Translate supported Compose layouts once for routing, builds and execution."""

from dataclasses import dataclass
import json
import re

import yaml

from . import COMPOSE_FILES, Instrument, _seconds, instrument
from .compose import Main, definition, main_settings, single, variables


@dataclass(frozen=True)
class Layout:
    main: Main
    side: Instrument | None = None


def _http_service(directory, task, doc):
    offline = task.environment.network_mode == "no-network"
    if (task.steps or task.verifier.environment_mode != "separate"
            or task.environment.network_mode not in ("public", "no-network")
            or task.agent.network_mode not in (None, task.environment.network_mode)
            or set(doc) != {"services", "networks"} or len(doc["services"]) != 2
            or (directory / "instrument-provision.json").exists()
            or len(task.verifier.collect) > 1 or not (directory / "docker-compose.yaml").is_file()):
        return None
    services = doc["services"]
    main = dict(services["main"])
    name, = set(services) - {"main"}
    if not re.fullmatch("[a-z][a-z0-9-]{0,40}", name) or name in {"task", "model-bridge", "localhost"}:
        return None
    side = services[name]
    network, = side["networks"]
    networks = {network: {"internal": True}}
    if not offline:
        networks["default"] = {}
    declared = doc["networks"]
    # Harbor's no-network mode drops a Compose default bridge, while retaining
    # explicit internal networks. A different or external bridge is rejected.
    if offline and declared == {**networks, "default": {}}:
        networks = declared
    build = side["build"]
    if build in (name, "./" + name):
        build = {"context": name, "dockerfile": "Dockerfile"}
    if isinstance(build, dict):
        build = {**build, "dockerfile": build.get("dockerfile", "Dockerfile")}
        if build.get("context") == "./" + name:
            build["context"] = name
    attached = set(main.pop("networks"))
    if (network == "default" or declared != networks or network not in attached
            or attached - set(networks) or (not offline and attached != set(networks))
            or main.pop("depends_on") != {name: {"condition": "service_healthy"}}
            or set(side) - {"build", "healthcheck", "networks", "expose", "command", "environment"}
            or build != {"context": name, "dockerfile": "Dockerfile"}):
        return None
    settings = main_settings(main)
    if not settings:
        return None
    context = directory / name
    dockerfile = context / "Dockerfile"
    if (context.is_symlink() or dockerfile.is_symlink() or not dockerfile.is_file()
            or dockerfile.stat().st_size > 131072):
        return None
    source = dockerfile.read_text()
    if re.search(r"(?im)^\s*ENTRYPOINT\b", source):
        return None
    cmd = side.get("command")
    if cmd is None:
        commands = re.findall(r"(?im)^\s*CMD[ \t]+(\[.*\])[ \t]*$", source)
        cmd = json.loads(commands[-1])
    if not isinstance(cmd, list) or not cmd or not all(isinstance(s, str) and "$" not in s for s in cmd):
        return None
    env = variables(side.get("environment", {}))
    if env is None:
        return None
    port, = side["expose"]
    if not re.fullmatch(r"[1-9][0-9]{3,4}", str(port)) or not 1024 <= int(port) <= 65535 or int(port) == 18081:
        return None
    probe = side.get("healthcheck")
    if probe is None:
        pattern = (r"^HEALTHCHECK --interval=([0-9]+s) --timeout=([0-9]+s) --retries=([0-9]+) "
                   r"CMD (\[.*\])[ \t]*$")
        match = re.search(pattern, source, re.I | re.M)
        if not match:
            return None
        probe = dict(test=["CMD", *json.loads(match[4])], interval=match[1], timeout=match[2],
                     retries=int(match[3]))
    if set(probe) != {"test", "interval", "timeout", "retries"}:
        return None
    test = probe["test"]
    health_url = f"http://127.0.0.1:{port}/health"
    if (len(test) != 4 or test[:2] not in (["CMD", "python"], ["CMD", "python3"]) or test[2] != "-c"
            or not _probe_source(test[3], health_url)
            or type(probe["retries"]) is not int or not 1 <= probe["retries"] <= 60):
        return None
    refs = [a for a in task.artifacts if getattr(a, "service", None) not in (None, "main")]
    if any(a.service != name or a.exclude or not re.fullmatch(r"/[\w./-]+\.[\w-]+", a.source) for a in refs):
        return None
    hook = task.verifier.collect[0] if task.verifier.collect else None
    # Keep hooks on the service image's default account without raising privileges.
    if hook and (hook.service != name or hook.user is not None or not refs):
        return None
    if not task.environment.cpus or not task.environment.memory_mb or task.environment.memory_mb < 512:
        return None
    return Layout(settings, Instrument(
        name, context, int(port), "/health", cmd, env, "", "", refs[0].source if refs else "",
        hook.command if hook else "", min(1, task.environment.cpus / 2), min(1024, task.environment.memory_mb // 2),
        _seconds(probe["interval"]), _seconds(probe["timeout"]), probe["retries"],
        tuple(a.source for a in refs[1:])))


def _probe_source(source, url):
    """Recognize one HTTP request whose non-200 status fails the probe."""
    from ast import dump, parse

    if not isinstance(source, str) or len(source) > 1024:
        return False
    try:
        value = dump(parse(source))
    except (SyntaxError, ValueError):
        return False
    options = (
        ("import urllib.request", "urllib.request.urlopen"),
        ("from urllib.request import urlopen", "urlopen"),
    )
    return any(value == dump(parse(f"{imports}; {call}({url!r}, timeout=2){suffix}"))
               for imports, call in options for suffix in ("", ".read()", ".close()"))


def layout(directory, task, *, verifier=False, staged=False):
    env = task.verifier.environment if verifier else task.environment
    if (not env or env.docker_image or not (directory / "Dockerfile").is_file()
            or (directory / "Dockerfile").is_symlink()):
        return None
    main = single(directory)
    if main:
        if not verifier and (any(getattr(a, "service", None) not in (None, "main") for a in task.artifacts)
                             or any(h.service != "main" for h in task.verifier.collect)):
            return None
        return Layout(main)
    if verifier or not (directory / "docker-compose.yaml").is_file():
        return None
    side = instrument(directory, task, staged=staged)
    if side:
        if side.port == 18081:
            return None
        return Layout(Main("/app", {}, ()), side)
    try:
        return _http_service(directory, task, definition(directory))
    except (KeyError, AttributeError, TypeError, ValueError, OSError, IndexError, yaml.YAMLError, RecursionError):
        return None


def configured(directory):
    return any((directory / f).exists() for f in COMPOSE_FILES)
