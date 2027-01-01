"""Recognize a bounded two-service Harbor instrument deployment."""

import json
import re
from dataclasses import dataclass
from pathlib import Path

import yaml


COMPOSE_FILES = ("docker-compose.yaml", "docker-compose.yml", "compose.yaml", "compose.yml")


@dataclass(frozen=True)
class Instrument:
    name: str
    context: Path
    port: int
    health: str
    command: list[str]
    environment: dict[str, str]
    state: str
    export: str
    source: str
    collect: str
    cpu: float
    memory: int
    interval: int
    timeout: int
    retries: int
    extra_sources: tuple[str, ...] = ()

    def provides(self, path):
        return bool(path) and (path == self.source or path in self.extra_sources)

    def stage(self, data):
        if not self.export:
            return False
        # Harbor collects main artifacts before sidecar hooks. Read the final
        # snapshot from its producer after the hook, at the original path.
        artifacts = data["artifacts"]
        index = artifacts.index(self.source)
        artifacts[index] = {"source": self.source, "service": self.name}
        return True


def _read(path, loader):
    if path.is_symlink() or path.stat().st_size > 32768:
        raise ValueError("Invalid instrument definition")
    return loader(path.read_text())


def _seconds(value):
    if not isinstance(value, str) or not re.fullmatch(r"[1-9][0-9]?s", value):
        raise ValueError("Unsupported probe interval")
    return int(value[:-1])


def _parse(directory, task, *, staged=False):
    if (task.steps or task.verifier.environment_mode != "separate"
            or task.environment.network_mode != "public" or task.environment.docker_image
            or not task.environment.healthcheck or len(task.verifier.collect) != 1
            or not (directory / "Dockerfile").is_file() or directory.is_symlink()
            or any((directory / f).exists() for f in COMPOSE_FILES[1:])):
        return None
    provision = _read(directory / "instrument-provision.json", json.loads)
    if provision["version"] != 1 or len(provision["services"]) != 1:
        return None
    name, info = next(iter(provision["services"].items()))
    if (not re.fullmatch(r"[a-z][a-z0-9-]{0,40}", name)
            or name in {"main", "task", "model-bridge", "localhost"}):
        return None
    endpoint = re.fullmatch(r"http://" + name + r":([1-9][0-9]{3,4})", info["endpoint"])
    if not endpoint or not 1024 <= int(endpoint[1]) <= 65535 or info["health"] != "/health":
        return None
    port = int(endpoint[1])
    state, export = f"/{name}/state", f"/{name}/export"
    source = provision["collect"]["source"]
    hook = task.verifier.collect[0]
    artifacts = [a.source if staged and getattr(a, "service", None) == name
                 and a.source == source and not a.destination and not a.exclude else a
                 for a in task.artifacts]
    if (not re.fullmatch(export + r"/[a-zA-Z0-9_-]+\.json", source)
            or hook.service != name or hook.user not in ("root", "0", 0, None)
            or provision["collect"]["service"] != name or hook.command != provision["collect"]["command"]
            or not hook.command.endswith(" --export " + source)
            or not all(isinstance(a, str) for a in artifacts) or artifacts.count(source) != 1):
        return None
    doc = _read(directory / "docker-compose.yaml", yaml.safe_load)
    if set(doc) != {"services", "networks", "volumes"} or set(doc["services"]) != {"main", name}:
        return None
    main, side = doc["services"]["main"], doc["services"][name]
    network = name + "_net"
    if (doc["networks"] != {"default": {}, network: {"internal": True}}
            or doc["volumes"] != {name + "_state": {}, name + "_export": {}}
            or info["state_volume"] != name + "_state"):
        return None
    cpu, memory = info["cpus"], info["memory_mb"]
    if (type(cpu) is not int or type(memory) is not int or not 0 < cpu < task.environment.cpus
            or not 0 < memory < task.environment.memory_mb or memory % 1024
            or task.environment.memory_mb % 1024):
        return None
    security = ["no-new-privileges:true"]
    if main != dict(build={"context": ".", "dockerfile": "Dockerfile"}, working_dir="/app",
                    command=["sleep", "infinity"], cpus=task.environment.cpus - cpu,
                    mem_limit=f"{(task.environment.memory_mb - memory) // 1024}g",
                    depends_on={name: {"condition": "service_healthy"}}, networks=["default", network],
                    volumes=[f"{name}_export:{export}:ro"], security_opt=security):
        return None
    context = directory / "instruments" / name
    if (context.resolve() != directory.resolve() / "instruments" / name
            or not (context / "Dockerfile").is_file() or (context / "Dockerfile").is_symlink()):
        return None
    probe, env = side["healthcheck"], side["environment"]
    cmd = side["command"]
    if (not isinstance(cmd, list) or not cmd or not all(isinstance(s, str) and s and "$" not in s for s in cmd)
            or not isinstance(env, dict) or not all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", k)
                                                   and isinstance(v, str) and "$" not in v for k, v in env.items())
            or set(probe) != {"test", "interval", "timeout", "retries"}
            or probe["test"] != ["CMD", "python", "-c",
                f"import urllib.request; urllib.request.urlopen('http://127.0.0.1:{port}/health', timeout=2).read()"]
            or type(probe["retries"]) is not int or not 1 <= probe["retries"] <= 60):
        return None
    if side != dict(build={"context": "instruments/" + name, "dockerfile": "Dockerfile"},
                    command=cmd, cpus=cpu, mem_limit=f"{memory // 1024}g", environment=env,
                    expose=[str(port)], volumes=[f"{name}_state:{state}", f"{name}_export:{export}"],
                    networks=[network], security_opt=security, healthcheck=probe):
        return None
    return Instrument(name, context, port, info["health"], cmd, env, state, export, source,
                      hook.command, cpu, memory, _seconds(probe["interval"]), _seconds(probe["timeout"]),
                      probe["retries"])


def instrument(directory, task, *, staged=False):
    if not (directory / "instrument-provision.json").is_file():
        return None
    try:
        return _parse(directory, task, staged=staged)
    except (KeyError, AttributeError, IndexError, TypeError, ValueError, OSError, yaml.YAMLError, RecursionError):
        return None
