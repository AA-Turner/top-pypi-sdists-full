import json
import re
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import (
    Any,
    Dict,
    List,
    Optional,
)
from urllib.parse import quote, urljoin

import click
import requests
from dataclasses_json import (
    DataClassJsonMixin,
    Undefined,
    dataclass_json,
)
from pycarlo.core import (
    Client,
    Mutation,
    Query,
)
from pycarlo.lib.schema import GenericScalar
from sgqlc.types import Variable
from tabulate import tabulate

from montecarlodata import settings
from montecarlodata.agents.fields import (
    AWS,
    AWS_ASSUMABLE_ROLE,
    AZURE_FUNCTION_APP_KEY,
    AZURE_FUNCTION_SERVICE_PRINCIPAL,
    AZURE_STORAGE_ACCOUNT_KEYS,
    AZURE_STORAGE_SERVICE_PRINCIPAL,
    GCP_JSON_SERVICE_ACCOUNT_KEY,
    OAUTH2_CLIENT_CREDENTIALS,
    OAUTH2_PASSWORD,
    REMOTE_AGENT,
)
from montecarlodata.common.common import ConditionalDictionary, read_as_base64, read_as_json_string
from montecarlodata.common.user import UserService
from montecarlodata.config import Config
from montecarlodata.errors import complain_and_abort, manage_errors

DOCKER_TAGS_REQUEST_PAGE_SIZE = 50
DEFAULT_TAGS_PAGE_SIZE = 10
DOCKER_HUB_TAGS_BASE_URL = "https://hub.docker.com/v2/namespaces/"
DOCKER_HUB_REQUEST_TIMEOUT_SECONDS = 15
# Image variants the backend may append to a bare version tag (monolith `_get_image`).
IMAGE_VARIANTS = ("cloudrun", "azure", "lambda", "generic")

# Adapted from https://docs.aws.amazon.com/lambda/latest/dg/API_Invoke.html#API_Invoke_RequestSyntax
LAMBDA_ARN_REGEX = re.compile(
    r"^arn:(aws[a-zA-Z-]*)?:lambda:([a-z]{2}(-gov)?-[a-z]+-\d{1}):(\d{12}):function:"
    r"([a-zA-Z0-9-_\.]+)(:(\$LATEST|[a-zA-Z0-9-_]+))?$"
)
LAMBDA_ARN_REGEX_GROUP_REGION = 2
LAMBDA_ARN_REGEX_GROUP_ACCOUNT_ID = 4


@dataclass_json(undefined=Undefined.EXCLUDE)
@dataclass()
class DockerTag(DataClassJsonMixin):
    name: str
    last_updated: str


@dataclass_json(undefined=Undefined.EXCLUDE)
@dataclass()
class DockerTagsResult(DataClassJsonMixin):
    results: List[DockerTag]


class AgentService:
    _AGENT_FRIENDLY_HEADERS = [
        "Agent ID",
        "Agent Type / Platform",
        "DC ID",
        "Endpoint",
        "Version",
        "Last updated (UTC)",
        "Active",
    ]

    def __init__(
        self,
        config: Config,
        mc_client: Client,
        command_name: str,
        user_service: Optional[UserService] = None,
    ):
        self._abort_on_error = True
        self._mc_client = mc_client
        self._command_name = command_name
        self._user_service = user_service or UserService(
            config=config,
            command_name=self._command_name,
        )
        self._image_org = config.mcd_agent_image_org
        self._image_repo = config.mcd_agent_image_repo
        self._image_name = f"{config.mcd_agent_image_host}/{self._image_org}/{self._image_repo}"

    @property
    def _ecr_image_name(self) -> str:
        if self._image_name.endswith("/pre-release-agent"):
            return "404798114945.dkr.ecr.*.amazonaws.com/mcd-pre-release-agent"
        return "752656882040.dkr.ecr.*.amazonaws.com/mcd-agent"

    @manage_errors
    def create_agent(self, agent_type, platform, storage, auth_type, endpoint, **kwargs) -> None:
        """
        Register an agent by validating connection and creating an AgentModel in the monolith.
        """

        dry_run = kwargs.get("dry_run", False)
        # Pycarlo inlines None values as the literal `null` in the GraphQL
        # document, which is a syntax error — only include keys with a value.
        agent_request: Dict[str, Any] = {
            "agent_type": agent_type,
            "storage_type": storage,
            "platform": platform,
            "auth_type": auth_type,
            "dry_run": dry_run,
        }
        if endpoint:
            agent_request["endpoint"] = endpoint

        if kwargs.get("dc_id"):
            agent_request["data_collector_id"] = kwargs["dc_id"]

        if kwargs.get("agent_id"):
            agent_request["agent_id"] = kwargs["agent_id"]

        aws_region: Optional[str] = None
        if platform == AWS and agent_type == REMOTE_AGENT and endpoint:
            matches = LAMBDA_ARN_REGEX.match(endpoint)
            if matches:
                aws_region = matches.group(LAMBDA_ARN_REGEX_GROUP_REGION)
        if auth_type == GCP_JSON_SERVICE_ACCOUNT_KEY:
            agent_request["credentials"] = read_as_json_string(kwargs["key_file"])
        elif auth_type == AWS_ASSUMABLE_ROLE:
            # IAM ExternalId is generated server-side after registration
            # via generate_agent_aws_external_id — see ensure_aws_external_id
            # below. The customer pins the returned value in their IAM role
            # trust policy before enabling the agent
            # (https://docs.aws.amazon.com/IAM/latest/UserGuide/confused-deputy.html).
            # On first registration the customer can omit --assumable-role to
            # register a stub; the role is supplied on the follow-up call.
            if kwargs.get("assumable_role"):
                creds = {"aws_assumable_role": kwargs["assumable_role"]}
                if aws_region:
                    creds["aws_region"] = aws_region
                agent_request["credentials"] = json.dumps(creds)
        elif auth_type == AZURE_STORAGE_ACCOUNT_KEYS:
            creds = {"azure_connection_string": kwargs["connection_string"]}
            agent_request["credentials"] = json.dumps(creds)
        elif auth_type == AZURE_STORAGE_SERVICE_PRINCIPAL:
            creds = {
                "tenant_id": kwargs["tenant_id"],
                "client_id": kwargs["client_id"],
                "client_secret": kwargs["client_secret"],
                "account_url": kwargs["account_url"],
            }
            agent_request["credentials"] = json.dumps(creds)
        elif auth_type == AZURE_FUNCTION_APP_KEY:
            creds = {"app_key": kwargs["app_key"]}
            agent_request["credentials"] = json.dumps(creds)
        elif auth_type == AZURE_FUNCTION_SERVICE_PRINCIPAL:
            creds = {
                "tenant_id": kwargs["sp_tenant_id"],
                "client_id": kwargs["sp_client_id"],
                "client_secret": kwargs["sp_client_secret"],
                "audience": kwargs["sp_audience"],
            }
            agent_request["credentials"] = json.dumps(creds)
        elif auth_type == OAUTH2_CLIENT_CREDENTIALS:
            creds = {
                "auth_url": kwargs["auth_url"],
                "client_id": kwargs["client_id"],
                "client_secret": kwargs["client_secret"],
            }
            agent_request["credentials"] = json.dumps(creds)
        elif auth_type == OAUTH2_PASSWORD:
            creds = {
                "auth_url": kwargs["auth_url"],
                "username": kwargs["username"],
                "password": kwargs["password"],
                "client_id": kwargs["client_id"],
                "client_secret": kwargs["client_secret"],
            }
            agent_request["credentials"] = json.dumps(creds)

        # append base64 encoded mTLS certs to credentials if provided
        if kwargs.get("client_certificate") and kwargs.get("private_key"):
            creds = json.loads(agent_request.get("credentials", "{}"))
            creds["client_certificate"] = read_as_base64(kwargs["client_certificate"]).decode(
                "utf-8"
            )
            creds["private_key"] = read_as_base64(kwargs["private_key"]).decode("utf-8")
            agent_request["credentials"] = json.dumps(creds)

        mutation = Mutation()
        # the trailing call to __fields__ is needed to force selection of all possible fields
        mutation.create_or_update_agent(**agent_request).__fields__()
        result = self._mc_client(mutation).create_or_update_agent

        self._validate_response(result.validation_result)

        if result.agent_id is not None:
            is_first_registration = not kwargs.get("agent_id")
            # The backend auto-enables on stub completion (YET-1092); surface
            # that to the customer so they don't think they need to call
            # `agents enable` themselves.
            if not is_first_registration and getattr(result, "auto_enabled", False):
                click.echo(f"Agent updated and enabled!\nAgentId: {result.agent_id}")
            else:
                click.echo(f"Agent successfully registered!\nAgentId: {result.agent_id}")
            if is_first_registration and platform == AWS and auth_type == AWS_ASSUMABLE_ROLE:
                self._ensure_aws_external_id(agent_id=str(result.agent_id), agent_type=agent_type)
        elif dry_run:
            if result.validation_result.success:
                click.echo("Dry run completed successfully!")
            else:
                complain_and_abort("Dry run failed.")
        else:
            complain_and_abort("Failed to register agent.")

    def _ensure_aws_external_id(self, agent_id: str, agent_type: str) -> None:
        """
        Read or mint the IAM ExternalId for a freshly registered AWS agent
        and print it with next-step instructions. Idempotent: re-running
        registration with --agent-id keeps an existing ExternalId in place,
        so a transient mint failure can be recovered by re-registering.
        """
        existing = self._get_aws_external_id(agent_id)
        if existing:
            external_id = existing
            note = "Existing ExternalId preserved (no rotation)."
        else:
            external_id = self._generate_aws_external_id(agent_id)
            note = "ExternalId generated."
        if agent_type == REMOTE_AGENT:
            register_command = "register-aws-agent"
            resource_flags = "--assumable-role <ROLE_ARN> --lambda-arn <LAMBDA_ARN>"
            resources = "IAM role and the agent Lambda function"
        else:
            register_command = "register-s3-store"
            resource_flags = "--assumable-role <ROLE_ARN> --bucket-name <BUCKET_NAME>"
            resources = "IAM role and S3 bucket"
        click.echo("")
        click.echo(note)
        click.echo(f"AWS ExternalId: {external_id}")
        click.echo("")
        click.echo("Next steps:")
        click.echo(
            "  1. Configure your IAM role trust policy to require this ExternalId "
            "(sts:ExternalId condition)."
        )
        click.echo(f"  2. Deploy your {resources}.")
        click.echo(
            f"  3. Run `montecarlo agents {register_command} --agent-id {agent_id} "
            f"{resource_flags}` to complete the registration. The agent is "
            f"enabled automatically once everything is in place."
        )

    def _get_aws_external_id(self, agent_id: str) -> Optional[str]:
        query = Query()
        query.get_agent_aws_external_id(agent_id=agent_id).__fields__()
        result = self._mc_client(query).get_agent_aws_external_id
        return result.external_id if result else None  # type: ignore

    def _generate_aws_external_id(self, agent_id: str) -> str:
        mutation = Mutation()
        mutation.generate_agent_aws_external_id(agent_id=agent_id).__fields__()
        result = self._mc_client(mutation).generate_agent_aws_external_id
        return result.result.external_id  # type: ignore

    @manage_errors
    def rotate_aws_external_id(self, agent_id: str, no_prompt: bool = False) -> None:
        """
        Rotate the IAM ExternalId for an AWS assume-role agent. The agent
        will fail to assume the customer role until the new value is pinned
        in the role's trust policy.
        """
        if not no_prompt:
            click.confirm(
                f"This will rotate the ExternalId for AWS agent {agent_id}. The agent will "
                "fail to assume the customer role until you update the IAM role trust policy "
                "with the new value. Continue?",
                abort=True,
            )
        external_id = self._generate_aws_external_id(agent_id)
        click.echo("")
        click.echo("ExternalId rotated.")
        click.echo(f"AWS ExternalId: {external_id}")
        click.echo("")
        click.echo("Next steps:")
        click.echo(
            "  1. Configure your IAM role trust policy to require this ExternalId "
            "(sts:ExternalId condition)."
        )
        click.echo(
            f"  2. Once the role is updated, verify reachability: "
            f"`montecarlo agents enable --agent-id {agent_id} --dry-run`."
        )

    @manage_errors
    def set_agent_enabled(self, agent_id: str, enabled: bool, dry_run: bool = False) -> None:
        """
        Enable or disable an agent. With dry_run=True the precondition and
        reachability checks run but the agent's enabled state is not changed.
        """
        mutation = Mutation()
        mutation.update_agent_enabled(
            agent_id=agent_id, enabled=enabled, dry_run=dry_run
        ).__fields__()
        result = self._mc_client(mutation).update_agent_enabled

        if enabled and result.validation_result is not None:
            self._validate_response(result.validation_result)
            if not result.validation_result.success:
                if dry_run:
                    complain_and_abort("Dry run failed: reachability check did not succeed.")
                complain_and_abort("Failed to enable agent: reachability check failed.")

        if dry_run:
            click.echo(
                f"Dry run completed successfully. Agent {agent_id} would be "
                f"{'enabled' if enabled else 'disabled'}."
            )
            return

        click.echo(f"Agent {agent_id} {'enabled' if enabled else 'disabled'}.")

    @manage_errors
    def delete_agent(self, agent_id) -> None:
        """
        Deregister an Agent (deletes AgentModel from monolith)
        """
        variables = dict(agent_id=agent_id)

        mutation = Mutation()
        mutation.delete_agent(**variables)
        result = self._mc_client(mutation).delete_agent

        if result.success:
            click.echo(f"Agent {agent_id} deregistered.")
        else:
            complain_and_abort("Failed to deregister agent.")

    @manage_errors
    def echo_agents(
        self,
        show_inactive: bool = False,
        headers: str = "firstrow",
        table_format: str = "fancy_grid",
    ):
        """
        Display agents in an easy-to-read table.
        """

        table = [self._AGENT_FRIENDLY_HEADERS]
        for agent in self._user_service.agents:
            is_active = not agent.get("isDeleted")
            if not show_inactive and not is_active:
                continue
            full_type = f"{agent.get('agentType', '')} / {agent.get('platform', '')}"
            last_updated = (
                datetime.fromisoformat(
                    agent.get(
                        "lastUpdatedTime",
                    )  # type: ignore
                ).strftime("%Y-%m-%d %H:%M:%S")
                if agent.get("lastUpdatedTime")
                else "-"
            )

            table += [
                [
                    agent.get("uuid") or "",
                    full_type,
                    agent.get("dc_id") or "",
                    agent.get("endpoint") or "",
                    agent.get("imageVersion") or "-",
                    last_updated,
                    is_active,
                ]
            ]

        # If the account has no agents, add 1 line of empty values so tabulate() creates a pretty
        # empty table
        if len(table) == 1:
            table += ["" for _ in self._AGENT_FRIENDLY_HEADERS]

        click.echo(tabulate(table, headers=headers, tablefmt=table_format, maxcolwidths=100))

    @staticmethod
    def _validate_response(validation_result):
        output = {}

        if validation_result.errors:
            errors = []
            for error in validation_result.errors:
                error_output = dict(
                    message=error.friendly_message or "",
                    cause=error.cause or "",
                    resolution=error.resolution or "",
                )
                if settings.MCD_VERBOSE_ERRORS and error.stack_trace:
                    stack_trace_filename = f"mcd_error_trace_{uuid.uuid4()}.txt"
                    with open(stack_trace_filename, "w") as stack_trace_file:
                        stack_trace_file.write(f"-----------\n{error.stack_trace}\n")
                    error_output["stack_trace"] = f"Stack trace written to {stack_trace_filename}"

                errors.append(error_output)
            output["errors"] = errors
        if validation_result.warnings:
            output["warnings"] = [
                dict(
                    message=warning.friendly_message or "",
                    cause=warning.cause or "",
                    resolution=warning.resolution or "",
                )
                for warning in validation_result.warnings
            ]

        # If there are any errors or warnings returned, display them
        if "errors" in output or "warnings" in output:
            click.echo(json.dumps(output, indent=4))

    @manage_errors
    def check_agent_health(self, agent_id):
        variables = dict(agent_id=agent_id)
        agent = self._user_service.get_agent(agent_id)
        if agent.get("agentType") != "REMOTE_AGENT":  # type: ignore
            storage_query = Query()
            storage_query.test_data_store_reachability(**variables)
            storage_result = self._mc_client(
                storage_query,
                idempotent_request_id=str(uuid.uuid4()),
                timeout_in_seconds=40,  # let Monolith timeout first
            ).test_data_store_reachability

            if not storage_result.success:
                return self._validate_response(storage_result)
            return click.echo("Agent health check succeeded!")
        else:
            variables["validation_name"] = "validate_agent_reachability"
            agent_reachability_query = Query()
            agent_reachability_query.test_agent_reachability(**variables)
            agent_reachability_result = self._mc_client(
                agent_reachability_query,
                idempotent_request_id=str(uuid.uuid4()),
                timeout_in_seconds=40,  # let Monolith timeout first
            ).test_agent_reachability

            if not agent_reachability_result.success:
                return self._validate_response(agent_reachability_result)

            variables["validation_name"] = "validate_storage_access"
            agent_storage_query = Query()
            agent_storage_query.test_agent_reachability(**variables)
            agent_storage_result = self._mc_client(
                agent_storage_query,
                idempotent_request_id=str(uuid.uuid4()),
                timeout_in_seconds=40,  # let Monolith timeout first
            ).test_agent_reachability

            if not agent_storage_result.success:
                return self._validate_response(agent_storage_result)

            if agent_reachability_result.additional_data.returned_data:
                click.echo(
                    json.dumps(
                        agent_reachability_result.additional_data.returned_data,
                        indent=4,
                    )
                )
            return click.echo("Agent health check succeeded!")

    @manage_errors
    def upgrade_agent(self, parameters: Optional[Dict] = None, **kwargs):
        image = self._choose_image(**kwargs)
        click.echo(f"Upgrading agent with image '{image}'")
        variables = {
            "agent_id": kwargs["agent_id"],
            "image": image,
            "parameters": Variable("parameters"),
        }

        mutation = Mutation(parameters=GenericScalar)
        mutation.upgrade_agent(**variables)
        result = self._mc_client(
            mutation,
            variables={
                "parameters": parameters,
            },
            idempotent_request_id=str(uuid.uuid4()),
            timeout_in_seconds=40,  # let Monolith timeout first
        ).upgrade_agent

        click.echo("Upgrade succeeded!")
        if result.upgrade_result:
            click.echo(json.dumps(result.upgrade_result, indent=4))

    @manage_errors
    def echo_operation_logs(self, **kwargs):
        parameters = ConditionalDictionary(lambda x: x is not None)
        parameters.update(kwargs)  # don't send null values
        logs_query = Query()
        logs_query.get_agent_operation_logs(**parameters)
        result = self._mc_client(
            logs_query,
            idempotent_request_id=str(uuid.uuid4()),
            timeout_in_seconds=40,  # let Monolith timeout first
        )
        logs_results = result.get_agent_operation_logs

        events = [
            {
                "timestamp": event.timestamp,
                "commands": event.payload.get("commands") if event.payload else {},  # type: ignore
                "operation_name": (event.payload.get("operation_name") if event.payload else None),  # type: ignore
                "trace_id": event.payload.get("trace_id") if event.payload else None,  # type: ignore
            }
            for event in logs_results
        ]
        click.echo(json.dumps(events, indent=4))

    @manage_errors
    def echo_aws_upgrade_logs(self, start_time: Optional[str], **kwargs):
        parameters = ConditionalDictionary(lambda x: x is not None)
        parameters["start_time"] = (
            start_time
            or (datetime.now() - timedelta(hours=12)).astimezone(timezone.utc).isoformat()
        )
        parameters.update(kwargs)  # don't send null values
        query = Query()
        query.get_aws_agent_upgrade_logs(**parameters)
        result = self._mc_client(
            query,
            idempotent_request_id=str(uuid.uuid4()),
            timeout_in_seconds=40,  # let Monolith timeout first
        )
        results = result.get_aws_agent_upgrade_logs

        events = [
            {
                "timestamp": event.timestamp,
                "logical_resource_id": event.logical_resource_id,
                "resource_status": event.resource_status,
                "resource_status_reason": event.resource_status_reason,
                "resource_type": event.resource_type,
            }
            for event in results
        ]
        click.echo(json.dumps(events, indent=4))

    @manage_errors
    def echo_aws_template(self, **kwargs):
        infra_details = self._get_aws_infra_details(**kwargs)
        click.echo(infra_details.get("template"))

    @manage_errors
    def echo_aws_template_parameters(self, **kwargs):
        infra_details = self._get_aws_infra_details(**kwargs)
        parameters = infra_details.get("parameters")
        click.echo(json.dumps(parameters, indent=4))

    def _get_aws_infra_details(self, **kwargs) -> Dict:
        parameters = ConditionalDictionary(lambda x: x is not None)
        parameters.update(kwargs)  # don't send null values
        query = Query()
        query.get_aws_agent_infra_details(**parameters)
        result = self._mc_client(
            query,
            idempotent_request_id=str(uuid.uuid4()),
            timeout_in_seconds=40,  # let Monolith timeout first
        )
        result = result.get_aws_agent_infra_details
        return {
            "template": result.template,
            "parameters": result.parameters,
        }

    def _choose_image(self, agent_id: str, image_tag: str | None = None) -> str:
        platform = self._user_service.get_agent(agent_id).get("platform")  # type: ignore

        if not image_tag:
            image_tag = self._get_recent_versions(platform)[0]  # type: ignore
        else:
            # Never prompt for another tag here: this command runs in CI, where a prompt nobody
            # can answer hangs the job silently.
            self._check_tag(image_tag, platform)

        if platform == "AWS":
            if image_tag.endswith("-lambda"):
                image_tag = image_tag[: -len("-lambda")]
            return f"{self._ecr_image_name}:{image_tag}"
        return f"{self._image_name}:{image_tag}"

    def _check_tag(self, image_tag: str, platform: str | None) -> None:
        """
        Abort if Docker Hub says the tag does not exist. Any other failure to check it (rate limit,
        server error, network error) is only a warning: the backend checks the image again before
        upgrading and rejects one that does not exist.

        The backend appends the platform variant to a bare version (1.14.7 -> 1.14.7-cloudrun), so
        those forms are checked too. Every variant is tried, not only the one for this platform,
        so that a platform this CLI maps differently from the backend is never rejected here.
        """
        variant = self._image_variant(platform)
        candidates = [image_tag] + [
            f"{image_tag}-{suffix}"
            for suffix in dict.fromkeys([variant, *IMAGE_VARIANTS])
            if not image_tag.endswith(f"-{suffix}")
        ]
        repository = f"{self._image_org}/{self._image_repo}"
        image_path = f"{self._image_org}/repositories/{self._image_repo}"
        for candidate in candidates:
            url = urljoin(
                DOCKER_HUB_TAGS_BASE_URL, f"{image_path}/tags/{quote(candidate, safe='')}"
            )
            try:
                response = requests.head(url=url, timeout=DOCKER_HUB_REQUEST_TIMEOUT_SECONDS)
            except requests.exceptions.RequestException as error:
                reason = f"{type(error).__name__}: {error}"
            else:
                if response.status_code == 200:
                    return
                if response.status_code == 404:
                    continue
                reason = f"HTTP {response.status_code}"
            click.echo(
                f"Warning - could not verify image tag '{candidate}' in Docker Hub repository "
                f"'{repository}' ({reason}). Continuing; Monte Carlo validates the image "
                "before upgrading.",
                err=True,
            )
            return
        checked = ", ".join(f"'{candidate}'" for candidate in candidates)
        complain_and_abort(
            f"Image tag '{image_tag}' does not exist in Docker Hub repository '{repository}' "
            f"(HTTP 404 for {checked}). Pass an existing tag with --image-tag, "
            "or omit it to use the latest one."
        )

    @staticmethod
    def _image_variant(platform: str | None) -> str:
        if platform == "GCP":
            return "cloudrun"
        if platform == "AZURE":
            return "azure"
        if platform == "AWS":
            return "lambda"
        return "generic"

    def _get_recent_versions(self, platform: str) -> List[str]:
        image_path = f"{self._image_org}/repositories/{self._image_repo}"
        url = urljoin(
            DOCKER_HUB_TAGS_BASE_URL,
            f"{image_path}/tags?page_size={DOCKER_TAGS_REQUEST_PAGE_SIZE}&page=1",
        )
        response = requests.get(url=url, timeout=DOCKER_HUB_REQUEST_TIMEOUT_SECONDS)
        response.raise_for_status()
        payload: DockerTagsResult = DockerTagsResult.from_json(response.text)
        image_variant = self._image_variant(platform)
        click.echo(f"Defaulting to {image_variant} image variants because platform is {platform}")
        payload.results = list(
            filter(
                lambda t: image_variant in t.name and "latest" not in t.name,
                payload.results,
            )
        )[:DEFAULT_TAGS_PAGE_SIZE]
        payload.results.sort(key=lambda t: t.last_updated, reverse=True)
        if not payload.results:
            complain_and_abort(
                f"No image tags found for the {image_variant} variant in Docker Hub repository "
                f"'{self._image_org}/{self._image_repo}'. Pass one with --image-tag."
            )
        return [tag.name for tag in payload.results]
