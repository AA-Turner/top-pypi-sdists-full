from typing import Optional

import click
import yaml

from anyscale.cli_logger import BlockLogger
from anyscale.cloud_utils import (
    get_cloud_id_and_name,
    get_organization_default_cloud,
)
from anyscale.commands.doc_metadata import command_metadata, CommandExample, ReleaseStatus
from anyscale.commands.util import AnyscaleCommand
from anyscale.controllers.kuberay_workload_controller import KuberayWorkloadController


log = BlockLogger()


def resolve_cloud_id(
    controller: KuberayWorkloadController,
    *,
    cloud: Optional[str],
    cloud_id: Optional[str],
    flag_hint: str = "--cloud/--cloud-id",
) -> str:
    """The named cloud, else the organization's default (`anyscale cloud set-default`)."""
    if cloud or cloud_id:
        resolved_cloud_id, _ = get_cloud_id_and_name(
            controller.api_client,
            cloud_id=cloud_id,
            cloud_name=cloud,
        )
        return resolved_cloud_id
    default_cloud_name = get_organization_default_cloud(controller.api_client)
    if not default_cloud_name:
        raise click.ClickException(
            "No cloud specified and no organization default cloud is set. "
            f"Pass {flag_hint}, or set a default with "
            "`anyscale cloud set-default <cloud>`."
        )
    resolved_cloud_id, _ = get_cloud_id_and_name(
        controller.api_client,
        cloud_name=default_cloud_name,
    )
    log.info(f"Using organization default cloud '{default_cloud_name}'.")
    return resolved_cloud_id


@command_metadata(
    status=ReleaseStatus.BETA,
    since="0.0.0",
    examples=[
        CommandExample(
            description="Create a service from a RayService, or roll out its next version.",
            command="anyscale apply -f rayservice.yaml --cloud my-cloud",
        ),
        CommandExample(
            description="Run a RayJob.",
            command="anyscale apply -f rayjob.yaml --cloud my-cloud",
        ),
    ],
)
@click.command(
    name="apply",
    cls=AnyscaleCommand,
    short_help="Submit a KubeRay RayJob, RayCluster or RayService.",
)
@click.option(
    "-f",
    "--file",
    "file",
    required=True,
    type=str,
    help="Path to a YAML file containing the KubeRay CR to run: a RayJob, a RayCluster or a "
    "RayService.",
)
@click.option(
    "--cloud",
    required=False,
    default=None,
    type=str,
    help="Name of the Anyscale cloud to run the workload on. Defaults to the organization's "
    "default cloud.",
)
@click.option(
    "--cloud-id",
    required=False,
    default=None,
    type=str,
    help="ID of the Anyscale cloud to run the workload on (alternative to --cloud).",
)
@click.option(
    "--project-id",
    required=False,
    default=None,
    type=str,
    help="ID of the project to run the workload under. Defaults to the cloud's default project.",
)
@click.option(
    "-n",
    "--name",
    required=False,
    default=None,
    type=str,
    help="Name for the workload, which for a RayService is the service name. Defaults to the "
    "CR's metadata.name.",
)
@click.option(
    "--priority",
    required=False,
    default=None,
    type=click.IntRange(0, 1000),
    help=(
        "Scheduling priority from 0 to 1000. Higher-priority workloads are admitted first, "
        "ahead of your organization's other queued workloads. Unset ranks as 0."
    ),
)
# Hidden until the platform can patch a running RayService: the server refuses it until then.
@click.option(
    "--in-place",
    "in_place",
    is_flag=True,
    default=False,
    hidden=True,
    help=(
        "RayService only: update the running service's Serve config in place instead of "
        "rolling out a new version. Only spec.serveConfigV2 may change."
    ),
)
def apply(
    file: str,
    cloud: Optional[str],
    cloud_id: Optional[str],
    project_id: Optional[str],
    name: Optional[str],
    priority: Optional[int],
    in_place: bool,
) -> None:
    """Submit a KubeRay workload defined in a YAML file to run on Anyscale.

    Reads one KubeRay custom resource from the file and submits it to the target cloud:
    a RayJob runs as a job, a RayCluster annotated anyscale.com/workspace: "true" as a
    workspace, and a RayService as a service. Applying a RayService again under the same
    name rolls out a new version of that service. The platform schedules the workload and
    dispatches it onto the cloud's KubeRay cluster.
    """
    try:
        with open(file) as f:
            spec = yaml.safe_load(f)
    except OSError as e:
        raise click.ClickException(f"Could not read file '{file}': {e}")
    except yaml.YAMLError as e:
        raise click.ClickException(f"'{file}' is not valid YAML: {e}")
    if not isinstance(spec, dict):
        raise click.ClickException(f"'{file}' must contain a single KubeRay CR (a YAML mapping).")

    controller = KuberayWorkloadController()
    resolved_cloud_id = resolve_cloud_id(controller, cloud=cloud, cloud_id=cloud_id)

    response = controller.apply(
        spec=spec,
        cloud_id=resolved_cloud_id,
        project_id=project_id,
        name=name,
        priority=priority,
        in_place=in_place,
    )
    log.info(
        f"Submitted {response.workload_type} '{response.name}' "
        f"(id: {response.workload_id}, state: {response.state})."
    )
