"""Server-owned Harbor agent configuration for rollout and rubric checks."""

import os
from pathlib import Path

import toml
import yaml

from cosmosforge.core.environment.mirror_task import _mirror_values
from cosmosforge.core.environment.download_proxy import proxy_env
from cosmosforge.core.providers.qwen import QWEN_MODEL, QWEN_UPSTREAM_MODEL, QWEN_CLAUDE_ENV


_HOST_CODEX = Path("/usr/lib/node_modules/@openai/codex/node_modules/"
                   "@openai/codex-linux-x64/vendor/x86_64-unknown-linux-musl/bin/codex")
_HOST_CA_BUNDLE = Path("/etc/ssl/certs/ca-certificates.crt")
_KIMI_MODEL = "kimi-k3.1-pro"


def _setting_path(env_name: str, repository_path: str, package_name: str) -> Path:
    if value := os.environ.get(env_name):
        return Path(value)
    project = Path(__file__).resolve().parents[4] / repository_path
    if project.is_file():
        return project
    return Path(__file__).resolve().parents[2] / "data" / package_name


def write_overlay(directory, name, document):
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{name}-compose.yaml"
    path.write_text(yaml.safe_dump(document))
    return str(path.resolve())


def readonly_bind(source, target):
    return {"type": "bind", "source": str(source.resolve()), "target": target, "read_only": True}


def docker_overlays(jobs_dir: Path, *, binary: bool = True) -> list[str]:
    overlays = [str(_docker_overlay())]
    if env := proxy_env():
        document = {"services": {"main": {"environment": env}}}
        overlays.append(write_overlay(jobs_dir, "download-proxy", document))
    if network := os.environ.get("COSMOSFORGE_ATTEMPT_NETWORK"):
        document = {"networks": {"default": {"name": network, "external": True, "driver_opts": None}}}
        overlays.append(write_overlay(jobs_dir, "attempt-network", document))
    if binary:
        _mount_binary(jobs_dir, overlays, "codex", _HOST_CODEX)
    return overlays


def _mount_binary(directory, overlays, name, default):
    setting = f"COSMOSFORGE_{name.upper()}_BINARY"
    binary = Path(os.environ.get(setting, str(default)))
    if name == "claude":
        binary = binary.resolve()
    if not binary.is_file() or not os.access(binary, os.X_OK):
        if setting in os.environ:
            label = "Claude Code" if name == "claude" else "Codex"
            raise FileNotFoundError(f"{label} binary not found or executable: {binary}")
        return
    directory.mkdir(parents=True, exist_ok=True)
    volumes = [readonly_bind(binary, f"/usr/local/bin/{name}")]
    service = {"volumes": volumes}
    if name == "codex":
        ripgrep = binary.parent.parent / "codex-path" / "rg"
        if ripgrep.is_file() and os.access(ripgrep, os.X_OK):
            volumes.append(readonly_bind(ripgrep, "/usr/local/bin/rg"))
        service["environment"] = {}
    bundle = Path(os.environ.get("COSMOSFORGE_CA_BUNDLE", str(_HOST_CA_BUNDLE)))
    if bundle.is_file():
        volumes.append(readonly_bind(bundle, str(_HOST_CA_BUNDLE)))
        if name == "codex":
            service["environment"]["SSL_CERT_FILE"] = str(_HOST_CA_BUNDLE)
    elif name == "codex" and "COSMOSFORGE_CA_BUNDLE" in os.environ:
        raise FileNotFoundError(f"CA bundle not found: {bundle}")
    overlays.append(write_overlay(directory, f"{name}-binary", {"services": {"main": service}}))


def _docker_overlay() -> Path:
    path = Path(os.environ.get("COSMOSFORGE_DOCKER_COMPOSE_OVERLAY",
                               Path(__file__).parent / "docker-mtu.yaml"))
    if not path.is_file():
        raise FileNotFoundError(f"Docker compose overlay not found: {path}")
    return path.resolve()


def _codex_config(jobs_dir: Path, model: str, proxy_url: str | None = None) -> Path:
    from cosmosforge.core.providers.deepseek import BACKUP, BACKUP_KEY, ROLLOUT, backup_base
    if model in {BACKUP, ROLLOUT}:
        config = {
            "model": model, "model_provider": "bingxing",
            "model_context_window": 1050000, "model_auto_compact_token_limit": 950000,
            "model_providers": {"bingxing": {
                "name": "Bingxing DeepSeek", "base_url": backup_base(),
                "env_key": BACKUP_KEY, "wire_api": "responses",
                "requires_openai_auth": False, "supports_websockets": False}},
        }
        jobs_dir.mkdir(parents=True, exist_ok=True)
        path = jobs_dir / "bingxing-deepseek.toml"
        path.write_text(toml.dumps(config))
        return path
    if model != _KIMI_MODEL:
        return _setting_path("COSMOSFORGE_CODEX_CONFIG", "codex-config/ds.toml", "ds.toml")
    if not proxy_url:
        raise ValueError("Kimi requires the Metto Responses bridge")
    template = _setting_path("COSMOSFORGE_KIMI_CODEX_CONFIG", "codex-config/kimi.toml",
                             "kimi.toml")
    config = toml.loads(template.read_text())
    config["model_providers"]["metto_kimi"]["base_url"] = proxy_url
    from cosmosforge.core.environment.metto_proxy import kimi_provider_settings
    config["model_providers"]["metto_kimi"]["env_key"] = kimi_provider_settings()[0]
    jobs_dir.mkdir(parents=True, exist_ok=True)
    path = jobs_dir / "kimi-codex.toml"
    path.write_text(toml.dumps(config))
    return path


def validate_harness(harness: str, model: str | None, *, route_resolved: bool = False) -> str:
    resolved = model or "deepseek-flash"
    if harness not in {"codex", "claude-code", "pi"}:
        raise ValueError("harness must be codex, claude-code, or pi")
    from cosmosforge.core.providers.deepseek import BACKUP, LEGACY_ROLLOUT, ROLLOUT, deployed_model
    if resolved == LEGACY_ROLLOUT:
        resolved = ROLLOUT
    if resolved == QWEN_UPSTREAM_MODEL:
        resolved = QWEN_MODEL
    if resolved not in {"deepseek-flash", _KIMI_MODEL, QWEN_MODEL, BACKUP, ROLLOUT}:
        raise ValueError("model must be deepseek-flash, DeepSeek-V4.1-Flash-1214-YC, kimi-k3.1-pro, or qwen4-35b")
    # A selected trial route must survive legacy alias pinning.
    if not route_resolved:
        resolved = deployed_model(resolved)
    if resolved == QWEN_MODEL and harness not in {"pi", "claude-code"}:
        raise ValueError("qwen4-35b requires --harness pi or claude-code")
    if harness == "claude-code" and resolved not in {_KIMI_MODEL, QWEN_MODEL, ROLLOUT, "deepseek-flash"}:
        raise ValueError("claude-code requires DeepSeek Flash, kimi-k3.1-pro, or qwen4-35b")
    return resolved


DEFAULT_ROLLOUT_HARNESS = "claude-code"


def resolve_rollout_model(harness: str, model: str | None) -> str:
    if harness == DEFAULT_ROLLOUT_HARNESS and not model:
        from cosmosforge.core.providers.deepseek import ROLLOUT
        model = ROLLOUT
    return validate_harness(harness, model)


def _claude_overlays(jobs_dir: Path) -> list[str]:
    overlays = docker_overlays(jobs_dir, binary=False)
    _mount_binary(jobs_dir, overlays, "claude", "/usr/bin/claude")
    return overlays


def _claude_env(proxy_url: str | None = None, *, model=_KIMI_MODEL, client_key=None) -> dict[str, str]:
    from cosmosforge.core.environment.metto_proxy import kimi_settings

    from cosmosforge.core.providers.deepseek import MESSAGES_MODELS

    if model == QWEN_MODEL or model in MESSAGES_MODELS:
        if not client_key:
            raise ValueError("Claude Code requires a managed bridge token")
        credential = client_key
    else:
        key_name, _, _ = kimi_settings()
        credential = "${" + key_name + "}"
    if not proxy_url:
        raise ValueError("Claude Code requires a managed Messages proxy")
    return claude_env(proxy_url, credential, model)


def claude_env(proxy_url, credential, model):
    # Harbor resolves templates at execution; never serialize the credential.
    env = {"ANTHROPIC_API_KEY": credential,
            "ANTHROPIC_AUTH_TOKEN": "", "CLAUDE_CODE_OAUTH_TOKEN": "",
            "CLAUDE_FORCE_OAUTH": "0", "CLAUDE_CODE_USE_BEDROCK": "0",
            "ANTHROPIC_BASE_URL": proxy_url}
    if model == QWEN_MODEL:
        env.update(QWEN_CLAUDE_ENV)
    return env


def review_settings(jobs_dir: Path, mirrors: bool = True,
                    model: str = "deepseek-flash", proxy_url: str | None = None,
                    harness: str = "codex") -> dict:
    agent = rollout_settings(jobs_dir, harness=harness, model=model, proxy_url=proxy_url,
                             route_resolved=True)
    environment_kwargs = {"extra_docker_compose": agent["overlays"],
                          "auto_mounting": True}
    if env := proxy_env():
        environment_kwargs["persistent_env"] = env
    elif mirrors:
        _, pypi, npm, _ = _mirror_values()
        environment_kwargs["persistent_env"] = {
            "PIP_INDEX_URL": pypi, "npm_config_registry": npm}
    return {"agent": harness, "model": agent["model"],
            "agent_kwargs": agent["kwargs"], "agent_env": agent.get("env", {}),
            "environment_kwargs": environment_kwargs}


def rollout_settings(jobs_dir: Path, harness: str = "codex",
                     model: str | None = None, proxy_url: str | None = None, *,
                     client_key: str | None = None, route_resolved: bool = False) -> dict:
    resolved_model = validate_harness(harness, model, route_resolved=route_resolved)
    if harness == "claude-code":
        return {"harness": harness, "model": resolved_model,
                "kwargs": {"reasoning_effort": "max"},
                "env": _claude_env(proxy_url, model=resolved_model, client_key=client_key),
                "overlays": _claude_overlays(jobs_dir)}
    if harness == "pi":
        from cosmosforge.core.agents.pi_settings import settings, overlays
        return {"harness": harness, "model": resolved_model,
                **settings(jobs_dir, resolved_model, proxy_url, client_key=client_key),
                "overlays": overlays(jobs_dir)}
    path = _codex_config(jobs_dir, resolved_model, proxy_url)
    if not path.is_file():
        raise FileNotFoundError(f"Codex config not found: {path}")
    return {"harness": harness, "model": resolved_model,
            "kwargs": {"config": str(path.resolve())},
            "overlays": docker_overlays(jobs_dir)}
