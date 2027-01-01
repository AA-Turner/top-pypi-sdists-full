"""Model access from an isolated, operator-owned container in the agent Pod."""

import asyncio
import json
import os
from pathlib import Path

from cosmosforge.core.environment import metto_proxy
from cosmosforge.core.environment.harbor_settings import _codex_config, claude_env, validate_harness
from cosmosforge.core.k8s.scheduling.transport import KubernetesTransportError
from cosmosforge.core.k8s.isolation.model_egress import BRIDGE_HOST, BRIDGE_PORT, BRIDGE_UID
from cosmosforge.core.providers import qwen

BRIDGE_URL = f"http://{BRIDGE_HOST}:{BRIDGE_PORT}"
CLIENT_KEY = "cosmosforge-local"
USAGE_PATH = "/tmp/cf-model-usage.json"
from cosmosforge.core.providers.deepseek import BACKUP, BACKUP_KEY, ROLLOUT, backup_base, messages_settings

KEYS = {"deepseek-flash": "DEEPSEEK_API_KEY", BACKUP: BACKUP_KEY, ROLLOUT: BACKUP_KEY}


def model_settings(config, output, harness, model, *, route_resolved=False):
    model = validate_harness(harness, model, route_resolved=route_resolved)
    bridge = config.get("model_bridge")
    if not isinstance(bridge, dict) or not bridge.get("image"):
        raise ValueError("K8s requires an operator-owned model bridge image")
    if model == "kimi-k3.1-pro":
        metto_proxy.kimi_settings()
    elif model == qwen.QWEN_MODEL:
        qwen.qwen_settings()
    elif not os.environ.get(KEYS[model]):
        raise ValueError(f"{KEYS[model]} is required for {model}")
    if harness == "claude-code":
        kwargs = {"reasoning_effort": "max"}
        env = claude_env(BRIDGE_URL, CLIENT_KEY, model)
    elif harness == "pi":
        from cosmosforge.core.agents.pi_settings import settings
        agent = settings(output, model, BRIDGE_URL + "/v1", client_key=CLIENT_KEY)
        kwargs, env = agent["kwargs"], agent["env"]
    else:
        import toml

        native = toml.load(_codex_config(output, model, BRIDGE_URL + "/v1"))
        provider = native["model_providers"][native["model_provider"]]
        provider["base_url"] = BRIDGE_URL + "/v1"
        kwargs = {"config": native}
        env = {provider["env_key"]: CLIENT_KEY}
    return {"harness": harness, "model": model, "kwargs": kwargs, "env": env}, {
        **bridge, "model": model, "harness": harness}


def container(config, *, isolated=False):
    resources = {"cpu": "250m", "memory": "1024Mi", "ephemeral-storage": "128Mi"}
    env = {"NO_PROXY": "127.0.0.1,localhost,.svc,.cluster.local"}
    if proxy := config.get("egress_proxy"):
        env.update(HTTP_PROXY=proxy, HTTPS_PROXY=proxy)
    security = {"allowPrivilegeEscalation": False, "capabilities": {"drop": ["ALL"]}}
    if isolated:
        security.update(runAsUser=BRIDGE_UID, runAsGroup=BRIDGE_UID, runAsNonRoot=True)
    return {
        "name": "model-bridge", "image": config["image"],
        "command": ["/bin/sh", "-ec", "umask 077; while [ ! -f /tmp/cf-ready ]; do sleep 1; done; "
                    'exec "$1" /tmp/cf-model.py', "bridge", config.get("python", "python")],
        "env": [{"name": name, "value": value} for name, value in env.items()],
        "resources": {"requests": resources, "limits": resources},
        "securityContext": security,
    }


async def collect_usage(environment):
    from cosmosforge.core.agent_usage import BRIDGE_USAGE

    config = environment.model_bridge
    paths = environment.trial_paths
    if not paths or config.get("model") != qwen.QWEN_MODEL or config.get("harness") != "claude-code":
        return
    try:
        code, raw, _ = await environment._call(
            ["exec", environment.pod, "-c", "model-bridge", "--",
             config.get("python", "python"), "-c",
             f"from pathlib import Path; print(Path({USAGE_PATH!r}).read_text())"],
            timeout=8, check=False, replay_short_request=True)
        if not code and len(raw) <= 4096:
            target = paths.trial_dir / BRIDGE_USAGE
            target.write_bytes(raw)
    except (RuntimeError, OSError, TimeoutError):
        # The task failure and any checkpointed trace remain available.
        pass


async def start_bridge(call, pod, config):
    from cosmosforge.core.k8s.scheduling import bridge_admission

    admission_source = Path(bridge_admission.__file__).read_text()
    script = Path(metto_proxy.__file__).read_text() + "\n\n" + admission_source + _RUNNER
    upstream = {}
    if config["model"] == "kimi-k3.1-pro":
        key_name, base, model = metto_proxy.kimi_settings()
        upstream = {"upstream_base": base, "upstream_model": model}
    elif config["model"] == qwen.QWEN_MODEL:
        from cosmosforge.core.providers.anthropic import messages

        script = (Path(metto_proxy.__file__).read_text() + "\n\n"
                  + Path(messages.__file__).read_text() + "\n\n"
                  + Path(qwen.__file__).read_text() + "\n\n" + admission_source + _RUNNER)
        key_name = qwen.QWEN_KEY
        upstream = qwen.qwen_settings()
    else:
        key_name = KEYS[config["model"]]
        if config["harness"] == "claude-code":
            key_name, base = messages_settings(config["model"])
            upstream = {"upstream_base": base, "upstream_model": config["model"], "messages_proxy": True}
        elif config["model"] in {BACKUP, ROLLOUT}:
            upstream = {"upstream_base": backup_base(), "upstream_model": config["model"]}
    settings = {"key": os.environ[key_name], "model": config["model"],
                       "client": CLIENT_KEY, "harness": config["harness"], **upstream}
    data = json.dumps({"script": script, "settings": settings}).encode()
    async def upload():
        while True:
            try:
                await call(["exec", "-i", pod, "-c", "model-bridge", "--",
                            config.get("python", "python"), "-c", _INSTALL],
                           data=data, timeout=30, replay_short_request=True)
                return
            except (KubernetesTransportError, TimeoutError):
                await asyncio.sleep(3)
    # The enclosing Harbor environment-start timeout remains authoritative.
    await asyncio.wait_for(upload(), timeout=600)
    probe = f"import socket; socket.create_connection(({BRIDGE_HOST!r}, {BRIDGE_PORT}), 2).close()"
    for _ in range(30):
        try:
            code, _, _ = await call(["exec", pod, "-c", "model-bridge", "--",
                                     config.get("python", "python"), "-c", probe],
                                    check=False, timeout=8, replay_short_request=True)
        except (KubernetesTransportError, TimeoutError):
            code = 1
        if not code:
            return
        await asyncio.sleep(1)
    raise RuntimeError("K8s model bridge did not start")


# Read the complete envelope before touching files. flock serializes late execs
# after a client timeout; the persistent marker fences already-consumed settings.
_INSTALL = """
import fcntl, json, os, sys, tempfile
from pathlib import Path
payload = json.load(sys.stdin)
os.umask(0o077)
root = Path('/tmp')
with (root / 'cf-model-install.lock').open('a') as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    if not (root / 'cf-ready').exists():
        for name, value in [('cf-model.py', payload['script']),
                            ('cf-model.json', json.dumps(payload['settings']))]:
            fd, temporary = tempfile.mkstemp(prefix='cf-model-', dir=root)
            try:
                with os.fdopen(fd, 'w') as output:
                    output.write(value)
                os.replace(temporary, root / name)
            finally:
                Path(temporary).unlink(missing_ok=True)
        (root / 'cf-ready').touch()
"""


_RUNNER = """

def qwen_usage_recorder():
    from pathlib import Path

    path = Path("/tmp/cf-model-usage.json")
    temporary = path.with_suffix(".tmp")
    totals = dict(input_tokens=0, output_tokens=0, cached_input_tokens=0)

    def record(usage):
        prompt, completion = usage.get("prompt_tokens"), usage.get("completion_tokens")
        if any(type(value) is not int or value < 0 for value in (prompt, completion)):
            return
        details = usage.get("prompt_tokens_details")
        cached = details.get("cached_tokens") if isinstance(details, dict) else None
        totals["input_tokens"] += prompt
        totals["output_tokens"] += completion
        if type(cached) is int and 0 <= cached <= prompt:
            totals["cached_input_tokens"] += cached
        try:
            temporary.write_text(json.dumps(totals))
            temporary.replace(path)
        except OSError:
            pass

    return record


if __name__ == "__main__":
    from pathlib import Path
    import uvicorn
    from fastapi import FastAPI, HTTPException
    from fastapi.responses import StreamingResponse

    settings_path = Path("/tmp/cf-model.json")
    settings = json.loads(settings_path.read_text())
    settings_path.unlink()
    key, client = settings["key"], settings["client"]
    if settings["model"] == _MODEL or settings.get("messages_proxy"):
        factory = _claude_app if settings["harness"] == "claude-code" else _app
        app = factory(key, client_key=client, upstream_base=settings["upstream_base"],
                      upstream_model=settings["upstream_model"])
    elif settings["model"] == globals().get("QWEN_MODEL"):
        from functools import partial

        app = qwen_app(key, client_key=client, upstream_base=settings["upstream_base"],
                       ca_pem=settings["ca_pem"],
                       anthropic=settings["harness"] == "claude-code",
                       record_usage=qwen_usage_recorder(),
                       send=partial(_send_with_retries, provider=QWEN_MODEL))
    else:
        app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

        @app.post("/v1/responses")
        async def deepseek(request: Request):
            if request.headers.get("authorization") != f"Bearer {client}":
                raise HTTPException(status_code=401)
            payload = await request.json()
            if payload.get("model") != settings["model"]:
                raise HTTPException(status_code=422)
            connection = httpx.AsyncClient(timeout=httpx.Timeout(120, read=None))
            try:
                response = await connection.send(connection.build_request(
                    "POST", settings.get("upstream_base", "https://api.deepseek.com").rstrip("/") + "/responses", json=payload,
                    headers={"Authorization": f"Bearer {key}"}), stream=True)
            except Exception:
                await connection.aclose()
                raise

            async def body():
                try:
                    async for chunk in response.aiter_bytes():
                        yield chunk
                finally:
                    await response.aclose()
                    await connection.aclose()

            return StreamingResponse(body(), status_code=response.status_code,
                                     media_type=response.headers.get("content-type"))

    uvicorn.run(BoundedBridge(app), host="127.0.0.1", port=18081, access_log=False)
"""
