"""Provide a model endpoint to a Docker agent with no network interface."""

from pathlib import Path

import yaml

HOST = "127.0.0.1"
PORT = 18081
URL = f"http://{HOST}:{PORT}"
SERVICE = "cf-offline-model"
SOCKET = "/run/cf-model.sock"
IMAGE = "docker.1ms.run/library/python:3.13-slim"


def supports_task(task):
    from harbor.models.task.config import NetworkMode, TaskOS
    from harbor.models.task.verifier_mode import resolve_task_verifier_mode

    agent = task.agent.explicit_phase_policy()
    return (
        task.environment.os != TaskOS.WINDOWS
        and task.environment.resolve_baseline().network_mode == NetworkMode.NO_NETWORK
        and (agent is None or agent.network_mode == NetworkMode.NO_NETWORK)
        and resolve_task_verifier_mode(task).value == "separate"
    )


def write_overlay(path, socket_path, user_compose_paths):
    for compose_path in user_compose_paths:
        services = (yaml.safe_load(compose_path.read_text()) or {}).get("services", {})
        if SERVICE in services:
            raise ValueError(f"Task Compose uses the reserved service name {SERVICE}")
    script = Path(__file__).with_name("socket_relay.py")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump({"services": {SERVICE: {
        "image": IMAGE,
        "entrypoint": ["python", "-B", "/run/cf-socket-relay.py", HOST, str(PORT), SOCKET],
        "network_mode": "service:main",
        "user": "65534:65534",
        "read_only": True,
        "cap_drop": ["ALL"],
        "security_opt": ["no-new-privileges:true"],
        "mem_limit": "64m",
        "pids_limit": 32,
        "volumes": [
            {"type": "bind", "source": str(source), "target": target,
             "read_only": True, "bind": {"create_host_path": False}}
            for source, target in ((socket_path, SOCKET), (script, "/run/cf-socket-relay.py"))
        ],
        "healthcheck": {
            "test": ["CMD", "python", "-c",
                     ("import socket; "
                      f"socket.create_connection(({HOST!r}, {PORT}), 1).close(); "
                      f"s = socket.socket(socket.AF_UNIX); s.settimeout(1); s.connect({SOCKET!r})")],
            "interval": "1s", "timeout": "2s", "retries": 15,
        },
    }}}))
    return path
