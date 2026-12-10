"""Helpers for the optional usage information sent in the X-Uploader-Metadata header.

The header carries base64-encoded JSON. On top of the platform fields, it can report which
TRCLI command ran (``command``) and which options were used (``features``).

Privacy: only the *names* of options (and the value of a few enum options, such as
``special_parser:bdd``) are ever reported. Option values such as hosts, project names, titles,
file paths, usernames or free text are never included.

Everything in this module must be safe to call: a failure here must never break an upload.
"""

import platform
from typing import Callable, Dict, List, Optional, Tuple

from trcli.settings import DEFAULT_API_CALL_TIMEOUT, DEFAULT_BATCH_SIZE

# TestRail only considers the first 20 items of "features", so never send more than that.
MAX_FEATURES = 20

# Command names TestRail knows about. Anything else is reported as OTHER_COMMAND.
KNOWN_COMMANDS = frozenset(
    {
        "parse_junit",
        "parse_robot",
        "parse_cucumber",
        "parse_openapi",
        "add_run",
        "import_gherkin",
        "export_gherkin",
        "cases",
        "suites",
        "sections",
        "runs",
        "plans",
        "tests",
        "results",
        "milestones",
        "labels",
        "references",
        "sharedsteps",
        "variables",
        "datasets",
        "casefields",
        "resultfields",
        "casetypes",
        "priorities",
        "statuses",
        "templates",
        "configurations",
        "fields",
        "groups",
        "users",
        "projects",
        "reports",
    }
)
OTHER_COMMAND = "other"

# Some commands set an internal variant as environment.cmd (ID-based variants that do not require
# a project). They are reported under their base command.
COMMAND_ALIASES = {
    "variables_update": "variables",
    "variables_delete": "variables",
    "datasets_show": "datasets",
    "datasets_update": "datasets",
    "datasets_delete": "datasets",
}

_KNOWN_OS = frozenset({"windows", "linux", "darwin"})

_ARCH_MAP = {
    "x86_64": "x64",
    "amd64": "x64",
    "x64": "x64",
    "i386": "x86",
    "i686": "x86",
    "x86": "x86",
    "arm64": "arm64",
    "aarch64": "arm64",
    "arm": "arm",
    "armv6l": "arm",
    "armv7l": "arm",
    "armv8l": "arm",
}


def normalize_os(system: Optional[str] = None) -> str:
    """Map platform.system() to one of: windows, linux, darwin, other."""
    value = (platform.system() if system is None else system or "").strip().lower()
    return value if value in _KNOWN_OS else "other"


def normalize_arch(machine: Optional[str] = None) -> str:
    """Map platform.machine() to one of: x86, x64, arm, arm64, other."""
    value = (platform.machine() if machine is None else machine or "").strip().lower()
    return _ARCH_MAP.get(value, "other")


def normalize_command(cmd) -> Optional[str]:
    """Return the command name to report, or None when there is no usable command name."""
    if not isinstance(cmd, str):
        return None
    cmd = cmd.strip().lower()
    if not cmd:
        return None
    cmd = COMMAND_ALIASES.get(cmd, cmd)
    return cmd if cmd in KNOWN_COMMANDS else OTHER_COMMAND


# --- Feature registry ------------------------------------------------------------------------
# Each entry is (token, predicate(environment) -> bool). A token is the option name in snake_case,
# reported only when the option was used (or differs from its default). Tokens must match
# ^[a-z0-9_]+(:[a-z0-9_]+)?$ (TestRail drops anything else) and be at most 50 characters.
# To track a new option, add one line here.


def _is_set(attr: str) -> Callable:
    return lambda env: bool(getattr(env, attr, None))


def _equals(attr: str, expected: str) -> Callable:
    return lambda env: str(getattr(env, attr, "")).strip().lower() == expected


def _differs(attr: str, default) -> Callable:
    def predicate(env) -> bool:
        value = getattr(env, attr, None)
        return value is not None and value != default

    return predicate


def _is_glob(env) -> bool:
    file_path = getattr(env, "file", None)
    return (
        isinstance(file_path, str)
        and str(getattr(env, "cmd", "")).startswith("parse_")
        and any(char in file_path for char in "*?[")
    )


FEATURES: List[Tuple[str, Callable]] = [
    # Global options
    ("verbose", _is_set("verbose")),
    ("verify", _is_set("verify")),
    ("insecure", _is_set("insecure")),
    ("batch_size", _differs("batch_size", DEFAULT_BATCH_SIZE)),
    ("timeout", _differs("timeout", DEFAULT_API_CALL_TIMEOUT)),
    ("yes", lambda env: getattr(env, "auto_creation_response", None) is True),
    ("no", lambda env: getattr(env, "auto_creation_response", None) is False),
    ("silent", _is_set("silent")),
    ("proxy", _is_set("proxy")),
    ("noproxy", _is_set("noproxy")),
    ("parallel_pagination", _is_set("parallel_pagination")),
    ("config_file", lambda env: getattr(env, "default_config_file", True) is False),
    ("api_key", _is_set("key")),
    # Results parsers (parse_*)
    ("close_run", _is_set("close_run")),
    ("case_matcher:name", _equals("case_matcher", "name")),
    ("case_matcher:property", _equals("case_matcher", "property")),
    ("suite_id", _is_set("suite_id")),
    ("suite_name", _is_set("suite_name")),
    ("run_id", _is_set("run_id")),
    ("plan_id", _is_set("plan_id")),
    ("config_ids", _is_set("config_ids")),
    ("milestone_id", _is_set("milestone_id")),
    ("section_id", _is_set("section_id")),
    ("run_description", _is_set("run_description")),
    ("case_fields", _is_set("case_fields")),
    ("result_fields", _is_set("result_fields")),
    ("allow_ms", _is_set("allow_ms")),
    ("update_existing_cases", _equals("update_existing_cases", "yes")),
    ("update_strategy:replace", _equals("update_strategy", "replace")),
    ("file_glob", _is_glob),
    # parse_junit
    ("special_parser:saucectl", _equals("special_parser", "saucectl")),
    ("special_parser:bdd", _equals("special_parser", "bdd")),
    ("special_parser:multisuite", _equals("special_parser", "multisuite")),
    ("assign", _is_set("assign_failed_to")),
    ("test_run_ref", _is_set("test_run_ref")),
    ("json_output", _is_set("json_output")),
    # parse_robot
    ("priority_tag_mapping", _is_set("priority_tag_mapping")),
    ("no_step_args", _is_set("no_step_args")),
    ("no_step_logs", _is_set("no_step_logs")),
    # add_run
    ("run_start_date", _is_set("run_start_date")),
    ("run_end_date", _is_set("run_end_date")),
    ("run_assigned_to_id", _is_set("run_assigned_to_id")),
    ("clear_run_assigned_to_id", _is_set("clear_run_assigned_to_id")),
    ("clear_run_description", _is_set("clear_run_description")),
    ("clear_milestone_id", _is_set("clear_milestone_id")),
    ("clear_run_start_date", _is_set("clear_run_start_date")),
    ("clear_run_end_date", _is_set("clear_run_end_date")),
    ("clear_run_case_ids", _is_set("clear_run_case_ids")),
    ("run_include_all", _is_set("run_include_all")),
    ("auto_close_run", _is_set("auto_close_run")),
    ("run_case_ids", _is_set("run_case_ids")),
    ("run_refs", _is_set("run_refs")),
    ("run_refs_action:update", _equals("run_refs_action", "update")),
    ("run_refs_action:delete", _equals("run_refs_action", "delete")),
    ("dynamic_filters", _is_set("dynamic_filters")),
    ("dynamic_filters_mode:2", _equals("dynamic_filters_mode", "2")),
]


def collect_features(environment) -> List[str]:
    """Return the tokens of the tracked options in use, capped at MAX_FEATURES."""
    features: List[str] = []
    for token, predicate in FEATURES:
        try:
            used = predicate(environment)
        except Exception:
            continue
        if used is True and token not in features:
            features.append(token)
            if len(features) >= MAX_FEATURES:
                break
    return features


def build_usage_metadata(environment) -> Dict:
    """Return the optional ``command`` / ``features`` entries; absent entries are omitted."""
    usage: Dict = {}
    command = normalize_command(getattr(environment, "cmd", None))
    if command:
        usage["command"] = command
    features = collect_features(environment)
    if features:
        usage["features"] = features
    return usage
