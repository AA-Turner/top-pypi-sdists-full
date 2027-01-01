"""Read-only Hub previews. Never persist the partial resolve step."""

import shutil
from datetime import UTC, datetime
from math import ceil
from pathlib import Path
from typing import Any

from lazaret_ml.config import Config, Settings
from lazaret_ml.guidance import missing_keys, setup_warnings, size
from lazaret_ml.hub.client import HubClient
from lazaret_ml.overview import destination, gpu_plan, machine_sizes, price, reuse, sandbox
from lazaret_ml.runs import RunState, Status
from lazaret_ml.steps.download import GB, files_to_download, size_refusal
from lazaret_ml.steps.resolve import resolve_metadata


def preview(run: RunState, settings: Settings, hub: HubClient, *, plan: bool) -> dict[str, Any]:
    config = settings.config
    info = resolve_metadata(run, config, settings.secrets, hub, datetime.now(UTC))
    checks = [
        {"name": c.name, "status": c.status.value, "detail": c.detail}
        for c in run.step("resolve").checks
    ]
    checks += [
        {"name": "setup", "status": "warning", "detail": line}
        for line in setup_warnings(config) + missing_keys(settings)
    ]
    report: dict[str, Any] = {
        "scope": "plan" if plan else "inspect",
        "model": run.source.repo_id,
        "revision": run.source.requested_revision,
        "commit": run.source.commit,
        "checks": checks,
        "deferred": [
            "remote code and configuration",
            "base verification",
            "scans and runtime checks",
        ],
    }
    if info is not None and run.source.commit:
        arch = info.config.get("architectures")
        architecture = arch[0] if isinstance(arch, list) and arch else info.config.get("model_type")
        report.update(
            architecture=architecture if isinstance(architecture, str) else None,
            license=info.license,
            safetensors_parameters=info.safetensors_parameters,
            gpu_provider=config.gpu_test.provider,
            declared_bases=list(info.base_models),
            python_files=sum(f.path.lower().endswith(".py") for f in info.files),
            repository_bytes=sum(f.size for f in info.files),
        )
        if plan:
            wanted, skipped = files_to_download(run, config)
            selected = {f.path for f in wanted}
            total = sum(f.size for f in wanted)
            folder = settings.config_path.parent / config.runs_dir
            refusal = size_refusal(total, config, folder)
            if info.base_models and refusal is None:
                checks.append(base_disk(total, config, folder))
            checks.append(
                {
                    "name": "download-budget",
                    "status": "failed" if refusal else "passed",
                    "detail": refusal.detail
                    if refusal
                    else "within download and local disk limits",
                }
            )
            offers = machine_sizes(settings)
            report.update(
                checks_on=sandbox(config, offers),
                download_bytes=total,
                download_limit_bytes=int(config.download.max_total_gb * GB),
                required_local_bytes=ceil(total * config.download.disk_factor),
                files_to_download=len(wanted),
                destination=destination(run, config),
                unscanned_files=[f.path for f in skipped],
                files=[
                    {
                        "path": f.path,
                        "bytes": f.size,
                        "kind": f.kind,
                        "action": "skip"
                        if f.path not in selected
                        else "scan-only"
                        if f.left_out
                        else "intake",
                    }
                    for f in run.files
                ],
            )
            if config.gpu_test.provider != "none":
                gpu = gpu_plan(run, settings, hub, reuse(offers))
                found = gpu.quote
                report["gpu_test"] = {
                    "detail": gpu.detail,
                    "machine": found.machine if found else None,
                    "region": found.region if found else None,
                    "gpus": found.config.gpus if found else None,
                    "needs_gb": round(found.need_gib, 1) if found else None,
                    "hourly_usd": found.hourly if found else None,
                    "max_usd": round(found.cost, 2) if found and found.cost else None,
                    "price": price(found) if found else None,
                }
    report["blocked"] = any(c["status"] == Status.FAILED.value for c in checks)
    return report


def render(report: dict[str, Any]) -> str:
    """The report as text: the answer first, then the model, the checks and the files."""
    ok = "No preflight blockers. Full intake required."
    rows = [("Result", "Blocked, see the failed checks" if report["blocked"] else ok)]
    rows += [("Model", report["model"]), ("Commit", report["commit"] or "unresolved")]
    if "architecture" in report:
        counts = report["safetensors_parameters"]
        parameters = ", ".join(f"{n:,} {dtype}" for dtype, n in counts.items())
        rows += [
            ("Architecture", report["architecture"] or "unknown"),
            ("Parameters", parameters or "unknown (no safetensors metadata)"),
            ("Base models", ", ".join(report["declared_bases"]) or "none declared"),
            ("Python files", str(report["python_files"])),
            ("Repository", size(report["repository_bytes"])),
        ]
    if "download_bytes" in report:
        count = report["files_to_download"]
        rows += [
            ("Download", f"{size(report['download_bytes'])} in {count} files"),
            ("Disk needed", size(report["required_local_bytes"])),
            ("Not scanned", f"{len(report['unscanned_files'])} left-out files"),
        ]
    if "checks_on" in report:
        rows.append(("Checks on", report["checks_on"]))
    if gpu := report.get("gpu_test"):
        rows.append(("GPU test", gpu["detail"]))
        if gpu["price"]:
            rows.append(("", f"needs about {gpu['needs_gb']:.0f} GB; {gpu['price']}"))
    elif "gpu_provider" in report:
        rows.append(("GPU test", report["gpu_provider"]))
    if "destination" in report:
        rows.append(("Stored at", report["destination"]))
    lines = [f"{label:<13} {value}" for label, value in rows]
    lines += ["", "Checks"]
    lines += [f"  {c['status']:<8} {c['name']:<16} {c['detail']}" for c in report["checks"]]
    lines.append(f"  {'later':<8} {', '.join(report['deferred'])}")
    if report.get("files"):
        lines += ["", "Files (largest first)"]
        for f in sorted(report["files"], key=lambda f: -f["bytes"]):
            lines.append(f"  {f['action']:<10} {size(f['bytes']):>10}  {f['path']}")
    return "\n".join("".join(ch if ch.isprintable() else "?" for ch in line) for line in lines)


def base_disk(total: int, config: Config, folder: Path) -> dict[str, str]:
    """Whether the disk also holds the base the weight diff downloads, up to
    weight_diff.max_base_gb. Only a warning: the base may be much smaller."""
    need = total * config.download.disk_factor + config.weight_diff.max_base_gb * GB
    while not folder.exists() and folder != folder.parent:
        folder = folder.parent
    try:
        free = shutil.disk_usage(folder).free
    except OSError as exc:
        return {"name": "base-disk", "status": "warning", "detail": f"cannot read free disk: {exc}"}
    if free < need:
        return {
            "name": "base-disk",
            "status": "warning",
            "detail": f"the model and a base of up to {config.weight_diff.max_base_gb:g} GB "
            f"(weight_diff.max_base_gb) need about {size(int(need))}, {size(free)} free at "
            f"{folder}; the weight diff fails if the base does not fit",
        }
    return {
        "name": "base-disk",
        "status": "passed",
        "detail": f"room for the model and a base of up to {config.weight_diff.max_base_gb:g} GB",
    }
