"""Render the instrument and the solver into a single per-trial Pod."""


def attach(pod, side, image):
    spec = pod["spec"]
    main = spec["containers"][0]
    # Requests and limits initially share the same resource shape.
    for field in ("requests", "limits"):
        budget = main["resources"][field].copy()
        main["resources"][field] = budget
        cpu = float(budget["cpu"]) - side.cpu
        memory = int(budget["memory"].removesuffix("Mi")) - side.memory
        if cpu <= 0 or memory <= 0:
            raise ValueError("Insufficient CPU or memory for both instrument and agent")
        budget.update(cpu=f"{cpu:g}", memory=f"{memory}Mi")
    resources = {"cpu": str(side.cpu), "memory": f"{side.memory}Mi",
                 "ephemeral-storage": main["resources"]["requests"]["ephemeral-storage"]}
    spec["hostAliases"] = [{"ip": "127.0.0.1", "hostnames": [side.name]}]
    if side.export:
        spec["volumes"] = [{"name": name, "emptyDir": {}} for name in ("state", "export")]
        main["volumeMounts"] = [{"name": "export", "mountPath": side.export, "readOnly": True}]
    # A root-owned sentinel lets Harbor terminate only the agent container.
    main["command"] = ["/bin/sh", "-ec",
                       "mkdir -p /logs/agent /logs/verifier /logs/artifacts /run/cf; "
                       "while [ ! -f /run/cf/stop ]; do sleep 1; done"]
    for item in main.get("env", []):
        if item["name"].lower() == "no_proxy":
            item["value"] += "," + side.name
    spec["containers"].append({
        "name": side.name, "image": image,
        "command": ["/usr/local/bin/cf-instrument", "--server", *side.command],
        "env": [{"name": k, "value": v} for k, v in side.environment.items()],
        "volumeMounts": [{"name": "state", "mountPath": side.state},
                         {"name": "export", "mountPath": side.export}] if side.export else [],
        "securityContext": {"allowPrivilegeEscalation": False,
                            "capabilities": {"drop": ["ALL"]}},
        "resources": {"requests": resources, "limits": resources},
    })
    if side.export:
        spec["containers"][-1]["securityContext"]["runAsUser"] = 0
    # Probe through the same alias and proxy exclusions that the solution uses.
    main["readinessProbe"] = {
        "exec": {"command": ["python", "-I", "-c", "import urllib.request; "
                              f"urllib.request.urlopen('http://{side.name}:{side.port}{side.health}', timeout=2).read()"]},
        "periodSeconds": side.interval, "timeoutSeconds": side.timeout,
        "failureThreshold": side.retries,
    }
