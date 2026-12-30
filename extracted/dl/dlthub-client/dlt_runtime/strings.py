"""Reusable user-facing messages of the `dlthub` CLI."""

# Python internals
from typing import Final

# One message per `TriggerStatus` of `dlt_runtime_common.schemas`. A job with a
# concurrency of 1 gets `TRIGGER_CONCURRENCY_ONE_MESSAGE` instead.
TRIGGER_STATUS_MESSAGES: Final[dict[str, str]] = {
    "skipped_concurrency_limit": (
        "The job reached its concurrency limit. Another run of this job is already"
        " active."
    ),
    "skipped_org_concurrency_limit": (
        "Your organization is at its maximum number of concurrent job runs."
        " Cancel another job run, or upgrade your plan."
    ),
    "skipped_minutes_limit": (
        "Your organization used all of its credits. Upgrade your plan to continue."
    ),
    "skipped_trial_expired": (
        "The trial of your organization ended. Upgrade your plan to run jobs again."
    ),
    "skipped_fresh": (
        "The runtime skipped the job because one or more upstream freshness checks"
        " failed."
    ),
    "skipped_upstream_pending": (
        "This job waits for upstream jobs that run again in this batch. It runs when"
        " they finish."
    ),
    "skipped_out_of_interval": (
        "The trigger time is outside the interval of the job (`interval_start` to"
        " `interval_end`)."
    ),
    "skipped_already_covered": "A previous run already covers this interval.",
    "skipped_paused": (
        "This schedule is paused, so the scheduler did not start this run."
        " Resume the schedule to let it run again."
    ),
    "skipped_workspace_archived": (
        "The workspace is archived and read-only. Unarchive it to start new runs."
    ),
}


# A job with a concurrency of 1, the default, has at most one active run.
TRIGGER_CONCURRENCY_ONE_MESSAGE: Final[str] = "This job already has an active run."


# Pause / resume of a job's schedule. Mirrors the web copy in
# `clients/web/src/lib/strings.ts` — keep them consistent.
JOB_PAUSED_LIST_TAG: Final[str] = "paused"
JOB_PAUSE_MESSAGE: Final[str] = (
    "Scheduled runs for job `{job_ref}` are paused until you resume the schedule"
)
JOB_RESUME_MESSAGE: Final[str] = (
    "Scheduled runs for job `{job_ref}` are resumed. The first run covers the whole period it"
    " was paused for."
)
# The API is idempotent, so a no-op is reported rather than failed.
JOB_ALREADY_PAUSED_MESSAGE: Final[str] = (
    "Scheduled runs for job `{job_ref}` are already paused"
)
JOB_NOT_PAUSED_MESSAGE: Final[str] = "Scheduled runs for job `{job_ref}` are not paused"
JOB_NO_SELECTOR_MATCH: Final[str] = "No jobs matched the selector(s)"
JOB_SCHEDULE_TOGGLE_FAILED: Final[str] = (
    "Failed to {action} scheduled runs for: {job_refs}"
)


# Suggestion lines printed after a `skipped_concurrency_limit` message. Each entry is a
# template for `.format(job_ref=...)`.
TRIGGER_CONCURRENCY_SUGGESTIONS: Final[tuple[str, ...]] = (
    "  dlthub job cancel {job_ref}              — cancel the active run and retry",
    "  dlthub job logs {job_ref} --follow       — follow the logs of the active run",
    "  dlthub job runs info {job_ref}        — show the active run",
)


# For an interactive job, the link to its active job run.
TRIGGER_CONCURRENCY_OPEN_LINE: Final[str] = "  Open the active job run: {url}"


# Ctrl+C during a device flow login.
LOGIN_CANCELLED_RESUME_HINT: Final[str] = (
    "\nLogin cancelled. To resume later, run:\n  dlthub login --resume {device_code}"
)


# The non-interactive workspace picker: a header and the commands of each organization.
# `<workspace_id>` and `<new_name>` are placeholders that the user replaces.
NON_INTERACTIVE_PICKER_HEADER: Final[str] = (
    "To connect or create a workspace, run one of the commands below."
)
NON_INTERACTIVE_PICKER_SELECT_LINE: Final[str] = (
    "Select:  dlthub workspace connect <workspace_id> --org-id {org_id}"
)
NON_INTERACTIVE_PICKER_CREATE_LINE: Final[str] = (
    "Create:  dlthub workspace connect <new_name> --create --org-id {org_id}"
)
NON_INTERACTIVE_PICKER_ERROR: Final[str] = (
    "dlt cannot prompt for a workspace in non-interactive mode. Run one of the"
    " `dlthub workspace connect` commands above."
)
UNSCOPED_MULTI_ORG_ERROR: Final[str] = (
    "You belong to several organizations, and the local workspace has no connected"
    " organization. Run one of the `dlthub workspace connect` commands above. Each"
    " command names its organization with `--org-id`."
)
NO_ACTIVE_ORGANIZATIONS: Final[str] = (
    "No active organizations are available for your account. Contact support, or run"
    " `dlthub workspace list` to see your memberships."
)
# Only the owner and member roles of an organization can create a workspace.
NO_ORGANIZATION_TO_CREATE_IN: Final[str] = (
    "You have no organization that lets you create a workspace. Ask an organization"
    " owner for the member role. To connect a workspace that you are a member of, run"
    " `dlthub workspace connect <workspace_id>`."
)
# The picker lists only owned workspaces. Any other membership connects by ID.
PICKER_NOT_OWNED_NOTE: Final[str] = (
    "The list does not show %d workspace(s) that you do not own. To connect one, run"
    " `dlthub workspace connect <workspace_id>`."
)


# The remedy of every error that needs a different connected organization.
SWITCH_ORG_REMEDIATION: Final[str] = (
    "Remove RUNTIME__ORGANIZATION_ID, or `organization_id` under `[runtime]` in your"
    " dlt config, to switch organizations. Then run `dlthub workspace connect` again."
)

# The remedy when `--org-id` selected an organization that does not own the workspace.
ORG_ID_FLAG_REMEDIATION: Final[str] = (
    "Pass `--org-id {ws_org_id}` to connect it, or remove `--org-id`."
)

# `--org-id <id>` names none of the active organizations of the user.
ORG_ID_NOT_ACTIVE: Final[str] = (
    "Organization `{org_id}` of `--org-id` is not one of your active organizations."
    " Your active organizations are: {valid}."
)

# The connected organization is one that the user is no longer a member of.
CONNECTED_ORG_NOT_ACCESSIBLE: Final[str] = (
    "You cannot access the connected organization `{connected_org_id}` of your dlt"
    " config. {remediation} To see your memberships, run `dlthub workspace list`."
)

# `--org-id <id>` differs from the connected organization in `config.toml`.
ORG_ID_CONFLICTS_WITH_CONNECTED_ORG: Final[str] = (
    "Organization `{org_id}` of `--org-id` conflicts with the connected organization"
    " '{connected_label}' of your dlt config. {remediation}"
)

# The workspace belongs to an organization other than the connected or selected one.
WORKSPACE_BELONGS_TO_OTHER_ORG: Final[str] = (
    "Workspace '{ws_name}' belongs to organization '{ws_org}', not to organization"
    " '{effective_label}'. {remediation}"
)

# A workspace that the caller does not own has the name. Only its ID connects it.
WORKSPACE_NAME_NOT_OWNED: Final[str] = (
    "Workspace '{name}' already exists in organization '{org_label}', and you do not"
    " own it. Connect it by ID: `dlthub workspace connect {workspace_id}`."
)

# A new workspace cannot take the name of a workspace that the caller owns.
WORKSPACE_NAME_ALREADY_EXISTS: Final[str] = (
    "Workspace '{name}' already exists in organization '{org_label}'. Connect it with"
    " `dlthub workspace connect {name}`, or pick another name."
)

# Each environment deploys to a remote workspace of its own.
WORKSPACE_OF_OTHER_ENVIRONMENT: Final[str] = (
    "Workspace '{name}' belongs to environment `{environment}`. Each environment has"
    " its own remote workspace. Connect a different workspace, or run the command with"
    " `--environment {environment}`."
)

# `--create` was set but no positional workspace name was given.
WORKSPACE_CREATE_REQUIRES_NAME: Final[str] = (
    "`--create` requires a workspace name. Run `dlthub workspace connect"
    " <name> --create`."
)

NOT_CONNECTED_TO_WORKSPACE: Final[str] = (
    "The local workspace is not connected to a remote workspace. Run"
    " `dlthub workspace connect <name>` first."
)

# A local workspace connects to a remote workspace per environment.
NOT_CONNECTED_TO_WORKSPACE_IN_ENVIRONMENT: Final[str] = (
    "In environment `{environment}`, the local workspace is not connected to a remote"
    " workspace. Run `dlthub workspace connect <name> --environment {environment}`"
    " first."
)

REMOTE_WORKSPACE_NOT_ACCESSIBLE: Final[str] = (
    "You cannot access remote workspace `{workspace_id}`. dlt removed the connection."
    " Run `dlthub workspace connect` to connect again."
)

REMOTE_WORKSPACE_NOT_ACCESSIBLE_IN_ENVIRONMENT: Final[str] = (
    "You cannot access remote workspace `{workspace_id}` of environment"
    " `{environment}`. dlt removed the connection. Run `dlthub workspace connect"
    " --environment {environment}` to connect again."
)

WORKSPACE_API_KEY_NO_WORKSPACE: Final[str] = (
    "A workspace API key is in use, but no workspace is connected. Run"
    " `dlthub workspace connect` to connect to the key's workspace."
)

# `workspace connect` cannot change a workspace ID from RUNTIME__WORKSPACE_ID.
WORKSPACE_API_KEY_WORKSPACE_MISMATCH: Final[str] = (
    "A workspace API key is in use, but the configured workspace ID"
    " {workspace_id} does not match the key's workspace"
    " {bound_workspace_id}. Update RUNTIME__WORKSPACE_ID, or the `workspace_id`"
    " of the environment in your dlt config. Or remove the value and run `dlthub"
    " workspace connect`."
)

WORKSPACE_API_KEY_WRONG_WORKSPACE: Final[str] = (
    "This workspace API key is bound to workspace '{bound_workspace_name}'"
    " ({bound_workspace_id}) and cannot connect to '{workspace}'."
)

WORKSPACE_API_KEY_WRONG_ORG: Final[str] = (
    "This workspace API key is bound to organization '{key_org_name}'"
    " ({key_org_id}) and cannot connect in organization '{org_id}'."
)

WORKSPACE_API_KEY_ORG_MISMATCH: Final[str] = (
    "A workspace API key is in use. The ID {organization_id} of the connected"
    " organization does not match the key's organization '{key_org_name}'"
    " ({key_org_id}). Remove RUNTIME__ORGANIZATION_ID, or `organization_id` under"
    " `[runtime]` in your dlt config, to use this key."
)

# Rejected up front so every later branch can assume one of the two known kinds.
API_KEY_UNRECOGNIZED: Final[str] = (
    "dlt does not recognize the format of the API key. Personal keys start with"
    " `dlt_u_`, and workspace keys start with `dlt_sa_`. Correct the configured"
    " `api_key`."
)

# An API key is a non-interactive credential, so it must never open the picker.
PERSONAL_API_KEY_CONNECT_REQUIRES_NAME: Final[str] = (
    "With an API key, `dlthub workspace connect` needs a workspace name. Run `dlthub"
    " workspace connect <name>`, or `dlthub workspace connect <name> --create`."
)

WORKSPACE_API_KEY_CANNOT_CREATE: Final[str] = (
    "A workspace API key cannot create workspaces. Create one in the dltHub"
    " web app, switch to a personal API key, or run `dlthub login`."
)

WORKSPACE_API_KEY_NO_ACCESS: Final[str] = (
    "This API key has no accessible workspace. An archived workspace can cause this."
)

# A job selector, name or job ref that matches no job, locally or on the server.
JOB_SELECTOR_NOT_FOUND: Final[str] = (
    "dlt found no job for `{selector}`. Run `dlthub job list` to see the jobs, or pass"
    " a full job ref `jobs.<section>.<name>` or a job ID."
)

# The runtime would archive every job of the module instead.
NO_JOBS_TO_DEPLOY: Final[str] = (
    "dlt found no jobs to deploy. Add a job to your deployment module, or pass the"
    " module that has them with `--deployment`."
)

# A secret with no value is unreadable afterwards, so it can never be diagnosed.
VARIABLE_SECRET_NEEDS_VALUE: Final[str] = (
    "A secret needs a value. Pass --value, or type one when prompted."
)
