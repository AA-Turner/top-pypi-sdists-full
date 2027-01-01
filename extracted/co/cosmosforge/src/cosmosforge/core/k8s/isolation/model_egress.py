"""Pod firewall for Harbor phases that need only the managed model bridge."""

from harbor.models.task.config import NetworkMode
from harbor.models.task.verifier_mode import resolve_effective_verifier_env_config

BRIDGE_HOST = "127.0.0.1"
BRIDGE_PORT = 18081
BRIDGE_UID = 65532
CONTAINER = "model-egress"
CONFIG_KEY = "offline_rollout_firewall_image"

# Apply both address families at once. Only the trusted bridge can initiate
# external connections. The separate chain starts empty and fails closed.
_INITIAL_RULES = f"""table inet cf_model {{
    chain agent_phase {{}}
    chain output {{
        type filter hook output priority filter; policy drop;
        meta skuid {BRIDGE_UID} accept
        jump agent_phase
    }}
    chain input {{
        type filter hook input priority filter; policy drop;
        iifname "lo" accept
        ct state established,related accept
    }}
}}
"""
_ALLOW_BRIDGE = (
    f'add rule inet cf_model agent_phase oifname "lo" ip daddr {BRIDGE_HOST} '
    f'tcp dport {BRIDGE_PORT} accept\n'
)


def eligible(task):
    if task.environment.network_mode != NetworkMode.NO_NETWORK or task.steps:
        return False
    verifier = resolve_effective_verifier_env_config(task, None)
    if verifier and verifier.network_mode != NetworkMode.NO_NETWORK:
        return False
    return all(
        policy is None or policy.network_mode == NetworkMode.NO_NETWORK
        for policy in (task.agent.explicit_phase_policy(), task.verifier.explicit_phase_policy())
    )


def firewall_container(image):
    return {
        "name": CONTAINER, "image": image, "restartPolicy": "Always",
        "command": ["/bin/sh", "-ec",
                    # Flush and rebuild atomically, including after a sidecar restart.
                    'printf "%s\n" "$1" | nft -f -; exec sleep infinity',
                    CONTAINER, "add table inet cf_model\nflush table inet cf_model\n" + _INITIAL_RULES],
        "startupProbe": {
            "exec": {"command": ["nft", "list", "chain", "inet", "cf_model", "output"]},
            "periodSeconds": 1,
        },
        "resources": {
            "requests": {"cpu": "50m", "memory": "32Mi", "ephemeral-storage": "16Mi"},
            "limits": {"cpu": "100m", "memory": "64Mi", "ephemeral-storage": "32Mi"},
        },
        "securityContext": {
            "runAsUser": 0, "allowPrivilegeEscalation": False,
            "capabilities": {"drop": ["ALL"], "add": ["NET_ADMIN"]},
        },
    }


async def set_bridge_access(call, pod, *, enabled):
    rules = "flush chain inet cf_model agent_phase\n"
    if enabled:
        rules += _ALLOW_BRIDGE
    await call(["exec", "-i", pod, "-c", CONTAINER, "--", "nft", "-f", "-"],
               data=rules.encode())
