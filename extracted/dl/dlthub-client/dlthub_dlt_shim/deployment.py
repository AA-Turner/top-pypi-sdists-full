"""Deployment manifests, job refs and the packages of a workspace."""

# Python internals
from pathlib import Path
from typing import List, Optional, Tuple

# Other libraries
from dlt._workspace.deployment import (
    DEFAULT_DEPLOYMENT_MODULE,
    MANIFEST_ENGINE_VERSION,
    default_dashboard_manifest as _default_dashboard_manifest,
    generate_manifest_hash,
    match_triggers_with_selectors,
    parse_job_ref,
    resolve_job_ref,
)
from dlt._workspace.deployment._run_helpers import (
    load_manifest_with_warnings,
    promote_deployment_arg,
    resolve_selector,
    select_single_job,
)
from dlt._workspace.deployment._run_typing import TRunBannerInfo
from dlt._workspace.deployment._run_views import pick_one_job, print_run_banner
from dlt._workspace.deployment._trigger_helpers import humanize_trigger, is_selector
from dlt._workspace.deployment.exceptions import (
    AmbiguousJobRef,
    AmbiguousJobSelector,
    InvalidJobRef,
    JobRefNotFound,
    ManifestImportError,
)
from dlt._workspace.deployment.file_selector import (
    ConfigurationFileSelector,
    WorkspaceFileSelector,
)
from dlt._workspace.deployment.package_builder import PackageBuilder
from dlt._workspace.deployment.requirements import (
    WorkspaceRequirementsError,
    export_workspace_requirements,
    save_requirements,
)
from dlt._workspace.deployment.typing import (
    TJobRef,
    TJobsDeploymentManifest,
    TTrigger,
    TWorkspaceRequirementsManifest,
)

# Current package
from dlthub_dlt_shim import HAS_ENVIRONMENTS
from dlthub_dlt_shim.workspace import WorkspaceRunContext

if HAS_ENVIRONMENTS:
    # Other libraries
    from dlt._workspace.environment import (
        get_deployment_module_for_env,
        select_environment,
    )


def get_deployment_module() -> str:
    """Return the deployment module of the current environment.

    On dlt before 1.33, it is `__deployment__`.
    """
    if HAS_ENVIRONMENTS:
        return get_deployment_module_for_env(select_environment())
    return DEFAULT_DEPLOYMENT_MODULE


def load_manifest(
    name_or_path: Optional[str], use_all: bool = True
) -> Tuple[TJobsDeploymentManifest, str, List[str]]:
    """Return the deployment manifest of `name_or_path` for the current environment.

    The result also carries the hash of the deployment manifest and the warnings of its
    generation. A `None` `name_or_path` selects the deployment module of the
    environment. When that module is missing, dlt names it in the error. dlt gives
    every job the profile of the environment that it runs with.
    """
    if HAS_ENVIRONMENTS:
        return load_manifest_with_warnings(
            name_or_path, select_environment(), use_all=use_all
        )
    return load_manifest_with_warnings(
        name_or_path or DEFAULT_DEPLOYMENT_MODULE, use_all=use_all
    )


def default_dashboard_manifest() -> TJobsDeploymentManifest:
    """Return the deployment manifest that holds only the workspace dashboard.

    The deployment manifest is for the current environment. It holds no job when the
    environment deploys no dashboard.
    """
    if HAS_ENVIRONMENTS:
        return _default_dashboard_manifest(select_environment())
    return _default_dashboard_manifest()


def create_configuration_file_selector(
    ctx: WorkspaceRunContext,
) -> ConfigurationFileSelector:
    """Return the selector of the configuration files.

    It selects the shared settings files and the settings files of the profiles of the
    current environment. On dlt before 1.33, it selects the settings files of every
    profile that is not local.
    """
    if HAS_ENVIRONMENTS:
        return ConfigurationFileSelector(ctx, select_environment())
    return ConfigurationFileSelector(ctx)


def warn_missing_profiles() -> List[str]:
    """Return warnings about the profiles that a deployment needs.

    On dlt 1.33 and later, the generation of the deployment manifest gives these
    warnings, so this function returns none.
    """
    if not HAS_ENVIRONMENTS:
        # Other libraries
        from dlt._workspace.deployment._run_helpers import (
            warn_missing_profiles as _warn_missing_profiles,
        )

        return list(_warn_missing_profiles())
    return []


def export_workspace_requirements_with_warnings(
    workspace_root: Path,
) -> Tuple[TWorkspaceRequirementsManifest, List[str]]:
    """Return the requirements of the workspace and the warnings of their export.

    On dlt before 1.33, the export returns no warnings.
    """
    if HAS_ENVIRONMENTS:
        # Other libraries
        from dlt._workspace.deployment.requirements import (
            export_workspace_requirements_with_warnings as _export_with_warnings,
        )

        return _export_with_warnings(workspace_root)
    return export_workspace_requirements(workspace_root), []


__all__ = [
    "MANIFEST_ENGINE_VERSION",
    "AmbiguousJobRef",
    "AmbiguousJobSelector",
    "InvalidJobRef",
    "JobRefNotFound",
    "ManifestImportError",
    "PackageBuilder",
    "TJobRef",
    "TJobsDeploymentManifest",
    "TRunBannerInfo",
    "TTrigger",
    "TWorkspaceRequirementsManifest",
    "WorkspaceFileSelector",
    "WorkspaceRequirementsError",
    "create_configuration_file_selector",
    "default_dashboard_manifest",
    "export_workspace_requirements",
    "export_workspace_requirements_with_warnings",
    "generate_manifest_hash",
    "get_deployment_module",
    "humanize_trigger",
    "is_selector",
    "load_manifest",
    "match_triggers_with_selectors",
    "parse_job_ref",
    "pick_one_job",
    "print_run_banner",
    "promote_deployment_arg",
    "resolve_job_ref",
    "resolve_selector",
    "save_requirements",
    "select_single_job",
    "warn_missing_profiles",
]
