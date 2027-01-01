"""Translate local Compose build contexts and task service settings for ACK."""

import os
import re
from dataclasses import dataclass
from pathlib import PurePosixPath

import yaml

from . import COMPOSE_FILES, _read


@dataclass(frozen=True)
class Main:
    workdir: str | None
    environment: dict[str, str]
    contexts: tuple[str, ...]


def definition(directory):
    files = [directory / f for f in COMPOSE_FILES if (directory / f).exists()]
    if len(files) != 1 or directory.is_symlink() or (directory / "Dockerfile").is_symlink():
        return None
    return _read(files[0], yaml.safe_load)


def variables(values):
    if not isinstance(values, dict):
        return None
    result = {}
    for key, value in values.items():
        if (not isinstance(key, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key)
                or key.lower() in {"http_proxy", "https_proxy", "all_proxy", "no_proxy"}
                or not isinstance(value, str) or "\x00" in value):
            return None
        if "$" in value:
            default = re.fullmatch(r"\$\{" + key + r":-([a-zA-Z0-9_.-]+)\}", value)
            if not default:
                return None
            value = default[1]
        result[key] = value
    return result


def main_settings(main):
    if not isinstance(main, dict) or not main or set(main) - {
            "build", "command", "working_dir", "environment", "image", "security_opt"}:
        return None
    if main.get("command", ["sleep", "infinity"]) not in (["sleep", "infinity"], "sleep infinity"):
        return None
    if main.get("security_opt", []) not in ([], ["no-new-privileges:true"]):
        return None
    workdir = main.get("working_dir")
    if workdir is not None and (not isinstance(workdir, str) or not workdir.startswith("/") or "\x00" in workdir
                                or "$" in workdir or ".." in PurePosixPath(workdir).parts):
        return None
    env = variables(main.get("environment", {}))
    if env is None:
        return None
    build = main.get("build", {})
    if build in (".", "./", "${CONTEXT_DIR}"):
        build = {}
    if not isinstance(build, dict) or set(build) - {
            "context", "dockerfile", "additional_contexts", "tags", "network", "args"}:
        return None
    if (build.get("context", ".") not in (".", "./", "${CONTEXT_DIR}") or
            build.get("dockerfile", "Dockerfile") not in ("Dockerfile", "./Dockerfile") or
            build.get("network", "default") not in ("default", "${DECIWORLD_BUILD_NETWORK:-default}")):
        return None
    if "image" in main and ("build" not in main or not re.fullmatch(
            r"\$\{MAIN_IMAGE_NAME\}(?::[a-zA-Z0-9._-]+)?", main["image"])):
        return None
    if build.get("tags", []) not in ([], ["${MAIN_IMAGE_NAME}:latest"]):
        return None
    for k, v in build.get("args", {}).items():
        if k == "PIP_INDEX_URL" and v == "${PIP_INDEX_URL:-https://pypi.org/simple}":
            continue
        if k.lower() not in ("http_proxy", "https_proxy", "no_proxy") or v != "${" + k + ":-}":
            return None
    contexts = build.get("additional_contexts", {})
    if not isinstance(contexts, dict) or len(contexts) > 8:
        return None
    for k, v in contexts.items():
        if (not re.fullmatch("[a-z][a-z0-9_-]{0,80}", k) or k.startswith("cf-")
                or v not in (".", "./", "${CONTEXT_DIR}")):
            return None
    return Main(workdir, env, tuple(sorted(contexts)))


def single(directory):
    try:
        doc = definition(directory)
        if (not isinstance(doc, dict) or set(doc) - {"services", "networks"}
                or set(doc["services"]) != {"main"} or not (directory / "Dockerfile").is_file()
                or not local_defaults(doc.get("networks", {}))):
            return None
        return main_settings(doc["services"]["main"])
    except (AttributeError, KeyError, TypeError, ValueError, OSError, yaml.YAMLError, RecursionError):
        return None


def local_defaults(networks):
    if networks in ({}, {"default": {}}):
        return True
    # An unset override resolves to Compose's own private default network.
    # Do not translate an explicitly selected network, even if it is local.
    return (networks == {"default": {
        "name": "${INVERSE_DOCKER_NETWORK:-${COMPOSE_PROJECT_NAME}_default}",
        "external": "${INVERSE_DOCKER_NETWORK_EXTERNAL:-false}",
    }} and not any(os.environ.get(k) for k in ("INVERSE_DOCKER_NETWORK", "INVERSE_DOCKER_NETWORK_EXTERNAL")))


def apply_main(container, settings):
    if settings.workdir:
        container["workingDir"] = settings.workdir
    if settings.environment:
        container.setdefault("env", []).extend(
            {"name": k, "value": v} for k, v in settings.environment.items())
