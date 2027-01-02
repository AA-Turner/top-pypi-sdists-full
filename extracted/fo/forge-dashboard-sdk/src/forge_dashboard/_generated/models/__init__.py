""" Contains all the data models used in inputs/outputs """

from .action_error import ActionError
from .action_lock import ActionLock
from .actions_allowance import ActionsAllowance
from .actions_allowance_account import ActionsAllowanceAccount
from .actions_allowance_account_plan_reason import ActionsAllowanceAccountPlanReason
from .actions_allowance_account_status import ActionsAllowanceAccountStatus
from .advisories import Advisories
from .advisory_cvss import AdvisoryCVSS
from .advisory_epss import AdvisoryEPSS
from .advisory_item import AdvisoryItem
from .advisory_list import AdvisoryList
from .advisory_list_refresh_failed import AdvisoryListRefreshFailed
from .advisory_reason import AdvisoryReason
from .advisory_severity import AdvisorySeverity
from .advisory_state import AdvisoryState
from .advisory_weakness import AdvisoryWeakness
from .allowed_action import AllowedAction
from .allowed_action_blocked import AllowedActionBlocked
from .approval import Approval
from .approval_run import ApprovalRun
from .approval_wait import ApprovalWait
from .auth_method_forge import AuthMethodForge
from .auth_method_forge_forge import AuthMethodForgeForge
from .auth_method_forge_icon import AuthMethodForgeIcon
from .auth_methods import AuthMethods
from .auth_o_auth_begin_request import AuthOAuthBeginRequest
from .auth_o_auth_begin_response import AuthOAuthBeginResponse
from .auto_merge_status import AutoMergeStatus
from .auto_merge_status_state import AutoMergeStatusState
from .auto_merged_pull_request import AutoMergedPullRequest
from .auto_update import AutoUpdate
from .auto_update_failure import AutoUpdateFailure
from .auto_update_failure_code import AutoUpdateFailureCode
from .auto_update_source import AutoUpdateSource
from .auto_update_unavailable import AutoUpdateUnavailable
from .auto_update_unavailable_code import AutoUpdateUnavailableCode
from .begin_auth_o_auth_forge import BeginAuthOAuthForge
from .blocked_by import BlockedBy
from .blocker import Blocker
from .bot_request import BotRequest
from .bot_request_action import BotRequestAction
from .bot_request_bot import BotRequestBot
from .bot_request_phase import BotRequestPhase
from .branch_deletion import BranchDeletion
from .branch_deletion_outcome import BranchDeletionOutcome
from .branch_deletion_reason import BranchDeletionReason
from .cancel_run_request import CancelRunRequest
from .check import Check
from .check_counts import CheckCounts
from .check_log import CheckLog
from .check_log_availability import CheckLogAvailability
from .check_status import CheckStatus
from .check_waiting_for import CheckWaitingFor
from .ci_status import CIStatus
from .closed_issue import ClosedIssue
from .closed_issue_close_reason import ClosedIssueCloseReason
from .closed_issues import ClosedIssues
from .closed_pull_request import ClosedPullRequest
from .closed_pull_requests import ClosedPullRequests
from .closing_issue import ClosingIssue
from .closing_issue_kind import ClosingIssueKind
from .connected_forge import ConnectedForge
from .counts_by_kind import CountsByKind
from .dashboard import Dashboard
from .deployment_attempt import DeploymentAttempt
from .deployment_attempt_cannot_approve import DeploymentAttemptCannotApprove
from .deployment_attempt_state import DeploymentAttemptState
from .deployment_history import DeploymentHistory
from .deployment_history_entry import DeploymentHistoryEntry
from .deployment_history_entry_state import DeploymentHistoryEntryState
from .deployment_run_checks import DeploymentRunChecks
from .deployment_run_checks_run import DeploymentRunChecksRun
from .details_body import DetailsBody
from .details_body_format import DetailsBodyFormat
from .details_comment import DetailsComment
from .details_comment_format import DetailsCommentFormat
from .details_stale import DetailsStale
from .disk_cache import DiskCache
from .environment import Environment
from .environment_deployment import EnvironmentDeployment
from .environment_deployment_actor import EnvironmentDeploymentActor
from .environments import Environments
from .error import Error
from .facet_counts_item import FacetCountsItem
from .failed_installation import FailedInstallation
from .failed_job import FailedJob
from .finished_deployment import FinishedDeployment
from .finished_deployment_state import FinishedDeploymentState
from .forge import Forge
from .forge_api_bucket import ForgeApiBucket
from .forge_api_budget import ForgeApiBudget
from .forge_api_stats import ForgeApiStats
from .forge_capabilities import ForgeCapabilities
from .forge_capabilities_badge_tone import ForgeCapabilitiesBadgeTone
from .forge_error_kind import ForgeErrorKind
from .forge_failure import ForgeFailure
from .forge_failure_fault import ForgeFailureFault
from .forge_failure_path import ForgeFailurePath
from .forge_failure_request import ForgeFailureRequest
from .forge_health import ForgeHealth
from .forge_health_blocks_item import ForgeHealthBlocksItem
from .forge_health_cause import ForgeHealthCause
from .forge_health_starting_reason import ForgeHealthStartingReason
from .forge_notification import ForgeNotification
from .forge_notification_kind import ForgeNotificationKind
from .forge_notification_kinds_item import ForgeNotificationKindsItem
from .forge_notifications import ForgeNotifications
from .forge_notifications_forgejo import ForgeNotificationsForgejo
from .forgejo_instance_check import ForgejoInstanceCheck
from .get_milestone_issues_state import GetMilestoneIssuesState
from .get_pull_request_rerunnable_response_200 import GetPullRequestRerunnableResponse200
from .get_server_event_facets_initiator_item import GetServerEventFacetsInitiatorItem
from .get_server_event_facets_min_severity import GetServerEventFacetsMinSeverity
from .git_hub_app import GitHubApp
from .git_hub_app_change import GitHubAppChange
from .git_hub_app_input import GitHubAppInput
from .git_hub_app_installation import GitHubAppInstallation
from .git_hub_app_manifest_request import GitHubAppManifestRequest
from .git_hub_app_manifest_start import GitHubAppManifestStart
from .git_hub_app_manifest_start_manifest import GitHubAppManifestStartManifest
from .git_hub_app_permission import GitHubAppPermission
from .git_hub_app_permission_granted import GitHubAppPermissionGranted
from .git_hub_app_permission_required import GitHubAppPermissionRequired
from .git_hub_app_replacement import GitHubAppReplacement
from .git_hub_app_status import GitHubAppStatus
from .git_hub_app_status_urls import GitHubAppStatusUrls
from .git_hub_app_webhook import GitHubAppWebhook
from .hidden_draft_counts import HiddenDraftCounts
from .hidden_drafts_by_kind import HiddenDraftsByKind
from .inactive_schedule import InactiveSchedule
from .issue import Issue
from .issue_action_request import IssueActionRequest
from .issue_close_request import IssueCloseRequest
from .issue_close_request_reason import IssueCloseRequestReason
from .issue_comment_request import IssueCommentRequest
from .issue_details import IssueDetails
from .issue_details_kind import IssueDetailsKind
from .issue_details_state import IssueDetailsState
from .issue_link import IssueLink
from .issue_link_state import IssueLinkState
from .issue_pull_request import IssuePullRequest
from .issue_pull_request_state import IssuePullRequestState
from .issue_relation import IssueRelation
from .issue_state import IssueState
from .item_reference import ItemReference
from .item_reference_direction import ItemReferenceDirection
from .item_reference_kind import ItemReferenceKind
from .item_reference_relation import ItemReferenceRelation
from .item_reference_state import ItemReferenceState
from .label import Label
from .linked_pull_request import LinkedPullRequest
from .list_milestones_due import ListMilestonesDue
from .list_milestones_sort import ListMilestonesSort
from .list_milestones_state import ListMilestonesState
from .list_releases_sort import ListReleasesSort
from .list_releases_status import ListReleasesStatus
from .list_server_events_initiator_item import ListServerEventsInitiatorItem
from .list_server_events_min_severity import ListServerEventsMinSeverity
from .listed_milestone import ListedMilestone
from .listed_milestone_state import ListedMilestoneState
from .main_branch import MainBranch
from .main_branch_commit import MainBranchCommit
from .main_branch_deployment import MainBranchDeployment
from .main_branch_deployment_live import MainBranchDeploymentLive
from .main_branch_deployment_state import MainBranchDeploymentState
from .main_branch_environments_error import MainBranchEnvironmentsError
from .main_branch_release import MainBranchRelease
from .main_branch_rerun_request import MainBranchRerunRequest
from .main_branch_run import MainBranchRun
from .main_branch_status import MainBranchStatus
from .main_branch_unreleased import MainBranchUnreleased
from .main_branch_visibility import MainBranchVisibility
from .main_branches import MainBranches
from .memory_owner import MemoryOwner
from .memory_runtime import MemoryRuntime
from .memory_stats import MemoryStats
from .mentioned_issue import MentionedIssue
from .mentioned_issue_kind import MentionedIssueKind
from .merge_facts import MergeFacts
from .merge_facts_state import MergeFactsState
from .merge_queue_place import MergeQueuePlace
from .merge_queue_place_state import MergeQueuePlaceState
from .merge_stack_job import MergeStackJob
from .merge_stack_job_phase import MergeStackJobPhase
from .merge_stack_job_request import MergeStackJobRequest
from .merge_stack_job_status import MergeStackJobStatus
from .merge_status import MergeStatus
from .milestone import Milestone
from .milestone_action_request import MilestoneActionRequest
from .milestone_counts import MilestoneCounts
from .milestone_counts_due import MilestoneCountsDue
from .milestone_counts_forge import MilestoneCountsForge
from .milestone_counts_state import MilestoneCountsState
from .milestone_forge import MilestoneForge
from .milestone_issue import MilestoneIssue
from .milestone_issue_closed_by import MilestoneIssueClosedBy
from .milestone_issue_link import MilestoneIssueLink
from .milestone_issue_link_relation import MilestoneIssueLinkRelation
from .milestone_issue_state import MilestoneIssueState
from .milestone_issues import MilestoneIssues
from .milestone_issues_milestone import MilestoneIssuesMilestone
from .milestone_issues_milestone_state import MilestoneIssuesMilestoneState
from .milestone_issues_pull_requests import MilestoneIssuesPullRequests
from .milestone_list import MilestoneList
from .milestone_state import MilestoneState
from .missed_schedule import MissedSchedule
from .missed_scheduled_run import MissedScheduledRun
from .missed_scheduled_run_state import MissedScheduledRunState
from .nav_counts import NavCounts
from .nav_issue_count import NavIssueCount
from .nav_pull_request_count import NavPullRequestCount
from .needs_you_count import NeedsYouCount
from .needs_you_list import NeedsYouList
from .notice import Notice
from .page_auto_update import PageAutoUpdate
from .page_auto_update_outcome import PageAutoUpdateOutcome
from .page_auto_update_request import PageAutoUpdateRequest
from .page_auto_update_request_page import PageAutoUpdateRequestPage
from .person import Person
from .poll_cost import PollCost
from .poll_cost_state import PollCostState
from .provider_status import ProviderStatus
from .provider_status_indicator import ProviderStatusIndicator
from .published_package import PublishedPackage
from .published_release import PublishedRelease
from .pull_request import PullRequest
from .pull_request_action_request import PullRequestActionRequest
from .pull_request_auto_update_request import PullRequestAutoUpdateRequest
from .pull_request_bot_cancel_request import PullRequestBotCancelRequest
from .pull_request_bot_rebase_request import PullRequestBotRebaseRequest
from .pull_request_bot_rebase_request_action import PullRequestBotRebaseRequestAction
from .pull_request_checks import PullRequestChecks
from .pull_request_details import PullRequestDetails
from .pull_request_hide_request import PullRequestHideRequest
from .pull_request_kind import PullRequestKind
from .pull_request_merge_method import PullRequestMergeMethod
from .pull_request_merge_queued import PullRequestMergeQueued
from .pull_request_merge_request import PullRequestMergeRequest
from .pull_request_merge_result import PullRequestMergeResult
from .pull_request_milestone import PullRequestMilestone
from .pull_request_status import PullRequestStatus
from .queued_action import QueuedAction
from .queued_action_action import QueuedActionAction
from .queued_action_request import QueuedActionRequest
from .queued_action_request_action import QueuedActionRequestAction
from .queued_action_status import QueuedActionStatus
from .rate_limit_budget import RateLimitBudget
from .rate_limit_budget_name import RateLimitBudgetName
from .rate_limited_error import RateLimitedError
from .reaction import Reaction
from .reactions import Reactions
from .reference_ref import ReferenceRef
from .reference_state import ReferenceState
from .reference_state_state import ReferenceStateState
from .reference_states import ReferenceStates
from .reference_states_request import ReferenceStatesRequest
from .refresh_dashboard_body import RefreshDashboardBody
from .release_counts import ReleaseCounts
from .release_counts_repositories_item import ReleaseCountsRepositoriesItem
from .release_details import ReleaseDetails
from .release_forge import ReleaseForge
from .releases import Releases
from .repo_default_request import RepoDefaultRequest
from .repo_default_request_setting import RepoDefaultRequestSetting
from .repo_defaults import RepoDefaults
from .repo_ignore_request import RepoIgnoreRequest
from .repo_status import RepoStatus
from .repo_status_visibility import RepoStatusVisibility
from .review_state import ReviewState
from .review_state_decision import ReviewStateDecision
from .run_by_hand import RunByHand
from .run_by_hand_code import RunByHandCode
from .run_workflow_request import RunWorkflowRequest
from .run_workflow_request_inputs import RunWorkflowRequestInputs
from .runnable_workflow import RunnableWorkflow
from .runnable_workflows import RunnableWorkflows
from .schedule_line import ScheduleLine
from .schedule_reason import ScheduleReason
from .schedule_run import ScheduleRun
from .schedule_run_status import ScheduleRunStatus
from .scheduled_failure import ScheduledFailure
from .scheduled_rerun import ScheduledRerun
from .scheduled_rerun_code import ScheduledRerunCode
from .scheduled_rerun_request import ScheduledRerunRequest
from .scheduled_run_checks import ScheduledRunChecks
from .scheduled_run_failed_jobs import ScheduledRunFailedJobs
from .scheduled_workflow import ScheduledWorkflow
from .scheduled_workflow_last_run_status import ScheduledWorkflowLastRunStatus
from .scheduled_workflow_state import ScheduledWorkflowState
from .scheduled_workflows import ScheduledWorkflows
from .server_event import ServerEvent
from .server_event_attrs import ServerEventAttrs
from .server_event_facets import ServerEventFacets
from .server_event_kind import ServerEventKind
from .server_event_page import ServerEventPage
from .server_event_severity import ServerEventSeverity
from .session_user import SessionUser
from .session_user_kind import SessionUserKind
from .settings_response import SettingsResponse
from .settings_response_theme import SettingsResponseTheme
from .settings_summary import SettingsSummary
from .settings_summary_theme import SettingsSummaryTheme
from .setup_forgejo import SetupForgejo
from .setup_forgejo_choices import SetupForgejoChoices
from .setup_git_hub import SetupGitHub
from .setup_installation import SetupInstallation
from .setup_response import SetupResponse
from .shared_failure import SharedFailure
from .shared_failure_signals_item import SharedFailureSignalsItem
from .shipped_release import ShippedRelease
from .sign_in_return_to import SignInReturnTo
from .stack_position import StackPosition
from .stack_ref import StackRef
from .status import Status
from .status_phase import StatusPhase
from .sub_issue_progress import SubIssueProgress
from .unread_schedule_repository import UnreadScheduleRepository
from .update_request import UpdateRequest
from .update_request_phase import UpdateRequestPhase
from .verify_forgejo_instance_request import VerifyForgejoInstanceRequest
from .version import Version
from .webhook_ensure_request import WebhookEnsureRequest
from .webhook_fact_comparison import WebhookFactComparison
from .webhook_fact_field_difference import WebhookFactFieldDifference
from .webhook_fact_stats import WebhookFactStats
from .webhook_fact_subset_count import WebhookFactSubsetCount
from .workflow_input import WorkflowInput

__all__ = (
    "ActionError",
    "ActionLock",
    "ActionsAllowance",
    "ActionsAllowanceAccount",
    "ActionsAllowanceAccountPlanReason",
    "ActionsAllowanceAccountStatus",
    "Advisories",
    "AdvisoryCVSS",
    "AdvisoryEPSS",
    "AdvisoryItem",
    "AdvisoryList",
    "AdvisoryListRefreshFailed",
    "AdvisoryReason",
    "AdvisorySeverity",
    "AdvisoryState",
    "AdvisoryWeakness",
    "AllowedAction",
    "AllowedActionBlocked",
    "Approval",
    "ApprovalRun",
    "ApprovalWait",
    "AuthMethodForge",
    "AuthMethodForgeForge",
    "AuthMethodForgeIcon",
    "AuthMethods",
    "AuthOAuthBeginRequest",
    "AuthOAuthBeginResponse",
    "AutoMergedPullRequest",
    "AutoMergeStatus",
    "AutoMergeStatusState",
    "AutoUpdate",
    "AutoUpdateFailure",
    "AutoUpdateFailureCode",
    "AutoUpdateSource",
    "AutoUpdateUnavailable",
    "AutoUpdateUnavailableCode",
    "BeginAuthOAuthForge",
    "BlockedBy",
    "Blocker",
    "BotRequest",
    "BotRequestAction",
    "BotRequestBot",
    "BotRequestPhase",
    "BranchDeletion",
    "BranchDeletionOutcome",
    "BranchDeletionReason",
    "CancelRunRequest",
    "Check",
    "CheckCounts",
    "CheckLog",
    "CheckLogAvailability",
    "CheckStatus",
    "CheckWaitingFor",
    "CIStatus",
    "ClosedIssue",
    "ClosedIssueCloseReason",
    "ClosedIssues",
    "ClosedPullRequest",
    "ClosedPullRequests",
    "ClosingIssue",
    "ClosingIssueKind",
    "ConnectedForge",
    "CountsByKind",
    "Dashboard",
    "DeploymentAttempt",
    "DeploymentAttemptCannotApprove",
    "DeploymentAttemptState",
    "DeploymentHistory",
    "DeploymentHistoryEntry",
    "DeploymentHistoryEntryState",
    "DeploymentRunChecks",
    "DeploymentRunChecksRun",
    "DetailsBody",
    "DetailsBodyFormat",
    "DetailsComment",
    "DetailsCommentFormat",
    "DetailsStale",
    "DiskCache",
    "Environment",
    "EnvironmentDeployment",
    "EnvironmentDeploymentActor",
    "Environments",
    "Error",
    "FacetCountsItem",
    "FailedInstallation",
    "FailedJob",
    "FinishedDeployment",
    "FinishedDeploymentState",
    "Forge",
    "ForgeApiBucket",
    "ForgeApiBudget",
    "ForgeApiStats",
    "ForgeCapabilities",
    "ForgeCapabilitiesBadgeTone",
    "ForgeErrorKind",
    "ForgeFailure",
    "ForgeFailureFault",
    "ForgeFailurePath",
    "ForgeFailureRequest",
    "ForgeHealth",
    "ForgeHealthBlocksItem",
    "ForgeHealthCause",
    "ForgeHealthStartingReason",
    "ForgejoInstanceCheck",
    "ForgeNotification",
    "ForgeNotificationKind",
    "ForgeNotificationKindsItem",
    "ForgeNotifications",
    "ForgeNotificationsForgejo",
    "GetMilestoneIssuesState",
    "GetPullRequestRerunnableResponse200",
    "GetServerEventFacetsInitiatorItem",
    "GetServerEventFacetsMinSeverity",
    "GitHubApp",
    "GitHubAppChange",
    "GitHubAppInput",
    "GitHubAppInstallation",
    "GitHubAppManifestRequest",
    "GitHubAppManifestStart",
    "GitHubAppManifestStartManifest",
    "GitHubAppPermission",
    "GitHubAppPermissionGranted",
    "GitHubAppPermissionRequired",
    "GitHubAppReplacement",
    "GitHubAppStatus",
    "GitHubAppStatusUrls",
    "GitHubAppWebhook",
    "HiddenDraftCounts",
    "HiddenDraftsByKind",
    "InactiveSchedule",
    "Issue",
    "IssueActionRequest",
    "IssueCloseRequest",
    "IssueCloseRequestReason",
    "IssueCommentRequest",
    "IssueDetails",
    "IssueDetailsKind",
    "IssueDetailsState",
    "IssueLink",
    "IssueLinkState",
    "IssuePullRequest",
    "IssuePullRequestState",
    "IssueRelation",
    "IssueState",
    "ItemReference",
    "ItemReferenceDirection",
    "ItemReferenceKind",
    "ItemReferenceRelation",
    "ItemReferenceState",
    "Label",
    "LinkedPullRequest",
    "ListedMilestone",
    "ListedMilestoneState",
    "ListMilestonesDue",
    "ListMilestonesSort",
    "ListMilestonesState",
    "ListReleasesSort",
    "ListReleasesStatus",
    "ListServerEventsInitiatorItem",
    "ListServerEventsMinSeverity",
    "MainBranch",
    "MainBranchCommit",
    "MainBranchDeployment",
    "MainBranchDeploymentLive",
    "MainBranchDeploymentState",
    "MainBranchEnvironmentsError",
    "MainBranches",
    "MainBranchRelease",
    "MainBranchRerunRequest",
    "MainBranchRun",
    "MainBranchStatus",
    "MainBranchUnreleased",
    "MainBranchVisibility",
    "MemoryOwner",
    "MemoryRuntime",
    "MemoryStats",
    "MentionedIssue",
    "MentionedIssueKind",
    "MergeFacts",
    "MergeFactsState",
    "MergeQueuePlace",
    "MergeQueuePlaceState",
    "MergeStackJob",
    "MergeStackJobPhase",
    "MergeStackJobRequest",
    "MergeStackJobStatus",
    "MergeStatus",
    "Milestone",
    "MilestoneActionRequest",
    "MilestoneCounts",
    "MilestoneCountsDue",
    "MilestoneCountsForge",
    "MilestoneCountsState",
    "MilestoneForge",
    "MilestoneIssue",
    "MilestoneIssueClosedBy",
    "MilestoneIssueLink",
    "MilestoneIssueLinkRelation",
    "MilestoneIssues",
    "MilestoneIssuesMilestone",
    "MilestoneIssuesMilestoneState",
    "MilestoneIssuesPullRequests",
    "MilestoneIssueState",
    "MilestoneList",
    "MilestoneState",
    "MissedSchedule",
    "MissedScheduledRun",
    "MissedScheduledRunState",
    "NavCounts",
    "NavIssueCount",
    "NavPullRequestCount",
    "NeedsYouCount",
    "NeedsYouList",
    "Notice",
    "PageAutoUpdate",
    "PageAutoUpdateOutcome",
    "PageAutoUpdateRequest",
    "PageAutoUpdateRequestPage",
    "Person",
    "PollCost",
    "PollCostState",
    "ProviderStatus",
    "ProviderStatusIndicator",
    "PublishedPackage",
    "PublishedRelease",
    "PullRequest",
    "PullRequestActionRequest",
    "PullRequestAutoUpdateRequest",
    "PullRequestBotCancelRequest",
    "PullRequestBotRebaseRequest",
    "PullRequestBotRebaseRequestAction",
    "PullRequestChecks",
    "PullRequestDetails",
    "PullRequestHideRequest",
    "PullRequestKind",
    "PullRequestMergeMethod",
    "PullRequestMergeQueued",
    "PullRequestMergeRequest",
    "PullRequestMergeResult",
    "PullRequestMilestone",
    "PullRequestStatus",
    "QueuedAction",
    "QueuedActionAction",
    "QueuedActionRequest",
    "QueuedActionRequestAction",
    "QueuedActionStatus",
    "RateLimitBudget",
    "RateLimitBudgetName",
    "RateLimitedError",
    "Reaction",
    "Reactions",
    "ReferenceRef",
    "ReferenceState",
    "ReferenceStates",
    "ReferenceStatesRequest",
    "ReferenceStateState",
    "RefreshDashboardBody",
    "ReleaseCounts",
    "ReleaseCountsRepositoriesItem",
    "ReleaseDetails",
    "ReleaseForge",
    "Releases",
    "RepoDefaultRequest",
    "RepoDefaultRequestSetting",
    "RepoDefaults",
    "RepoIgnoreRequest",
    "RepoStatus",
    "RepoStatusVisibility",
    "ReviewState",
    "ReviewStateDecision",
    "RunByHand",
    "RunByHandCode",
    "RunnableWorkflow",
    "RunnableWorkflows",
    "RunWorkflowRequest",
    "RunWorkflowRequestInputs",
    "ScheduledFailure",
    "ScheduledRerun",
    "ScheduledRerunCode",
    "ScheduledRerunRequest",
    "ScheduledRunChecks",
    "ScheduledRunFailedJobs",
    "ScheduledWorkflow",
    "ScheduledWorkflowLastRunStatus",
    "ScheduledWorkflows",
    "ScheduledWorkflowState",
    "ScheduleLine",
    "ScheduleReason",
    "ScheduleRun",
    "ScheduleRunStatus",
    "ServerEvent",
    "ServerEventAttrs",
    "ServerEventFacets",
    "ServerEventKind",
    "ServerEventPage",
    "ServerEventSeverity",
    "SessionUser",
    "SessionUserKind",
    "SettingsResponse",
    "SettingsResponseTheme",
    "SettingsSummary",
    "SettingsSummaryTheme",
    "SetupForgejo",
    "SetupForgejoChoices",
    "SetupGitHub",
    "SetupInstallation",
    "SetupResponse",
    "SharedFailure",
    "SharedFailureSignalsItem",
    "ShippedRelease",
    "SignInReturnTo",
    "StackPosition",
    "StackRef",
    "Status",
    "StatusPhase",
    "SubIssueProgress",
    "UnreadScheduleRepository",
    "UpdateRequest",
    "UpdateRequestPhase",
    "VerifyForgejoInstanceRequest",
    "Version",
    "WebhookEnsureRequest",
    "WebhookFactComparison",
    "WebhookFactFieldDifference",
    "WebhookFactStats",
    "WebhookFactSubsetCount",
    "WorkflowInput",
)
