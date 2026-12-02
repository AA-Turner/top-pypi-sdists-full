import argparse
import json
from datetime import datetime
from typing import assert_never

from dateutil import parser as date_parser, tz
from opentelemetry.trace import get_current_span
from tabulate import tabulate

from uncountable.core.environment import get_local_admin_server_port
from uncountable.integration.db.connect import IntegrationDBService, create_db_engine
from uncountable.integration.queue_runner.command_server.command_client import (
    send_job_cancellation_message,
    send_job_queue_message,
    send_list_queued_jobs_message,
    send_provision_webhook_message,
    send_retry_job_message,
)
from uncountable.integration.queue_runner.command_server.types import (
    CommandCancelJobStatus,
)
from uncountable.integration.queue_runner.datastore import create_datastore
from uncountable.integration.telemetry import Logger
from uncountable.types import queued_job_t


def register_enqueue_job_parser(
    sub_parser_manager: "argparse._SubParsersAction[argparse.ArgumentParser]",
    parents: list[argparse.ArgumentParser],
) -> None:
    run_parser = sub_parser_manager.add_parser(
        "run",
        parents=parents,
        help="Process a job with a given host and job ID",
        description="Process a job with a given host and job ID",
    )
    run_parser.add_argument("job_id", type=str, help="The ID of the job to process")
    run_parser.add_argument(
        "--payload", type=str, help="JSON payload for webhook invocation context"
    )

    def _handle_enqueue_job(args: argparse.Namespace) -> None:
        invocation_context: queued_job_t.InvocationContext

        if args.payload is not None:
            try:
                webhook_payload = json.loads(args.payload)
                invocation_context = queued_job_t.InvocationContextWebhook(
                    webhook_payload=webhook_payload
                )
            except json.JSONDecodeError as e:
                raise ValueError(f"Invalid JSON payload: {e}") from e
        else:
            invocation_context = queued_job_t.InvocationContextManual()

        send_job_queue_message(
            job_ref_name=args.job_id,
            payload=queued_job_t.QueuedJobPayload(
                invocation_context=invocation_context
            ),
            host=args.host,
            port=get_local_admin_server_port(),
        )

    run_parser.set_defaults(func=_handle_enqueue_job)


def register_cancel_queued_job_parser(
    sub_parser_manager: "argparse._SubParsersAction[argparse.ArgumentParser]",
    parents: list[argparse.ArgumentParser],
) -> None:
    cancel_parser = sub_parser_manager.add_parser(
        "cancel",
        parents=parents,
        help="Cancel a queued job with a given host and queued job UUID",
        description="Cancel a job with a given host and queued job UUID",
    )
    cancel_parser.add_argument(
        "uuid", type=str, help="The UUID of the queued job to cancel"
    )

    def _handle_cancel_queued_job(args: argparse.Namespace) -> None:
        resp = send_job_cancellation_message(
            queued_job_uuid=args.uuid,
            host=args.host,
            port=get_local_admin_server_port(),
        )

        match resp:
            case CommandCancelJobStatus.CANCELLED_WITH_RESTART:
                print(
                    "Job successfully cancelled. The integration server will restart."
                )
            case CommandCancelJobStatus.CANCELLED_QUEUED:
                print("Queued job successfully cancelled.")
            case CommandCancelJobStatus.CANCELLED_IN_PROGRESS:
                print("Running job stopped and marked as failed.")
            case CommandCancelJobStatus.NO_JOB_FOUND:
                print("Job not found.")
            case CommandCancelJobStatus.JOB_ALREADY_COMPLETED:
                print("Job already completed.")
            case _:
                assert_never(resp)

    cancel_parser.set_defaults(func=_handle_cancel_queued_job)


def register_list_queued_jobs(
    sub_parser_manager: "argparse._SubParsersAction[argparse.ArgumentParser]",
    parents: list[argparse.ArgumentParser],
) -> None:
    list_queued_jobs_parser = sub_parser_manager.add_parser(
        "list-queued-jobs",
        parents=parents,
        help="List all jobs queued on the integration server",
        description="List all jobs queued on the integration server",
    )

    list_queued_jobs_parser.add_argument(
        "--status",
        type=str,
        default=None,
        help="Status of the retrieved jobs",
    )
    list_queued_jobs_parser.add_argument(
        "--job-name",
        type=str,
        default=None,
        help="Job reference name for filtering",
    )
    list_queued_jobs_parser.add_argument(
        "--from",
        dest="submitted_from",
        type=str,
        default=None,
        help="Return jobs submitted on or after this ISO 8601 datetime",
    )
    list_queued_jobs_parser.add_argument(
        "--to",
        dest="submitted_to",
        type=str,
        default=None,
        help="Return jobs submitted before this ISO 8601 datetime",
    )
    list_queued_jobs_parser.add_argument(
        "--uuids-only",
        action="store_true",
        help="Output only job UUIDs, one per line",
    )

    list_queued_jobs_parser.add_argument(
        "--offset",
        type=int,
        default=0,
        help="Number of jobs to skip. Should be non-negative.",
    )
    list_queued_jobs_parser.add_argument(
        "--limit",
        type=int,
        default=100,
        help="A number between 1 and 100 specifying the number of jobs to return in the result set.",
    )

    def _handle_list_queued_jobs(args: argparse.Namespace) -> None:
        def _parse_iso_datetime(value: str | None) -> datetime | None:
            if value is None:
                return None
            dt = date_parser.isoparse(value)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=tz.tzlocal())
            return dt

        queued_jobs = send_list_queued_jobs_message(
            status=args.status,
            offset=args.offset,
            limit=args.limit,
            job_ref_name=args.job_name,
            submitted_from=_parse_iso_datetime(args.submitted_from),
            submitted_to=_parse_iso_datetime(args.submitted_to),
            host=args.host,
            port=get_local_admin_server_port(),
        )

        if args.uuids_only:
            for job in queued_jobs:
                print(job.uuid)
            return

        headers = ["UUID", "Job Ref Name", "Attempts", "Status", "Submitted At"]
        rows = [
            [
                job.uuid,
                job.job_ref_name,
                job.num_attempts,
                job.status,
                job.submitted_at.ToDatetime(tz.UTC).astimezone(tz.tzlocal()),
            ]
            for job in queued_jobs
        ]
        print(tabulate(rows, headers=headers, tablefmt="grid"))

    list_queued_jobs_parser.set_defaults(func=_handle_list_queued_jobs)


def register_retry_job_parser(
    sub_parser_manager: "argparse._SubParsersAction[argparse.ArgumentParser]",
    parents: list[argparse.ArgumentParser],
) -> None:
    retry_failed_jobs_parser = sub_parser_manager.add_parser(
        "retry-job",
        parents=parents,
        help="Retry failed job on the integration server",
        description="Retry failed job on the integration server",
    )

    retry_failed_jobs_parser.add_argument(
        "job_uuid", type=str, help="The uuid of the job to retry"
    )

    def _handle_retry_job(args: argparse.Namespace) -> None:
        send_retry_job_message(
            job_uuid=args.job_uuid,
            host=args.host,
            port=get_local_admin_server_port(),
        )

    retry_failed_jobs_parser.set_defaults(func=_handle_retry_job)


def register_provision_webhook_parser(
    sub_parser_manager: "argparse._SubParsersAction[argparse.ArgumentParser]",
    parents: list[argparse.ArgumentParser],
) -> None:
    provision_parser = sub_parser_manager.add_parser(
        "provision-webhook",
        parents=parents,
        help="Provision an Uncountable webhook job by creating its webhook entity and signature key",
        description="Provision an Uncountable webhook job by creating its webhook entity and signature key",
    )
    provision_parser.add_argument(
        "job_id",
        type=str,
        help="The id of the Uncountable webhook job to provision",
    )

    def _handle_provision_webhook(args: argparse.Namespace) -> None:
        profile_name = send_provision_webhook_message(
            job_id=args.job_id,
            host=args.host,
            port=get_local_admin_server_port(),
        )
        print(f"provisioned webhook {profile_name}/{args.job_id}")

    provision_parser.set_defaults(func=_handle_provision_webhook)


def register_migrate_datastore_parser(
    *,
    sub_parser_manager: "argparse._SubParsersAction[argparse.ArgumentParser]",
) -> None:
    migrate_parser = sub_parser_manager.add_parser(
        "migrate-datastore",
        help="Apply the queue datastore schema and exit",
        description="Apply the queue datastore schema and exit",
    )

    def _handle_migrate_datastore(args: argparse.Namespace) -> None:
        create_datastore(create_db_engine(IntegrationDBService.RUNNER))
        print("datastore schema applied")

    migrate_parser.set_defaults(func=_handle_migrate_datastore)


def main() -> None:
    logger = Logger(get_current_span())

    main_parser = argparse.ArgumentParser(
        description="Execute a given integrations server command."
    )

    base_parser = argparse.ArgumentParser(add_help=False)
    base_parser.add_argument(
        "--host", type=str, default="localhost", nargs="?", help="The host to run on"
    )

    subparser_action = main_parser.add_subparsers(
        dest="command",
        required=True,
        help="The command to execute (e.g., 'run')",
    )

    register_enqueue_job_parser(subparser_action, parents=[base_parser])
    register_retry_job_parser(subparser_action, parents=[base_parser])
    register_list_queued_jobs(subparser_action, parents=[base_parser])
    register_cancel_queued_job_parser(subparser_action, parents=[base_parser])
    register_provision_webhook_parser(subparser_action, parents=[base_parser])
    register_migrate_datastore_parser(sub_parser_manager=subparser_action)

    args = main_parser.parse_args()
    with logger.push_scope(args.command):
        args.func(args)


main()
