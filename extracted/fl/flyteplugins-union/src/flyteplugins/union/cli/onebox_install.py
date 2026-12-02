"""`flyte install selfhosted-base` (or `onebox`, its older name): Union on a Kubernetes cluster you already have.

Installs the onebox Helm chart (the Union v2 control plane and data plane in
one pod, plus its console) against your own Postgres and bucket. It never runs
a database or object store itself: those are inputs, given as flags, in a
values file, or, when something is missing and there is a terminal, in an
editor opened on a values template. The cluster is checked first (preflight).

``flyte start onebox`` is the local way to try Union: one Docker container,
with a throwaway database and bucket inside.
"""

from __future__ import annotations

import dataclasses
import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import rich_click as click
from rich.console import Console

from flyteplugins.union.cli.onebox import LICENSE_URL, ORGANIZATION_RE

CHART_REPO = "https://unionai.github.io/helm-charts"
CHART = "onebox"
# Self-hosted Base is onebox's public name: the same chart, published under both.
SELFHOSTED_BASE_CHART = "selfhosted-base"
DEFAULT_NAMESPACE = "union"
# The release `flyte install onebox` names; `flyte install selfhosted-base` names its own unless the
# namespace already has a onebox release (see _default_release).
DEFAULT_RELEASE = "onebox"
MIN_K8S_MINOR = 28
# Room for onebox, its console and a few task pods.
MIN_CPU = 4.0
MIN_MEMORY_GI = 8.0
KNATIVE_CRD = "services.serving.knative.dev"
# A ClusterRole Knative Serving creates; another install's (not this
# release's) means the cluster already runs Knative.
KNATIVE_CLUSTER_ROLE = "knative-serving-activator-cluster"
CONFIG_DIR = Path.home() / ".flyte" / "onebox"

console = Console()

PASS, WARN, FAIL = "pass", "warn", "fail"


@dataclasses.dataclass
class Check:
    name: str
    status: str
    detail: str = ""


@dataclasses.dataclass
class Plan:
    """What preflight checks against, from the flags and the merged values."""

    namespace: str
    serving: bool
    values: dict[str, Any]
    release: str = DEFAULT_RELEASE


def _get(values: dict[str, Any], path: str, default: Any = None) -> Any:
    cur: Any = values
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return default
        cur = cur[part]
    return cur


def _set(values: dict[str, Any], path: str, value: Any) -> None:
    parts = path.split(".")
    cur = values
    for part in parts[:-1]:
        cur = cur.setdefault(part, {})
    cur[parts[-1]] = value


def merge_values(files: tuple[str, ...], sets: tuple[str, ...]) -> dict[str, Any]:
    """The values preflight reasons about: files in order, then --set (string values only)."""
    import yaml

    merged: dict[str, Any] = {}

    def deep(dst: dict[str, Any], src: dict[str, Any]) -> None:
        for k, v in src.items():
            if isinstance(v, dict) and isinstance(dst.get(k), dict):
                deep(dst[k], v)
            else:
                dst[k] = v

    for f in files:
        deep(merged, yaml.safe_load(Path(f).read_text()) or {})
    for s in sets:
        key, _, raw = s.partition("=")
        value: Any = {"true": True, "false": False}.get(raw, raw)
        _set(merged, key, value)
    return merged


def _quantity(q: str) -> float:
    """A Kubernetes CPU or memory quantity as a float (cores, or bytes)."""
    suffixes = {
        "Ki": 2**10,
        "Mi": 2**20,
        "Gi": 2**30,
        "Ti": 2**40,
        "K": 1e3,
        "k": 1e3,
        "M": 1e6,
        "G": 1e9,
        "T": 1e12,
        "m": 1e-3,
    }
    for suffix in sorted(suffixes, key=len, reverse=True):
        if q.endswith(suffix):
            return float(q[: -len(suffix)]) * suffixes[suffix]
    return float(q)


# What the chart always creates, as (group, resource, namespaced). Cluster-wide:
# the pod webhook's MutatingWebhookConfiguration, and Knative's CRDs (the
# chart's crds/, which Helm installs even with apps off).
_CHART_RESOURCES = [
    ("", "configmaps", True),
    ("", "secrets", True),
    ("", "services", True),
    ("", "serviceaccounts", True),
    ("apps", "deployments", True),
    ("rbac.authorization.k8s.io", "roles", True),
    ("rbac.authorization.k8s.io", "rolebindings", True),
    ("networking.k8s.io", "networkpolicies", True),
    ("admissionregistration.k8s.io", "mutatingwebhookconfigurations", False),
    ("apiextensions.k8s.io", "customresourcedefinitions", False),
]

# What turning a part of the chart on adds.
_NODE_AGENT_RESOURCES = [
    ("apps", "daemonsets", True),
    ("storage.k8s.io", "csidrivers", False),
]
# Knative Serving, when the chart runs it (serving.knative.install).
_KNATIVE_RESOURCES = [
    ("rbac.authorization.k8s.io", "clusterroles", False),
    ("rbac.authorization.k8s.io", "clusterrolebindings", False),
    ("admissionregistration.k8s.io", "validatingwebhookconfigurations", False),
    ("networking.internal.knative.dev", "certificates", True),
    ("caching.internal.knative.dev", "images", True),
]
_PROMETHEUS_RESOURCES = [
    ("rbac.authorization.k8s.io", "clusterroles", False),
    ("rbac.authorization.k8s.io", "clusterrolebindings", False),
]
_BUNDLED_BUILDER_RESOURCES = [
    ("", "persistentvolumeclaims", True),
]
# Pod Security levels that refuse the bundled image builder's privileged
# BuildKit (on the node's network).
_PSA_REFUSES_PRIVILEGED = ("baseline", "restricted")


def preflight(api: Any, plan: Plan) -> list[Check]:
    """Check that the cluster can take the install. ``api`` is a kubernetes ApiClient."""
    from kubernetes import client
    from kubernetes.client.rest import ApiException

    checks: list[Check] = []

    # Reachable, and recent enough.
    try:
        version = client.VersionApi(api).get_code()
    except Exception as e:
        return [Check("Cluster reachable", FAIL, f"{type(e).__name__}: {e}")]
    minor = int("".join(ch for ch in version.minor if ch.isdigit()) or 0)
    checks.append(
        Check(
            "Kubernetes version",
            PASS if minor >= MIN_K8S_MINOR else FAIL,
            f"{version.git_version}" + ("" if minor >= MIN_K8S_MINOR else f" (needs 1.{MIN_K8S_MINOR}+)"),
        )
    )

    # Permissions, as the caller.
    authz = client.AuthorizationV1Api(api)

    def can(verb: str, group: str, resource: str, namespace: str | None) -> bool:
        review = client.V1SelfSubjectAccessReview(
            spec=client.V1SelfSubjectAccessReviewSpec(
                resource_attributes=client.V1ResourceAttributes(
                    verb=verb, group=group, resource=resource, namespace=namespace
                )
            )
        )
        return bool(authz.create_self_subject_access_review(review).status.allowed)

    core = client.CoreV1Api(api)
    ns_labels: dict[str, str] = {}
    try:
        ns = core.read_namespace(plan.namespace)
        ns_exists = True
        ns_labels = dict(getattr(getattr(ns, "metadata", None), "labels", None) or {})
    except ApiException as e:
        if e.status not in (403, 404):
            raise
        ns_exists = False
    if not ns_exists:
        ok = can("create", "", "namespaces", None)
        checks.append(
            Check(
                f"Namespace {plan.namespace}",
                PASS if ok else FAIL,
                "will be created" if ok else "does not exist (or is not visible) and you cannot create namespaces",
            )
        )

    knative_crd = _crd_exists(client, api, KNATIVE_CRD)
    runs_knative = plan.serving and _get(plan.values, "serving.knative.install", True) is not False
    resources = list(_CHART_RESOURCES)
    if knative_crd is True:
        # Helm leaves CRDs that already exist alone.
        resources.remove(("apiextensions.k8s.io", "customresourcedefinitions", False))
    if _get(plan.values, "nodeAgent.enabled", True) is not False:
        resources += _NODE_AGENT_RESOURCES
    if runs_knative:
        resources += _KNATIVE_RESOURCES
    if _get(plan.values, "prometheus.enabled", False) is True:
        resources += _PROMETHEUS_RESOURCES
    bundled_builder = _get(plan.values, "imageBuilder.bundled.enabled", False) is True
    if bundled_builder:
        resources += _BUNDLED_BUILDER_RESOURCES
    resources = list(dict.fromkeys(resources))
    missing = [
        f"{resource}{'' if namespaced else ' (cluster)'}"
        for group, resource, namespaced in resources
        if not can("create", group, resource, plan.namespace if namespaced else None)
    ]
    checks.append(
        Check(
            "Permissions to install",
            FAIL if missing else PASS,
            ("cannot create " + ", ".join(missing)) if missing else "",
        )
    )

    # RBAC only lets you grant what you hold yourself, unless you may escalate:
    # onebox's Role grants it pods (and more) in the namespace.
    pods_ok = all(can(v, "", "pods", plan.namespace) for v in ("create", "delete", "watch"))
    escalate = can("escalate", "rbac.authorization.k8s.io", "roles", plan.namespace)
    checks.append(
        Check(
            "Permissions onebox needs",
            PASS if pods_ok or escalate else FAIL,
            "" if pods_ok or escalate else "you cannot grant onebox what you do not hold: pods in the namespace",
        )
    )

    # Somewhere to run.
    nodes = [n for n in core.list_node().items if not n.spec.unschedulable]
    cpu = sum(_quantity(n.status.allocatable.get("cpu", "0")) for n in nodes if n.status.allocatable)
    mem = sum(_quantity(n.status.allocatable.get("memory", "0")) for n in nodes if n.status.allocatable) / 2**30
    if not nodes:
        checks.append(Check("Nodes", FAIL, "no schedulable nodes"))
    else:
        short = cpu < MIN_CPU or mem < MIN_MEMORY_GI
        checks.append(
            Check(
                "Nodes",
                WARN if short else PASS,
                f"{len(nodes)} schedulable, {cpu:g} CPU and {mem:.1f}Gi allocatable"
                + (f" (suggest {MIN_CPU:g} CPU and {MIN_MEMORY_GI:g}Gi or more)" if short else ""),
            )
        )

    # Your database and bucket.
    db = _get(plan.values, "database.host")
    bucket = _get(plan.values, "storage.bucket")
    secret = _get(plan.values, "database.existingSecret")
    checks.append(Check("Database", PASS if db else FAIL, db or "database.host is not set"))
    checks.append(Check("Bucket", PASS if bucket else FAIL, bucket or "storage.bucket is not set"))
    if secret and ns_exists:
        try:
            core.read_namespaced_secret(secret, plan.namespace)
            checks.append(Check("Database secret", PASS, secret))
        except ApiException as e:
            checks.append(
                Check(
                    "Database secret",
                    FAIL if e.status == 404 else WARN,
                    f"{secret}: {'not found' if e.status == 404 else e.reason}",
                )
            )
    elif secret:
        checks.append(Check("Database secret", FAIL, f"{secret}: the namespace does not exist yet"))

    # Apps run as Knative Services. The chart runs Knative Serving unless
    # serving.knative.install is false; a cluster runs one Knative (cluster-wide
    # ClusterRoles and webhooks), so one installed separately must be used.
    if plan.serving:
        if runs_knative:
            owner = _knative_owner(client, api, ApiException)
            if owner is None or owner == (plan.release, plan.namespace):
                checks.append(Check("Knative Serving", PASS, "the chart runs it"))
            elif owner == ("", ""):
                checks.append(
                    Check(
                        "Knative Serving",
                        FAIL,
                        "already installed separately: set serving.knative.install=false and "
                        "serving.knativeNamespace to its namespace",
                    )
                )
            else:
                checks.append(
                    Check(
                        "Knative Serving",
                        FAIL,
                        f"already run by release {owner[0]} in {owner[1]}: set serving.knative.install=false "
                        f"and serving.knativeNamespace={owner[1]}",
                    )
                )
        elif knative_crd is True:
            checks.append(Check("Knative Serving", PASS, f"installed separately ({KNATIVE_CRD})"))
        else:
            checks.append(
                Check(
                    "Knative Serving",
                    FAIL if knative_crd is False else WARN,
                    "not installed, and serving.knative.install is false: install it, or let the chart run it"
                    if knative_crd is False
                    else f"cannot check: {knative_crd}",
                )
            )

    # The bundled image builder's BuildKit is privileged.
    if bundled_builder:
        level = ns_labels.get("pod-security.kubernetes.io/enforce", "")
        checks.append(
            Check(
                "Pod Security",
                FAIL if level in _PSA_REFUSES_PRIVILEGED else PASS,
                f"namespace enforces {level}, which refuses the bundled image builder's privileged BuildKit"
                if level in _PSA_REFUSES_PRIVILEGED
                else (f"enforce={level}" if level else "no enforce level on the namespace"),
            )
        )

    return checks


def _crd_exists(client: Any, api: Any, name: str) -> bool | str:
    """True or False, or the reason it could not be checked."""
    from kubernetes.client.rest import ApiException

    try:
        client.ApiextensionsV1Api(api).read_custom_resource_definition(name)
        return True
    except ApiException as e:
        return False if e.status == 404 else str(e.reason)


def _knative_owner(client: Any, api: Any, api_exception: type) -> tuple[str, str] | None:
    """Who installed Knative Serving, from its ClusterRole: None when it is not
    installed, (release, namespace) for a Helm release, ("", "") otherwise."""
    try:
        role = client.RbacAuthorizationV1Api(api).read_cluster_role(KNATIVE_CLUSTER_ROLE)
    except api_exception as e:
        if e.status == 404:
            return None
        raise
    meta = getattr(role, "metadata", None)
    labels = dict(getattr(meta, "labels", None) or {})
    annotations = dict(getattr(meta, "annotations", None) or {})
    if labels.get("app.kubernetes.io/managed-by") != "Helm":
        return ("", "")
    return (annotations.get("meta.helm.sh/release-name", ""), annotations.get("meta.helm.sh/release-namespace", ""))


def _print_checks(checks: list[Check]) -> None:
    from rich.table import Table

    table = Table(show_header=False, box=None, pad_edge=False)
    marks = {PASS: "[green]✓[/green]", WARN: "[yellow]![/yellow]", FAIL: "[red]✗[/red]"}
    for c in checks:
        table.add_row(marks[c.status], c.name, f"[dim]{c.detail}[/dim]")
    console.print(table)


def _helm(*args: str, kube: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(["helm", *args, *kube], capture_output=True, text=True, check=False)


def _installed_chart(release: str, namespace: str, kube: list[str]) -> str | None:
    """The chart (name, without its version) an installed release came from, or None."""
    pattern = f"^{re.escape(release)}$"
    listed = _helm("list", "--namespace", namespace, "--filter", pattern, "--output", "json", kube=kube)
    if listed.returncode != 0:
        return None
    for r in json.loads(listed.stdout or "[]"):
        if r.get("name") == release:
            return r.get("chart", "").rsplit("-", 1)[0] or None
    return None


def _installed_organization(release: str, namespace: str, kube: list[str]) -> str | None:
    """The organization an installed release uses (None when it is not installed)."""
    r = _helm("get", "values", release, "--namespace", namespace, "--all", "--output", "json", kube=kube)
    if r.returncode != 0 or not r.stdout.strip():
        return None
    try:
        return json.loads(r.stdout).get("organization") or None
    except ValueError:
        return None


def _default_release(command: str, namespace: str, kube: list[str]) -> str:
    """The release to install when --release is not given. `flyte install onebox` names it onebox.
    `flyte install selfhosted-base` names it selfhosted-base (so its resources are named selfhosted-base,
    not onebox-selfhosted-base), unless the namespace already has a onebox release: one installed from the
    onebox chart, or from the selfhosted-base chart by an older CLI. Then it upgrades that release."""
    if command == "onebox":
        return DEFAULT_RELEASE
    if shutil.which("helm") is not None and _installed_chart(DEFAULT_RELEASE, namespace, kube) is not None:
        return DEFAULT_RELEASE
    return SELFHOSTED_BASE_CHART


def _api_client(kubeconfig: str | None, context: str | None) -> Any:
    import urllib3
    from kubernetes import config

    # A kubeconfig with insecure-skip-tls-verify asked for exactly that; one
    # warning per request would bury the checks.
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    return config.new_client_from_config(config_file=kubeconfig, context=context)


def missing_inputs(values: dict[str, Any]) -> list[str]:
    """What the install still needs: the database, the bucket and how to reach them."""
    missing = []
    if not _get(values, "database.host"):
        missing.append("database.host")
    if not (_get(values, "database.password") or _get(values, "database.existingSecret")):
        missing.append("database.password or database.existingSecret")
    if not _get(values, "storage.bucket"):
        missing.append("storage.bucket")
    kind = _get(values, "storage.type", "s3")
    if kind not in ("s3", "gcs", "azure"):
        missing.append("storage.type (s3, gcs or azure)")
    elif kind == "gcs" and not _get(values, "storage.gcpProjectId"):
        missing.append("storage.gcpProjectId")
    elif kind == "azure" and not _get(values, "storage.azureAccount"):
        missing.append("storage.azureAccount")
    return missing


def _scalar(value: Any) -> str:
    return "" if value is None else json.dumps(value) if isinstance(value, str) else str(value).lower()


def values_template(values: dict[str, Any], problems: list[str] | None = None) -> str:
    """A commented values file for the inputs, filled in with what is already known."""

    def v(path: str, default: Any = "") -> str:
        return _scalar(_get(values, path, default)) or '""'

    head = ""
    if problems:
        head = "# Still missing, fix and save again (or save an empty file to cancel):\n" + "".join(
            f"#   - {p}\n" for p in problems
        )
    return f"""{head}# flyte install onebox: where Union keeps its state. Save and close to install.
# Every key is a value of the onebox Helm chart; its README lists the rest.

# One Postgres database for everything; onebox creates its tables.
database:
  host: {v("database.host")}
  port: {v("database.port", 5432)}
  name: {v("database.name", "union")}
  user: {v("database.user", "union")}
  # disable, require, verify-ca or verify-full.
  sslMode: {v("database.sslMode", "require")}
  # The password: name a Secret in the namespace holding it under the key
  # `password` (preferred), or give it here and the chart stores it in one.
  existingSecret: {v("database.existingSecret")}
  password: {v("database.password")}

# Where task inputs, outputs and code bundles live.
storage:
  # s3, gcs or azure. S3-compatible stores (MinIO, R2, Ceph) use s3 + endpoint.
  type: {v("storage.type", "s3")}
  bucket: {v("storage.bucket")}
  region: {v("storage.region", "us-east-1")}
  endpoint: {v("storage.endpoint")}
  # s3: iam (IRSA / pod identity on the service account) or accesskey (a
  # Secret named in existingSecret with AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY).
  authType: {v("storage.authType", "iam")}
  existingSecret: {v("storage.existingSecret")}
  gcpProjectId: {v("storage.gcpProjectId")}
  azureAccount: {v("storage.azureAccount")}

# Annotations for onebox's service account, e.g. the IAM role for the bucket:
# eks.amazonaws.com/role-arn: arn:aws:iam::123456789012:role/onebox
serviceAccount:
  annotations: {json.dumps(_get(values, "serviceAccount.annotations", {}) or {})}
"""


def _drop_empty(values: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, val in values.items():
        kept = _drop_empty(val) if isinstance(val, dict) else val
        if kept in ("", None, {}):
            continue
        out[k] = kept
    return out


def edit_values(values: dict[str, Any]) -> dict[str, Any]:
    """Open an editor on the values template until the inputs are complete."""
    import yaml

    problems: list[str] = []
    while True:
        text = click.edit(values_template(values, problems), extension=".yaml", require_save=False)
        if (
            text is None
            or not text.strip()
            or all(not line.strip() or line.lstrip().startswith("#") for line in text.splitlines())
        ):
            raise click.ClickException("Cancelled.")
        try:
            edited = yaml.safe_load(text) or {}
        except yaml.YAMLError as e:
            problems = [f"not valid YAML: {e}".replace("\n", " ")]
            continue
        values = _merge(values, _drop_empty(edited))
        problems = missing_inputs(values)
        if not problems:
            return values


def _merge(dst: dict[str, Any], src: dict[str, Any]) -> dict[str, Any]:
    out = dict(dst)
    for k, val in src.items():
        out[k] = _merge(out[k], val) if isinstance(val, dict) and isinstance(out.get(k), dict) else val
    return out


# Inputs as flags: (option, values path, help).
_INPUT_FLAGS = [
    ("--db-host", "database.host", "Postgres host."),
    ("--db-port", "database.port", "Postgres port [default: 5432]."),
    ("--db-name", "database.name", "Database name [default: union]."),
    ("--db-user", "database.user", "Database user [default: union]."),
    ("--db-sslmode", "database.sslMode", "disable, require, verify-ca or verify-full [default: require]."),
    ("--db-password-secret", "database.existingSecret", "Secret in the namespace with the password (key: password)."),
    ("--storage-type", "storage.type", "s3, gcs or azure [default: s3]."),
    ("--bucket", "storage.bucket", "Bucket for task data and code bundles."),
    ("--region", "storage.region", "Bucket region (s3)."),
    ("--endpoint", "storage.endpoint", "S3-compatible endpoint (MinIO, R2, Ceph)."),
    ("--gcp-project", "storage.gcpProjectId", "GCP project (gcs)."),
    ("--azure-account", "storage.azureAccount", "Storage account (azure)."),
    (
        "--organization",
        "organization",
        "The organization: the one you signed up as, which your license key names. Fixed once installed "
        "[default: onebox].",
    ),
]


def _input_options(f: Any) -> Any:
    for flag, path, help_ in reversed(_INPUT_FLAGS):
        dest = "in_" + path.replace(".", "_")
        f = click.option(flag, dest, default=None, type=int if path == "database.port" else str, help=help_)(f)
    return f


def _interactive() -> bool:
    return click.get_text_stream("stdin").isatty() and click.get_text_stream("stdout").isatty()


@click.group("install")
def install() -> None:
    """Install Union on infrastructure you have."""


@install.command("onebox")
@click.option("--namespace", "-n", default=DEFAULT_NAMESPACE, show_default=True, help="Namespace to install into.")
@click.option(
    "--release",
    default=None,
    help=f"Helm release name (default: {SELFHOSTED_BASE_CHART}, or {DEFAULT_RELEASE} for `flyte install onebox` "
    f"and to upgrade a {DEFAULT_RELEASE} release already in the namespace).",
)
@_input_options
@click.option(
    "--db-password",
    default=None,
    envvar="ONEBOX_DB_PASSWORD",
    help="Database password, stored in a Secret the chart creates (env: ONEBOX_DB_PASSWORD). "
    "Prefer --db-password-secret.",
)
@click.option("--values", "-f", "values_files", multiple=True, type=click.Path(exists=True), help="Helm values file.")
@click.option("--set", "set_values", multiple=True, help="Helm value, key=value (repeatable).")
@click.option("--edit", is_flag=True, help="Review the inputs in an editor even when nothing is missing.")
@click.option(
    "--chart",
    default=None,
    help=f"Chart name in {CHART_REPO}, or a local chart directory or .tgz "
    f"(default: {SELFHOSTED_BASE_CHART}, or {CHART} for `flyte install onebox`).",
)
@click.option("--version", "chart_version", default=None, help="Chart version (default: latest).")
@click.option("--serving", is_flag=True, help="Turn on apps and LLM gateways (needs Knative Serving).")
@click.option("--kubeconfig", default=None, help="Kubeconfig (default: $KUBECONFIG or ~/.kube/config).")
@click.option("--context", default=None, help="Kubeconfig context.")
@click.option("--preflight-only", is_flag=True, help="Run the checks and stop.")
@click.option("--skip-preflight", is_flag=True, help="Install even if a check fails.")
@click.option("--dry-run", is_flag=True, help="Render the install against the cluster without applying it.")
@click.option("--timeout", default="15m", show_default=True, help="How long to wait for onebox to be ready.")
def install_onebox(
    namespace: str,
    release: str | None,
    db_password: str | None,
    values_files: tuple[str, ...],
    set_values: tuple[str, ...],
    edit: bool,
    chart: str | None,
    chart_version: str | None,
    serving: bool,
    kubeconfig: str | None,
    context: str | None,
    preflight_only: bool,
    skip_preflight: bool,
    dry_run: bool,
    timeout: str,
    **inputs: Any,
) -> None:
    """Install Union (onebox) on a Kubernetes cluster, against your Postgres and bucket.

    Give the database and bucket as flags or in --values. Whatever is missing,
    an editor opens on a values template to fill in (with a terminal; without
    one, the missing inputs are listed). To try Union on this machine instead,
    use `flyte start onebox`. `flyte install onebox` is the older name of this command
    and installs the onebox chart, the same chart under its older name.

    The chart and Union's images are under the Union License:
    https://www.union.ai/licensing/union-license
    """
    import yaml

    command = click.get_current_context().info_name or SELFHOSTED_BASE_CHART
    chart = chart or (CHART if command == "onebox" else SELFHOSTED_BASE_CHART)
    values = merge_values(values_files, set_values)
    for _, path, _ in _INPUT_FLAGS:
        value = inputs.get("in_" + path.replace(".", "_"))
        if value is not None:
            _set(values, path, value)
    if db_password:
        _set(values, "database.password", db_password)
    if serving:
        _set(values, "serving.enabled", True)
    organization = _get(values, "organization")
    if organization is not None and not ORGANIZATION_RE.match(str(organization)):
        raise click.BadParameter(
            "use lowercase letters, digits and hyphens (not at either end)", param_hint="--organization"
        )
    if _get(values, "bundled.enabled"):
        raise click.ClickException(
            f"flyte install {command} uses your own database and bucket. To try Union with throwaway ones, "
            "use `flyte start onebox`."
        )

    missing = missing_inputs(values)
    if (missing or edit) and not preflight_only:
        if not _interactive():
            flags = {path: flag for flag, path, _ in _INPUT_FLAGS}
            hints = [f"{m} ({flags[m]})" if m in flags else m for m in missing]
            raise click.ClickException("Missing inputs: " + "; ".join(hints))
        values = edit_values(values)

    serving = bool(_get(values, "serving.enabled", False))
    if serving and not _get(values, "serving.publicURLPattern"):
        raise click.ClickException(
            "Apps need serving.publicURLPattern, e.g. --set serving.publicURLPattern=https://%s.apps.example.com"
        )
    kube = [f"--kubeconfig={kubeconfig}"] if kubeconfig else []
    kube += [f"--kube-context={context}"] if context else []
    release = release or _default_release(command, namespace, kube)
    plan = Plan(namespace=namespace, serving=serving, values=values, release=release)

    if not skip_preflight or preflight_only:
        with console.status("Checking the cluster..."):
            checks = preflight(_api_client(kubeconfig, context), plan)
        _print_checks(checks)
        failed = [c for c in checks if c.status == FAIL]
        if preflight_only:
            if failed:
                raise SystemExit(1)
            return
        if failed:
            raise click.ClickException(
                f"{len(failed)} check(s) failed. Fix them, or pass --skip-preflight to install anyway."
            )

    if shutil.which("helm") is None:
        raise click.ClickException("helm is not on PATH. Install Helm 3.8+ (https://helm.sh/docs/intro/install/).")

    # The organization is fixed once installed: everything is stored under it, and every SDK config names it.
    # An upgrade keeps it (helm would otherwise put the chart's default back) and refuses another.
    installed_org = _installed_organization(release, namespace, kube)
    if installed_org is not None:
        if organization and organization != installed_org:
            raise click.ClickException(
                f"Release {release} uses organization {installed_org}, which it keeps: its data is stored under it."
            )
        _set(values, "organization", installed_org)

    # Everything gathered goes to helm as one values file (never on the command
    # line, where a password would show in the process list), kept beside the
    # Flyte config so the next upgrade can start from it.
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    values_path = CONFIG_DIR / f"{release}-values.yaml"
    values_path.touch(mode=0o600, exist_ok=True)
    values_path.chmod(0o600)
    values_path.write_text(yaml.safe_dump(values, sort_keys=False))

    local = Path(chart).exists()
    if not local and chart == SELFHOSTED_BASE_CHART and not _get(values, "nameOverride"):
        installed = _installed_chart(release, namespace, kube)
        if installed == CHART:
            # The same chart under its older name: keep the release's resource names.
            _set(values, "nameOverride", CHART)
            values_path.write_text(yaml.safe_dump(values, sort_keys=False))
            console.print(
                f"Release {release} was installed from the {CHART} chart: keeping its names (nameOverride={CHART})."
            )

    args = ["upgrade", "--install", release]
    args += [chart] if local else [chart, "--repo", CHART_REPO]
    if chart_version and not local:
        args += ["--version", chart_version]
    args += ["--namespace", namespace, "--create-namespace", "--values", str(values_path)]
    if dry_run:
        args += ["--dry-run=server"]
    else:
        args += ["--wait", "--timeout", timeout]

    with console.status(
        f"{'Rendering' if dry_run else 'Installing'} {release} in {namespace} (waiting up to {timeout})..."
    ):
        result = _helm(*args, kube=kube)
    if result.returncode != 0:
        raise click.ClickException(f"helm failed:\n{(result.stderr or result.stdout).strip()}")
    if dry_run:
        click.echo(result.stdout)
        return

    status = _helm("status", release, "--namespace", namespace, "--output", "json", kube=kube)
    name = _get(values, "nameOverride") or (Path(chart).name if local else chart)
    service = _get(values, "fullnameOverride") or (release if name in release else f"{release}-{name}")
    if status.returncode == 0:
        info = json.loads(status.stdout)
        console.print(f"[green]Union is installed[/green] (release {release}, revision {info.get('version')}).")
    console.print(
        f"Values: {values_path} (pass it with -f to upgrade)\n"
        "Reach it with a port-forward, or expose the Service behind an authenticating proxy (see the onebox docs):\n"
        f"  kubectl -n {namespace} port-forward svc/{service} 8080:80\n"
        "  UI:       http://localhost:8080/v2\n"
        "  SDK/CLI:  endpoint dns:///localhost:8080, insecure: true, org: "
        f"{_get(values, 'organization', 'onebox')}\n"
        f"  Terms:    Union License, {LICENSE_URL}"
    )


# Self-hosted Base is onebox's public name; `flyte install onebox` keeps working.
install.add_command(install_onebox, name=SELFHOSTED_BASE_CHART)
