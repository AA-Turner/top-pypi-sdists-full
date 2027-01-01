"""Reach a host inference bridge from an otherwise isolated Compose lab."""

import asyncio
import logging
from urllib.parse import urlsplit, urlunsplit

import yaml

SERVICE = "cf-inference-relay"


def relay_image():
    from harbor.environments.docker.docker import (
        DockerEnvironment, default_docker_platform, ensure_docker_image_built,
    )

    async def build():
        cls = DockerEnvironment
        return await ensure_docker_image_built(
            docker_name=cls._EGRESS_CONTROL_SIDECAR_DOCKER_NAME,
            docker_build_context=cls._EGRESS_CONTROL_SIDECAR_CONTEXT_PATH,
            dockerfile_path=cls._egress_control_sidecar_dockerfile_path(),
            build_args={}, platform=await default_docker_platform(),
            logger=logging.getLogger(__name__))

    return asyncio.run(build())


def inference_relay(task_dir, jobs_dir, endpoint):
    """Forward one endpoint; never attach the agent to an external network."""
    if not endpoint:
        return endpoint, None
    path = task_dir / "environment" / "docker-compose.yaml"
    if not path.is_file():
        return endpoint, None
    document = yaml.safe_load(path.read_text()) or {}
    services = document.get("services", {})
    main = services.get("main", {})
    networks = main.get("networks")
    definitions = document.get("networks", {})
    if not networks or main.get("network_mode"):
        return endpoint, None
    # This workaround is only for project-local internal bridges. Preserve all
    # task networking, including lab aliases and independent verifier isolation.
    for name in networks:
        network = definitions.get(name) or {}
        if (not network.get("internal") or network.get("external")
                or network.get("name") or network.get("driver", "bridge") != "bridge"):
            return endpoint, None
    if SERVICE in services or "default" in networks:
        raise ValueError("Internal inference relay conflicts with task Compose names")
    url = urlsplit(endpoint)
    if url.scheme != "http" or not url.hostname or not url.port or url.username:
        raise ValueError("Internal inference relay requires an explicit HTTP bridge port")
    # Reuse Harbor's cached image. Its gost binary forwards one TCP destination.
    relay = {
        "image": relay_image(),
        "entrypoint": ["gost"],
        "command": ["-L", f"tcp://:18081/{url.netloc}"],
        "user": "65534:65534", "read_only": True,
        "cap_drop": ["ALL"], "security_opt": ["no-new-privileges:true"],
        "sysctls": {"net.ipv4.ip_forward": "0"},
        "networks": ["default", *networks],
    }
    overlay = jobs_dir / "inference-relay-compose.yaml"
    overlay.write_text(yaml.safe_dump({"services": {SERVICE: relay,
        "main": {"depends_on": {SERVICE: {"condition": "service_started"}}}}}))
    return urlunsplit(url._replace(netloc=f"{SERVICE}:18081")), overlay
