import os
import re
import ast
import argparse
import json
import sys
import tempfile
import time
import platform
import subprocess
import requests as rq
import pathspec
from dataclasses import dataclass
from enum import Enum

from typing import Any, Callable, Optional, Tuple
from zipfile import ZipFile, ZIP_DEFLATED


from fivetran_connector_sdk_common import __version__, constants
from fivetran_connector_sdk_common.logger import Logging
from fivetran_connector_sdk_common.helpers import config_root_dir, format_naming_for_display, print_library_log
from fivetran_connector_sdk_cli.cli_helpers import (
    telemetry,
    get_input_from_cli,
    validate_and_load_state,
    validate_and_load_configuration,
    PromptMode,
    resolve_confirmation
)
from fivetran_connector_sdk_common.constants import (
    OS_MAP,
    ARCH_MAP,
    UPLOAD_FILENAME,
    LAST_VERSION_CHECK_FIELD,
    CONFIG_FILE,
    OUTPUT_FILES_DIR,
    REQUIREMENTS_TXT,
    PYPROJECT_TOML,
    CONFIGURATION_JSON,
    DESTINATION_JSON,
    OPTIONS_FILENAME,
    FIVETRAN_API_KEY_ENV,
    FIVETRAN_DESTINATION_NAME_ENV,
    FIVETRAN_CONNECTION_NAME_ENV,
    PYPI_PACKAGE_DETAILS_URL,
    SIX_HOUR_IN_SEC,
    REQUEST_TIMEOUT_SECONDS,
    MAX_RETRIES,
    VIRTUAL_ENV_CONFIG,
    ROOT_FILENAME,
    ALWAYS_INCLUDED_FILES,
    EXCLUDED_DIRS,
    EXCLUDED_PIPREQS_DIRS,
    INSTALLATION_SCRIPT,
    INSTALLATION_SCRIPT_MISSING_MESSAGE,
    DRIVERS,
    UTF_8,
    CONNECTION_SCHEMA_NAME_PATTERN,
    UNDERSCORE_NAMING,
    FIVETRAN_NAMING_ENV,
    SOURCE_NAMING_VALUE,
    FIVETRAN_NAMING_VALUE,
    CONFIGURATION_FORM_FILENAME,
    RECOMMEND_STABLE_VERSION_MESSAGE,
    PACKAGE_LIST_MAX_PAGE_SIZE,
    PACKAGE_LIST_PAGE_PROGRESS_WIDTH,
    INVALID_API_KEY_MESSAGE,
)

SETUP_TESTS_RUNNING_MESSAGE = (
    "Running setup tests can take up to a few minutes; "
    "custom tests may take longer depending on your code and external APIs."
)


class NetworkingMethod(str, Enum):
    PROXY_AGENT = "ProxyAgent"
    DIRECTLY = "Directly"


def log_setup_tests_running() -> None:
    print_library_log(SETUP_TESTS_RUNNING_MESSAGE, log_icon=Logging.LogIcon.STEP)


def flag_name(field: str) -> str:
    """CLI flag for an option field: the argparse dest and the flag share the name, e.g. python_version -> --python-version."""
    return "--" + field.replace("_", "-")


def reject_empty(value: Any, source: str) -> Any:
    """Returns `value` unchanged, or exits if it was explicitly provided (not None) but is empty
    or whitespace-only (typically an unset shell variable), instead of silently falling back to
    a lower-precedence source. `source` names the environment variable or options-file field;
    empty flags are rejected earlier, by the argument parser.
    """
    if value is not None and not str(value).strip():
        print_library_log(f"{source} must not be empty", Logging.Level.SEVERE)
        sys.exit(1)
    return value


def _from_flag_or_environment(flag_value, environment_variable: str, description: str):
    """The value of a flag, or of its environment variable (logged) when the flag was not given."""
    value = flag_value if flag_value else None
    if not value:
        value = reject_empty(os.getenv(environment_variable, None), f"{environment_variable} environment variable")
        if value:
            print_library_log(
                f"reading {description} from {environment_variable} environment variable",
                Logging.Level.INFO, log_icon=Logging.LogIcon.INFO
            )
    return value

def get_destination_group(args):
    return _from_flag_or_environment(args.destination, FIVETRAN_DESTINATION_NAME_ENV, "destination name")

def get_connection_name(args):
    ft_connection = _from_flag_or_environment(args.connection, FIVETRAN_CONNECTION_NAME_ENV, "connection name")
    return validate_connection_name(ft_connection)

def get_api_key(args):
    return _from_flag_or_environment(args.api_key, FIVETRAN_API_KEY_ENV, "api key")

def get_python_version(args, prompt_mode: PromptMode):
    python_version = args.python_version
    if not python_version:
        # Only read the env var when the flag is absent; a shadowed empty value must not fail.
        env_python_version = reject_empty(os.getenv(constants.FIVETRAN_PYTHON_VERSION_ENV, None),
                                          f"{constants.FIVETRAN_PYTHON_VERSION_ENV} environment variable")
        if env_python_version:
            # Non-interactive modes can't prompt, so use the env var as-is instead of dropping it.
            if prompt_mode.is_non_interactive_mode:
                python_version = env_python_version
            else:
                python_version = get_input_from_cli("Provide your python version", env_python_version)
    return python_version

def get_hd_agent_id(args, prompt_mode: PromptMode):
    hd_agent_id = args.hybrid_deployment_agent_id
    if not hd_agent_id:
        # Only read the env var when the flag is absent; a shadowed empty value must not fail.
        env_hd_agent_id = reject_empty(os.getenv(constants.FIVETRAN_HD_AGENT_ID, None),
                                       f"{constants.FIVETRAN_HD_AGENT_ID} environment variable")
        if env_hd_agent_id:
            # Non-interactive modes can't prompt, so use the env var as-is instead of dropping it.
            if prompt_mode.is_non_interactive_mode:
                hd_agent_id = env_hd_agent_id
            else:
                hd_agent_id = get_input_from_cli("Provide the Hybrid Deployment Agent ID", env_hd_agent_id)
    return hd_agent_id

def get_proxy_id(args):
    return validate_proxy_id(getattr(args, "proxy_id", None))

def get_proxy_host_config_key(args):
    proxy_host_config_key = getattr(args, "proxy_host_config_key", None)
    return proxy_host_config_key.strip() if proxy_host_config_key else None

def get_package_id(args) -> Optional[str]:
    """Fetch and validate the --package-id flag for `fivetran deploy`."""
    package_id = getattr(args, "package_id", None)
    if package_id is None:
        return None
    return package_id.strip()

def get_state(args):
    if args.command.lower() == "deploy" and args.state:
        print_library_log(
            "unrecognised argument: '--state'; not supported by 'deploy'\nmanage connection state using the Fivetran API instead\nreference:https://fivetran.com/docs/connector-sdk/connector-development-and-configuration/state-management",
            Logging.Level.WARNING
        )
        sys.exit(1)
    state = args.state if args.state else os.getenv('FIVETRAN_STATE', None)
    try:
        return validate_and_load_state(args, state)
    except ValueError as e:  # a file that is not there, is not a file, or is not JSON
        print_library_log(f"invalid state error: {e}", level=Logging.Level.SEVERE, log_icon=Logging.LogIcon.FAILURE)
        sys.exit(1)

def validate_naming(naming):
    """Validate naming value, return uppercase or exit on error.

    Args:
        naming: The naming strategy value to validate. CLI/env callers always pass a str or
            None; an options-file profile value can be any TOML type, so a non-str, non-None
            value is coerced to str() before validation rather than silently treated as absent
            -- a wrong-type value is an invalid value, not a missing one.

    Returns:
        str: Uppercase validated naming value, or None if input is None or an empty string.
    """
    if naming is None or naming == "":
        return None
    if not isinstance(naming, str):
        naming = str(naming)
    value_upper = naming.strip().upper()
    if value_upper in (SOURCE_NAMING_VALUE, FIVETRAN_NAMING_VALUE):
        return value_upper
    print_library_log(
        f"Invalid naming strategy: '{naming}'. Must be 'FIVETRAN' or 'SOURCE' (case-insensitive).",
        Logging.Level.SEVERE)
    sys.exit(1)

def get_naming(args):
    """Fetch, validate, and format naming field from args or environment.

    Args:
        args: The command-line arguments namespace.

    Returns:
        str: The formatted naming strategy (e.g., "FIVETRAN_NAMING" or "SOURCE_NAMING"),
             or None if not explicitly set via CLI or environment variable.
    """
    naming = getattr(args, 'naming', None)
    if not naming:
        naming = reject_empty(os.getenv(FIVETRAN_NAMING_ENV, None), f"{FIVETRAN_NAMING_ENV} environment variable")

    validated = validate_naming(naming)
    return validated + UNDERSCORE_NAMING if validated else None


def get_configuration(args):
    configuration = args.configuration if args.configuration else None

    if not configuration:
        env_configuration = os.getenv('FIVETRAN_CONFIGURATION', None)
        if env_configuration:
            print_library_log(
                "reading configuration from FIVETRAN_CONFIGURATION environment variable",
                Logging.Level.INFO, log_icon=Logging.LogIcon.INFO
            )
            configuration = env_configuration
        else:
            json_filepath = os.path.join(args.project_path, CONFIGURATION_JSON)
            if os.path.exists(json_filepath):
                print_library_log(
                    "reading configuration from configuration.json found in project folder",
                    Logging.Level.INFO, log_icon=Logging.LogIcon.INFO
                )
                configuration = CONFIGURATION_JSON
            else:
                print_library_log("no configuration provided", Logging.Level.INFO)
                return None, None

    try:
        config_values = validate_and_load_configuration(args.project_path, configuration)
        return config_values, configuration
    except ValueError as e:
        print_library_log(f"invalid configuration error: {e}", level=Logging.Level.SEVERE, log_icon=Logging.LogIcon.FAILURE)
        sys.exit(1)


# What destination.json may hold that is a credential
_DESTINATION_CREDENTIALS = ("token", "client_secret", "s3.secret-access-key", "s3.session-token")


def get_destination_settings(project_path: str, destination_file: Optional[str] = None) -> dict:
    """The content of the destination file, which `fivetran run` writes to: the one given with `--destination-file`, or
    destination.json in the project folder. Exits if there is none or it is not JSON; what it says is checked by the core, which
    says what is wrong with it."""
    path = destination_file or os.path.join(project_path, DESTINATION_JSON)
    if not os.path.isfile(path):
        print_library_log(f"invalid destination error: Destination path is incorrect, cannot find file at the location {os.path.abspath(path)}",
                          level=Logging.Level.SEVERE, log_icon=Logging.LogIcon.FAILURE)
        sys.exit(1)
    name = destination_file or DESTINATION_JSON
    try:
        with open(path, "r", encoding=UTF_8) as f_in:
            destination = json.load(f_in)
    except (OSError, ValueError) as e:
        print_library_log(f"invalid destination error: cannot read {name}: {e}", level=Logging.Level.SEVERE,
                          log_icon=Logging.LogIcon.FAILURE)
        sys.exit(1)
    if not isinstance(destination, dict):  # null would be taken for no destination at all, and the run would write the local file
        found = {type(None): "null", list: "a list", str: "a string", bool: "true or false"}.get(type(destination), "a number")
        print_library_log(f"invalid destination error: {name} must hold a JSON object, not {found}",  # never what it holds: it may be a secret
                          level=Logging.Level.SEVERE, log_icon=Logging.LogIcon.FAILURE)
        sys.exit(1)
    print_library_log(f"reading destination from {destination_file or DESTINATION_JSON + ' found in project folder'}",
                      Logging.Level.INFO, log_icon=Logging.LogIcon.INFO)
    _warn_about_credentials(project_path, path, destination)
    return destination


def _warn_about_credentials(project_path: str, path: str, destination) -> None:
    """A credential written in the destination file is one that can be committed with it: say so unless the file is ignored. A
    file outside the project folder is not committed with it."""
    written = [key for key in _DESTINATION_CREDENTIALS
               if isinstance(destination.get(key), str) and "${" not in destination[key]]
    if not written:
        return
    try:
        relative = os.path.relpath(os.path.abspath(path), os.path.abspath(project_path)).replace(os.sep, "/")
    except ValueError:  # on another drive (Windows), so outside the project
        return
    if not relative.startswith("..") and not pathspec.PathSpec.from_lines("gitwildmatch", load_gitignore(project_path)).match_file(relative):
        print_library_log(
            f"{relative} holds credentials ({', '.join(sorted(written))}) as text. Keep it out of version control "
            f"(add it to .gitignore), or give them as ${{NAME}} to read them from the environment",
            Logging.Level.WARNING)


@dataclass
class DeployOptions:
    """Optional CLI flags for `fivetran deploy`. """
    configuration: Optional[dict] = None
    config_path: Optional[str] = None
    python_version: Optional[str] = None
    prompt_mode: PromptMode = PromptMode.INTERACTIVE
    naming: Optional[str] = None
    proxy_id: Optional[str] = None
    proxy_host_config_key: Optional[str] = None
    target_package_id: Optional[str] = None
    start_sync: bool = False


def load_config() -> Optional[dict]:
    """The settings in `_config.json`: {} if it is not there yet, None if it exists but cannot be read, so that it is left alone."""
    try:
        with open(os.path.join(config_root_dir(), CONFIG_FILE), 'r', encoding=UTF_8) as f_in:
            config = json.load(f_in)
    except FileNotFoundError:
        return {}
    except (OSError, ValueError):
        return None
    return config if isinstance(config, dict) else None


def update_config(**fields) -> None:
    """Sets these fields of `_config.json` and keeps every other one (the telemetry's too). The file is written through a temporary
    file so that it is never left half written, and it is not touched if it cannot be read."""
    config = load_config()
    if config is None:
        return
    config.update(fields)
    path = os.path.join(config_root_dir(), CONFIG_FILE)
    directory = os.path.dirname(path)
    os.makedirs(directory, mode=0o700, exist_ok=True)
    # The same owner-only permissions as the core's `settings.update`: the file holds the telemetry `actor_id`, and whichever of the
    # two writers saves last decides the mode of the file `os.replace` puts in place.
    fd, temp_path = tempfile.mkstemp(dir=directory, suffix=".tmp")
    try:
        with os.fdopen(fd, 'w', encoding=UTF_8) as f_out:
            json.dump(config, f_out, sort_keys=True)
        os.replace(temp_path, path)
    except BaseException:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise


def check_newer_version(version: str):
    """Periodically checks for a newer version of the SDK and notifies the user if one is available."""
    try:
        config = load_config()
        if config is None:
            return
        last_check = config.get(LAST_VERSION_CHECK_FIELD)
        # Is it time to check again? (a time in the future, from clock skew or an edited file, does not count as recent)
        if isinstance(last_check, (int, float)) and 0 <= (int(time.time()) - last_check) < SIX_HOUR_IN_SEC:
            return

        try:
            response = rq.get(PYPI_PACKAGE_DETAILS_URL, timeout=10)
            response.raise_for_status()
            data = json.loads(response.text)
            latest_version = data["info"]["version"]
            if tuple(int(x) for x in version.split('.')) < tuple(int(x) for x in latest_version.split('.')):
                print_library_log(f"fivetran-connector-sdk {latest_version} is available. (a newer release exists)", log_icon=Logging.LogIcon.LIGHTNING, level=Logging.Level.WARNING)
                print_library_log("run 'pip install --upgrade fivetran-connector-sdk' to update", log_icon=Logging.LogIcon.LIGHTNING, level=Logging.Level.WARNING)
        except (rq.RequestException, ValueError, KeyError, TypeError):
            # PyPI could not be reached, or its answer was not what we expect (no JSON, no version, or one that is not numbers)
            print_library_log("unable to check for a newer version of `fivetran-connector-sdk`", Logging.Level.WARNING)
        # Saved even when PyPI could not be reached, so that an offline run is not delayed again before six hours have passed
        update_config(**{LAST_VERSION_CHECK_FIELD: int(time.time())})
    except Exception:
        # version check is advisory; never abort commands due to unexpected error
        pass


def _warn_exit_usage(filename, line_no, func):
    print_library_log(
        f"avoid using {func} to exit from python code\nthis may cause the connector to hang\nraise an error instead at: {filename}:{line_no}\nreference: https://fivetran.com/docs/connector-sdk/technical-reference/connector-sdk-logs#exceptionhandling",
        Logging.Level.WARNING
    )


def _check_and_warn_attribute_exit(node):
    """Checks for the presence of 'exit()' in the AST node and warns if found."""
    if isinstance(node.func, ast.Name) and node.func.id == "exit":
        _warn_exit_usage(ROOT_FILENAME, node.lineno, "exit()")
    elif isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
        if node.func.attr == "_exit" and node.func.value.id == "os":
            _warn_exit_usage(ROOT_FILENAME, node.lineno, "os._exit()")
        if node.func.attr == "exit" and node.func.value.id == "sys":
            _warn_exit_usage(ROOT_FILENAME, node.lineno, "sys.exit()")


def exit_check(project_path):
    """Checks for the presence of 'exit()' in the calling code.
    Args:
        project_path: The absolute project_path to check exit in the connector.py file in the project.
    """
    # We expect the connector.py to catch errors or throw exceptions
    # This is a warning shown to let the customer know that we expect either the yield call or error thrown
    # exit() or sys.exit() in between some yields can cause the connector to be stuck without processing further upsert calls

    filepath = os.path.join(project_path, ROOT_FILENAME)
    with open(filepath, "r", encoding=UTF_8) as f:
        try:
            tree = ast.parse(f.read())
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    _check_and_warn_attribute_exit(node)
        except SyntaxError as e:
            print_library_log(f"SyntaxError in {ROOT_FILENAME}: {e}", Logging.Level.SEVERE)


def _fail_proxy_validation(message):
    print_library_log(message, Logging.Level.SEVERE)
    sys.exit(1)


def _resolve_proxy_host_key(configuration, proxy_host_config_key):
    proxy_host_key = proxy_host_config_key.strip()
    if proxy_host_key not in configuration:
        return _fail_proxy_validation(
            "The specified --proxy-host-config-key does not exist in configuration.json.")
    return proxy_host_key


def _detect_default_proxy_host_key(configuration):
    for key in ("host", "hosts"):
        if key in configuration:
            return key
    return _fail_proxy_validation(
        "Unable to determine the endpoint to proxy. "
        "Please specify the configuration key containing the host details using the --proxy-host-config-key flag, "
        "the options file, or the [tool.package-metadata] section of pyproject.toml, "
        "or add a 'host' or 'hosts' entry in configuration.json.")


def validate_proxy_configuration(configuration, proxy_id, proxy_host_config_key, hd_agent_id=None):
    """Validates deploy-time proxy configuration and resolves the proxy host config key.

    Args:
        configuration (dict): Parsed configuration.json contents.
        proxy_id (str): Proxy Agent ID supplied via --proxy-id.
        proxy_host_config_key (str): Optional key whose value holds host:port details.
        hd_agent_id (str): Optional Hybrid Deployment Agent ID; incompatible with proxy_id.

    Returns:
        str | None: The resolved proxy host key when proxying is enabled, otherwise None.
    """
    if proxy_id and hd_agent_id:
        return _fail_proxy_validation(
            "Proxy Agent is not supported in Hybrid Deployment connections.")

    if not proxy_id:
        if proxy_host_config_key:
            return _fail_proxy_validation(
                "--proxy-host-config-key is only supported when --proxy-id is provided.")
        return None

    if proxy_host_config_key:
        return _resolve_proxy_host_key(configuration, proxy_host_config_key)

    return _detect_default_proxy_host_key(configuration)


def is_connection_name_valid(connection: str):
    """Validates if the incoming connection schema name is valid or not.
    Args:
        connection (str): The connection schema name being validated.

    Returns:
        bool: True if connection name is valid.
    """

    pattern = re.compile(CONNECTION_SCHEMA_NAME_PATTERN)
    return pattern.match(connection)


def validate_connection_name(connection):
    """Validate a connection name, return it unchanged or exit on error. Shared by the CLI/env
    path (`get_connection_name`) and the options-file profile path, so both sources fail the
    same way for the same reason.

    Args:
        connection: The connection name to validate. CLI/env callers always pass a str or None;
            an options-file profile value can be any TOML type, so a non-str, non-None value is
            coerced to str() before validation -- a wrong-type value is invalid, not missing.

    Returns:
        str: The validated connection name, or None if input is None or an empty string (an
            empty connection is treated as not provided, not a validation failure).
    """
    if connection is None or connection == "":
        return None
    if not isinstance(connection, str):
        connection = str(connection)
    if not is_connection_name_valid(connection):
        print_library_log(f"invalid connection name: '{connection}'", Logging.Level.SEVERE)
        print_library_log(
            "connection names must use only [a-z0-9_] and begin with '_' or a lowercase letter",
            Logging.Level.SEVERE)
        sys.exit(1)
    return connection


def validate_proxy_id(proxy_id):
    """Validate a Proxy Agent ID, return it stripped or exit on error. Shared by the CLI path
    (`get_proxy_id`) and the options-file profile path. Unlike connection/naming, an empty
    proxy_id is an explicit error rather than "not provided".

    Args:
        proxy_id: The Proxy Agent ID to validate. CLI callers always pass a str or None; an
            options-file profile value can be any TOML type, coerced to str() first for the same
            reason as `validate_connection_name`/`validate_naming`.

    Returns:
        str: The stripped proxy_id, or None if input is None (key absent).
    """
    if proxy_id is None:
        return None
    if not isinstance(proxy_id, str):
        proxy_id = str(proxy_id)
    if not proxy_id.strip():
        print_library_log(
            "--proxy-id was provided with an empty value; please provide a valid Proxy Agent ID.",
            Logging.Level.SEVERE)
        sys.exit(1)
    return proxy_id.strip()


def update_base_url_if_required():
    config_file_path = os.path.join(config_root_dir(), CONFIG_FILE)
    if os.path.isfile(config_file_path):
        with open(config_file_path, 'r', encoding=UTF_8) as f:
            data = json.load(f)
            base_url = data.get('production_base_url')
            if base_url is not None:
                constants.PRODUCTION_BASE_URL = base_url
                print_library_log(f"using custom production url: {base_url}", log_icon=Logging.LogIcon.INFO)

def fetch_requirements_from_file(file_path: str) -> list[str]:
    """Reads the requirements file and returns a list of dependencies.

    Args:
        file_path (str): The path to the requirements file.

    Returns:
        list[str]: A list of dependencies as strings.
    """
    with open(file_path, 'r', encoding=UTF_8) as f:
        return f.read().splitlines()

def fetch_requirements_as_dict(file_path: str) -> dict:
    """Converts a list of dependencies from the requirements file into a dictionary.

    Args:
        file_path (str): The path to the requirements file.

    Returns:
        dict: A dictionary where keys are package names (lowercase) and
        values are the full dependency strings.
    """
    requirements_dict = {}
    if not os.path.exists(file_path):
        return requirements_dict
    for requirement in fetch_requirements_from_file(file_path):
        requirement = requirement.strip()
        if not requirement or requirement.startswith("#"):  # Skip empty lines and comments
            continue
        try:
            key = re.split(r"==|>=|<=|>|<", requirement)[0]
            requirements_dict[key.lower().replace('-', '_')] = requirement.lower()
        except ValueError:
            print_library_log(f"Invalid requirement format: '{requirement}'", Logging.Level.SEVERE)
    return requirements_dict

def validate_requirements_file(project_path: str, is_deploy: bool, version: str, prompt_mode: PromptMode = PromptMode.INTERACTIVE):
    """Validates the `requirements.txt` file against the project's actual dependencies.

    This method generates a temporary requirements file using `pipreqs`, compares
    it with the existing `requirements.txt`, and checks for version mismatches,
    missing dependencies, and unused dependencies. It will issue warnings, errors,
    or even terminate the process depending on whether it's being run for deployment.

    Args:
        project_path (str): The path to the project directory containing the `requirements.txt`.
        is_deploy (bool): If `True`, the method will exit the process on critical errors.
        version (str): The current version of the connector.
        prompt_mode (PromptMode): Controls how prompts are answered. Defaults to INTERACTIVE.

    """
    requirements_file_path = os.path.join(project_path, REQUIREMENTS_TXT)
    requirements_file_exists = os.path.exists(requirements_file_path)
    requirements = load_or_add_requirements_file(requirements_file_path)

    # copying packages of requirements file to tmp file to handle pipreqs fail use-case
    tmp_requirements_file_path = os.path.join(project_path, 'tmp_requirements.txt')
    copy_requirements_file_to_tmp_requirements_file(requirements_file_path, tmp_requirements_file_path)

    # Run the pipreqs command and capture stderr
    try:
        run_pipreqs_with_retries(is_deploy, project_path, tmp_requirements_file_path)
        tmp_requirements = fetch_requirements_as_dict(tmp_requirements_file_path)
        remove_unwanted_packages(tmp_requirements)
    finally:
        delete_file_if_exists(tmp_requirements_file_path)

    # remove corrupt requirements listed by pipreqs
    corrupt_requirements = [key for key in tmp_requirements if key.startswith("~")]
    for requirement in corrupt_requirements:
        del tmp_requirements[requirement]

    if not requirements_file_exists:
        if not tmp_requirements:
            delete_file_if_exists(requirements_file_path)
            return
        else:
            print_library_log("`requirements.txt` file not found in your project folder", Logging.Level.WARNING)

    update_version_requirements = verify_version_mismatch_deps(is_deploy, requirements, tmp_requirements, prompt_mode)
    update_missing_requirements = verify_missing_deps(is_deploy, requirements, tmp_requirements, prompt_mode)
    log_unused_deps_if_present(is_deploy, requirements, tmp_requirements)

    if update_version_requirements or update_missing_requirements:
        with open(requirements_file_path, "w", encoding=UTF_8) as file:
            file.write("\n".join(requirements.values()))
            print_library_log(f"`{REQUIREMENTS_TXT}` has been updated successfully.")
    elif not requirements:
        delete_file_if_exists(requirements_file_path)

    if is_deploy: print_library_log(f"Validation of {REQUIREMENTS_TXT} completed.")


def log_unused_deps_if_present(is_deploy, requirements, tmp_requirements, file_name=REQUIREMENTS_TXT):

    unused_deps = list(requirements.keys() - tmp_requirements.keys() -
                       {"fivetran_connector_sdk", "fivetran-connector-sdk", "requests"})
    if not unused_deps:
        return

    log_unused_deps(unused_deps, is_deploy, file_name)


def verify_missing_deps(is_deploy, requirements, tmp_requirements, prompt_mode: PromptMode = PromptMode.INTERACTIVE):
    missing_deps = {key: tmp_requirements[key] for key in (tmp_requirements.keys() - requirements.keys())}
    if not missing_deps:
        return False

    handle_missing_deps(missing_deps, is_deploy)
    if not is_deploy:
        return False

    if resolve_confirmation(
        f"Would you like us to update {REQUIREMENTS_TXT} to add missing dependent libraries? (y/N): ",
        default=False,
        prompt_mode=prompt_mode
    ):
        for requirement in missing_deps:
            requirements[requirement] = tmp_requirements[requirement]
        print_library_log(f"Successfully added missing dependencies to {REQUIREMENTS_TXT}.")
        return True
    print_library_log(
        f"Changes identified as missing dependencies for libraries have been ignored. These changes have NOT been made to {REQUIREMENTS_TXT}.")
    return False


def verify_version_mismatch_deps(is_deploy, requirements, tmp_requirements, prompt_mode: PromptMode = PromptMode.INTERACTIVE):
    version_mismatch_deps = {key: tmp_requirements[key] for key in
                             (requirements.keys() & tmp_requirements.keys())
                             if requirements[key] != tmp_requirements[key]}
    if not version_mismatch_deps:
        return False
    if not is_deploy:
        print_library_log(RECOMMEND_STABLE_VERSION_MESSAGE,
                          Logging.Level.INFO)
        print(version_mismatch_deps)
        return False

    print_library_log(RECOMMEND_STABLE_VERSION_MESSAGE,
                      Logging.Level.WARNING)
    print(version_mismatch_deps)
    if resolve_confirmation(
        f"Would you like us to update {REQUIREMENTS_TXT} to the current stable versions of the dependent libraries? (y/N): ",
        default=False,
        prompt_mode=prompt_mode
    ):
        for requirement in version_mismatch_deps:
            requirements[requirement] = tmp_requirements[requirement]
        print_library_log(
            f"Successfully updated {REQUIREMENTS_TXT} to the current stable versions of the dependent libraries.")
        return True
    print_library_log(
        f"Changes identified for libraries with version conflicts have been ignored. These changes have NOT been made to {REQUIREMENTS_TXT}.")
    return False


def run_pipreqs_with_retries(is_deploy, project_path, tmp_requirements_file_path):
    # Detect and exclude virtual environment directories
    venv_dirs = [name for name in os.listdir(project_path)
                 if os.path.isdir(os.path.join(project_path, name)) and
                 VIRTUAL_ENV_CONFIG in os.listdir(os.path.join(project_path, name))]

    ignored_dirs = EXCLUDED_PIPREQS_DIRS + venv_dirs

    attempt = 0
    while attempt < MAX_RETRIES:
        attempt += 1
        result = subprocess.run(
            ["pipreqs", project_path, "--savepath", tmp_requirements_file_path, "--ignore", ",".join(ignored_dirs)],
            stderr=subprocess.PIPE,
            text=True  # Ensures output is in string format
        )

        if result.returncode == 0:
            break

        print_library_log(f"attempt {attempt}: pipreqs check failed", Logging.Level.WARNING)

        if attempt < MAX_RETRIES:
            retry_after = 3 ** attempt
            print_library_log(f"retrying after {retry_after} seconds", Logging.Level.WARNING)
            time.sleep(retry_after)
        else:
            print_library_log(f"pipreqs failed after {MAX_RETRIES} attempts", Logging.Level.SEVERE)
            if result.stderr:
                print_library_log(f"pipreqs failed with error: {result.stderr.strip()}", Logging.Level.SEVERE)
            print_library_log(
                f"skipping requirements.txt validation; continuing with {'deploy' if is_deploy else 'debug'}",
                Logging.Level.WARNING)


def log_unused_deps(unused_deps, is_deploy, file_name=REQUIREMENTS_TXT):
    level = Logging.Level.WARNING if is_deploy else Logging.Level.INFO
    print_library_log("The following dependencies are not needed, "
                      f"they are already installed or not in use. Remove them from {file_name}:\n" + " ".join(unused_deps), level)

def handle_missing_deps(missing_deps, is_deploy, file_name=REQUIREMENTS_TXT):
    level = Logging.Level.SEVERE if is_deploy else Logging.Level.INFO
    print_library_log(f"Include the following dependency libraries in {file_name}, to be used by "
                      "Fivetran production. "
                      "For more information, see our docs: "
                      "https://fivetran.com/docs/connector-sdk/connector-development-and-configuration/project-dependencies\n" + 
                      " ".join(list(missing_deps.values())),
                      level)

def load_or_add_requirements_file(requirements_file_path):
    if os.path.exists(requirements_file_path):
        requirements = fetch_requirements_as_dict(requirements_file_path)
    else:
        with open(requirements_file_path, 'w', encoding=UTF_8):
            # Intentional empty block: Creating an empty requirements.txt file
            pass
        requirements = {}
    return requirements

def copy_requirements_file_to_tmp_requirements_file(requirements_file_path: str, tmp_requirements_file_path):
    if os.path.exists(requirements_file_path):
        requirements_file_content = fetch_requirements_from_file(requirements_file_path)
        with open(tmp_requirements_file_path, 'w') as file:
            file.write("\n".join(requirements_file_content))

def remove_unwanted_packages(requirements: dict):
    # remove the `fivetran_connector_sdk` and `requests` packages from requirements as we already pre-installed them.
    if requirements.get("fivetran_connector_sdk") is not None:
        requirements.pop("fivetran_connector_sdk")
    if requirements.get('requests') is not None:
        requirements.pop("requests")


def parse_pyproject_dependencies(pyproject_path: str) -> dict:
    """Parse [project.dependencies] from pyproject.toml into the same dict format
    as fetch_requirements_as_dict returns: {normalized_name: full_spec_string}.

    Args:
        pyproject_path (str): Path to the pyproject.toml file.

    Returns:
        dict: {normalized_name: full_spec_string} or empty dict if parsing fails.
    """
    try:
        import tomllib
        with open(pyproject_path, "rb") as f:
            data = tomllib.load(f)
    except Exception:
        print_library_log(f"failed to parse {PYPROJECT_TOML}", Logging.Level.SEVERE)
        sys.exit(1)

    deps = data.get("project", {}).get("dependencies", [])
    result = {}
    for dep in deps:
        # Split on first PEP 508 delimiter: version operators, extras ([), whitespace,
        # @ (URL refs: pkg @ https://...), ; (markers: pkg; python_version < "3.10")
        name = re.split(r"[\s><=!~\[@;]", dep)[0].strip()
        key = name.lower().replace("-", "_")
        result[key] = dep.strip().lower()
    return result


def validate_pyproject_file(project_path: str, is_deploy: bool, prompt_mode: PromptMode = PromptMode.INTERACTIVE):
    """Validates the `pyproject.toml` file against the project's actual dependencies.

    This method generates a temporary requirements file using `pipreqs`, compares
    it with the dependencies declared in `pyproject.toml`, and checks for version
    mismatches, missing dependencies, and unused dependencies. On deploy/package,
    surfaces `(Y/n)` prompts for version mismatches and missing dependencies —
    default `Y` continues, `n` aborts. Unused dependencies are logged without a
    prompt. The `pyproject.toml` file is never edited; users must fix issues manually.

    Args:
        project_path (str): The path to the project directory containing the `pyproject.toml`.
        is_deploy (bool): If `True`, use SEVERE/WARNING levels and prompt per issue category.
        prompt_mode (PromptMode): Controls how prompts are answered. Defaults to INTERACTIVE.
    """
    pyproject_path = os.path.join(project_path, PYPROJECT_TOML)
    requirements = parse_pyproject_dependencies(pyproject_path)

    # copying packages of pyproject.toml to tmp file
    tmp_requirements_file_path = os.path.join(project_path, 'tmp_requirements.txt')
    with open(tmp_requirements_file_path, 'w', encoding=UTF_8) as f:
        f.write("\n".join(requirements.values()))

    # Run the pipreqs command and capture stderr
    try:
        run_pipreqs_with_retries(is_deploy, project_path, tmp_requirements_file_path)
        tmp_requirements = fetch_requirements_as_dict(tmp_requirements_file_path)
        remove_unwanted_packages(tmp_requirements)
    finally:
        delete_file_if_exists(tmp_requirements_file_path)

    # remove corrupt requirements listed by pipreqs
    corrupt_requirements = [key for key in tmp_requirements if key.startswith("~")]
    for requirement in corrupt_requirements:
        del tmp_requirements[requirement]

    verify_pyproject_version_mismatch_deps(is_deploy, requirements, tmp_requirements, prompt_mode)
    verify_pyproject_missing_deps(is_deploy, requirements, tmp_requirements, prompt_mode)
    log_unused_deps_if_present(is_deploy, requirements, tmp_requirements, PYPROJECT_TOML)

    if is_deploy: print_library_log(f"Validation of {PYPROJECT_TOML} completed.")


def verify_pyproject_missing_deps(is_deploy, requirements, tmp_requirements, prompt_mode: PromptMode = PromptMode.INTERACTIVE):
    missing_deps = {key: tmp_requirements[key] for key in (tmp_requirements.keys() - requirements.keys())}
    if not missing_deps:
        return

    handle_missing_deps(missing_deps, is_deploy, PYPROJECT_TOML)
    if not is_deploy:
        return

    prompt_pyproject_continue_or_abort(
        f"Some libraries are imported but not declared in {PYPROJECT_TOML}. Continue? (Y/n):", prompt_mode)


def verify_pyproject_version_mismatch_deps(is_deploy, requirements, tmp_requirements, prompt_mode: PromptMode = PromptMode.INTERACTIVE):
    version_mismatch_deps = {key: tmp_requirements[key] for key in
                             (requirements.keys() & tmp_requirements.keys())
                             if requirements[key] != tmp_requirements[key]}
    if not version_mismatch_deps:
        return

    level = Logging.Level.WARNING if is_deploy else Logging.Level.INFO
    print_library_log(RECOMMEND_STABLE_VERSION_MESSAGE, level)
    print(version_mismatch_deps)
    if not is_deploy:
        return

    prompt_pyproject_continue_or_abort(
        f"Some libraries in {PYPROJECT_TOML} are not at the current stable version. Continue? (Y/n):", prompt_mode)


def prompt_pyproject_continue_or_abort(prompt_message: str, prompt_mode: PromptMode = PromptMode.INTERACTIVE):
    """Prompts the user to continue (default Y) or abort (n).

    Pressing Enter or any input other than `n`/`N` continues. Only an explicit
    `n`/`N` aborts the process. The pyproject.toml file is never edited.

    Args:
        prompt_message (str): The full prompt text to display, including the (Y/n) suffix.
        prompt_mode (PromptMode): Controls how prompts are answered. Defaults to INTERACTIVE.
    """
    if not resolve_confirmation(prompt_message, default=True, prompt_mode=prompt_mode):
        print_library_log(f"Aborting. Fix {PYPROJECT_TOML} and try again.", Logging.Level.SEVERE)
        sys.exit(1)


def package_project(project_path: str, deploy_key: str, configuration_form_method: Optional[Callable] = None) -> str:
    """Packages the project for deployment.

    Args:
        project_path (str): The path to the project directory.
        deploy_key (str): The deployment key.
        configuration_form_method: Optional callable returning a ConfigurationForm instance.

    Returns:
        str: The uploaded package ID.
    """
    # Create a new package for both new and existing connections.
    package_file_path = create_package(project_path, configuration_form_method)
    try:
        uploaded_package_id = upload_package(
            package_file_path,
            deploy_key,
        )
        if not uploaded_package_id:
            sys.exit(1)
        print_library_log(f"package id: {uploaded_package_id}", indent=True)
        return uploaded_package_id
    finally:
        delete_file_if_exists(package_file_path)
        # Clean up the auto-created files/ dir if deploy left it empty so user
        # content (e.g. state.json from prior debug runs) is preserved.
        remove_dir_if_empty(os.path.join(project_path, OUTPUT_FILES_DIR))


def validate_package_dependencies(project_path: str, prompt_mode: PromptMode):
    """Validates requirements.txt or pyproject.toml before packaging."""

    if prompt_mode != PromptMode.FORCE:
        pyproject_path = os.path.join(project_path, PYPROJECT_TOML)
        if os.path.exists(pyproject_path):
            validate_pyproject_file(project_path, True, prompt_mode)
        else:
            validate_requirements_file(project_path, True, __version__, prompt_mode)
    else:
        print_library_log(f"skipping dependency validation; {prompt_mode.value} is set")


def package_create(project_path: str, api_key: str, prompt_mode: PromptMode,
                   configuration_form_method: Optional[Callable] = None):
    """Packages connector code and uploads it as a new package."""
    validate_package_dependencies(project_path, prompt_mode)
    package_project(project_path, api_key, configuration_form_method)
    sys.exit(0)


def cleanup_uploaded_project(deploy_key: str, package_id: str):
    """Cleans up an orphaned package when connection creation fails.

    Args:
        deploy_key (str): The deployment key.
        package_id (str): The package ID to delete.
    """
    cleanup_result = cleanup_uploaded_code(deploy_key, package_id)
    if not cleanup_result:
        sys.exit(1)

def log_connection_success(response: rq.Response, is_new_connection: bool, connection_id: Optional[str],
                           start_sync: bool = False) -> None:
    """Logs connection creation or update success details.

    Args:
        response: The successful HTTP response from the API.
        is_new_connection: True if creating a new connection, False if updating.
        connection_id: The connection ID (provided for updates, extracted for creates).
        start_sync: True if the deploy asked for the sync to start, so a created connection is already active.
    """
    data = response.json()['data']
    # Extract connection_id from response if not provided (create case)
    conn_id = connection_id if connection_id else data['id']
    # Determine operation text and dashboard action based on flag
    operation = "created" if is_new_connection else "updated"
    if is_new_connection:
        dashboard_action = "to monitor the initial sync" if start_sync else "to start the initial sync"
    else:
        dashboard_action = "to monitor the connection sync" if start_sync else "to manage the connection"
    print_library_log(f"connection {operation}", log_icon=Logging.LogIcon.SUCCESS)
    print_library_log(f"connection id: {conn_id}", indent=True)
    print_library_log(f"runtime python version: {data['config']['python_version']}",
                      level=Logging.Level.INFO, indent=True)
    print_library_log(f"naming strategy: {format_naming_for_display(data['destination_schema_names'])}",
                      level=Logging.Level.INFO, indent=True)
    if start_sync:
        print_library_log("connection is active, sync is starting")
    print_library_log(f"visit the Fivetran dashboard {dashboard_action}:")
    print_library_log(f"https://fivetran.com/dashboard/connections/{conn_id}/status")


def handle_connection_response(
    response: rq.Response,
    package_id: str,
    deploy_key: str,
    expected_status: int,
    is_new_connection: bool,
    connection_id: Optional[str] = None,
    cleanup_package_on_failure: bool = True,
    start_sync: bool = False
) -> None:
    """Common handler for create/update connection responses.

    Args:
        response: The HTTP response from create/update connection API call.
        package_id: The package ID to cleanup if operation fails.
        deploy_key: The deployment key for cleanup operations.
        expected_status: The expected HTTP status code for success (e.g., 200 or 201).
        is_new_connection: True if creating a new connection, False if updating existing.
        connection_id: The connection ID (required for update, extracted from response for create).
        cleanup_package_on_failure: Whether to delete `package_id` on failure. Must be False
            when `package_id` is a pre-existing package this deploy call did not create
            (e.g. `fivetran deploy --package-id <id>`), since it may be shared by other
            connections and was not uploaded by this call.
        start_sync: True if the deploy asked for the sync to start (`--start-sync`).
    """
    if response.ok and response.status_code == expected_status:
        if are_setup_tests_failing(response):
            operation = "created" if is_new_connection else "updated"
            handle_failing_tests_message_and_exit(response, f"connection {operation} but setup tests failed")
        else:
            log_connection_success(response, is_new_connection, connection_id, start_sync)
    else:
        action = "create" if is_new_connection else "update"
        print_library_log(
            f"failed to {action} connection error: {response.json()['message']}",
            level=Logging.Level.SEVERE, log_icon=Logging.LogIcon.FAILURE)
        telemetry.record_api_error(response.status_code)
        if cleanup_package_on_failure:
            cleanup_uploaded_project(deploy_key, package_id)
        sys.exit(1)

def update_connection(id: str, name: str, group: str, config: dict, package_id: str, deploy_key: str, hd_agent_id: str,
                      proxy_agent_id: str = None, paused: bool = None):
    """Updates the connection with the given ID, name, group, configuration, and deployment key.

    Args:
        id (str): The connection ID.
        name (str): The connection name.
        group (str): The group name.
        config (dict): The configuration dictionary.
        package_id (str): The package ID.
        deploy_key (str): The deployment key.
        hd_agent_id (str): The hybrid deployment agent ID within the Fivetran system.
        proxy_agent_id (str): The Proxy Agent ID. Pass None to clear an existing proxy association.
        paused (bool): Whether to pause or unpause the connection. Pass None to leave unchanged.

    Returns:
        rq.Response: The response object.
    """
    if not config.get("secrets_list"):
        del config["secrets_list"]

    config["package_id"] = package_id
    json_payload = {
        "config": config,
        "run_setup_tests": True,
        "proxy_agent_id": proxy_agent_id,
    }

    if paused is not None:
        json_payload["paused"] = paused

    # hybrid_deployment_agent_id is optional when redeploying your connection.
    # Customer can use it to change existing hybrid_deployment_agent_id.
    if hd_agent_id:
        json_payload["hybrid_deployment_agent_id"] = hd_agent_id
    if proxy_agent_id:
        json_payload["networking_method"] = NetworkingMethod.PROXY_AGENT.value
    else:
        json_payload["networking_method"] = NetworkingMethod.DIRECTLY.value
        # Clear any stale proxy_host_config_key on the server so the connection
        # fully reverts to direct networking.
        config["proxy_host_config_key"] = None

    log_setup_tests_running()
    response = rq.patch(f"{constants.PRODUCTION_BASE_URL}/v1/connectors/{id}",
                        headers=_auth_headers(deploy_key),
                        json=json_payload,
                        timeout=REQUEST_TIMEOUT_SECONDS)

    return response

def handle_failing_tests_message_and_exit(resp, log_message):
    print_library_log(log_message, Logging.Level.SEVERE)
    print_failing_setup_tests(resp)
    connection_id = resp.json().get('data', {}).get('id')
    print_library_log(f"connection id: {connection_id}")
    sys.exit(1)

def are_setup_tests_failing(response) -> bool:
    """Checks for failed setup tests in the response and returns True if any test has failed, otherwise False."""
    response_json = response.json()
    setup_tests = response_json.get("data", {}).get("setup_tests", [])

    # Return True if any test has "FAILED" status, otherwise False
    return any(test.get("status") == "FAILED" or test.get("status") == "JOB_FAILED" for test in setup_tests)

def print_failing_setup_tests(response):
    """Checks for failed setup tests in the response and print errors."""
    response_json = response.json()
    setup_tests = response_json.get("data", {}).get("setup_tests", [])

    # Collect failed setup tests
    failed_tests = [test for test in setup_tests if
                    test.get("status") == "FAILED" or test.get("status") == "JOB_FAILED"]

    if failed_tests:
        print_library_log("failed setup tests:", level=Logging.Level.WARNING, log_icon=Logging.LogIcon.FAILURE)
        for test in failed_tests:
            print_library_log(f"test: {test.get('title')}", level=Logging.Level.WARNING, indent=True)
            print_library_log(f"status: {test.get('status')}", level=Logging.Level.WARNING, indent=True)
            print_library_log(f"message: {test.get('message')}", level=Logging.Level.WARNING, indent=True)

def get_connection_details(name: str, group: str, group_id: str, deploy_key: str) -> Optional[Tuple[str, str]]:
    """Retrieves the connection ID for the specified connection schema name, group, and deployment key.

    Args:
        name (str): The connection name.
        group (str): The group name.
        group_id (str): The group ID.
        deploy_key (str): The deployment key.

    Returns:
        Optional[Tuple[str, str]]: A tuple of (connection_id, service_type) if found, None otherwise.
    """
    resp = rq.get(f"{constants.PRODUCTION_BASE_URL}/v1/groups/{group_id}/connectors",
                  headers=_auth_headers(deploy_key),
                  params={"schema": name},
                  timeout=REQUEST_TIMEOUT_SECONDS)
    if not resp.ok:
        print_library_log(
            f"failed to list connections for destination '{group}'", level=Logging.Level.SEVERE, log_icon=Logging.LogIcon.FAILURE)
        telemetry.record_api_error(resp.status_code)
        sys.exit(1)

    if resp.json()['data']['items']:
        return resp.json()['data']['items'][0]['id'], resp.json()['data']['items'][0]['service']

    return None

def get_connection_detail(connection_id: str, deploy_key: str) -> Optional[dict]:
    """Fetches a connection's full detail via GET /v1/connections/{id} (API version 2).

    Used by field resolution to compare resolved values against the connection's current
    server-side state (for the migration-period required-field rule and resolved-value
    warnings). Best-effort: returns None on any failure (including request errors and
    malformed JSON) rather than exiting, since none of that is worth failing the deploy over --
    the deploy's own API calls will surface any genuine error (e.g. an invalid connection)
    independently.
    """
    try:
        resp = rq.get(f"{constants.PRODUCTION_BASE_URL}/v1/connections/{connection_id}",
                      headers={**_auth_headers(deploy_key), "Accept": "application/json;version=2"},
                      timeout=10)
        if not resp.ok:
            return None
        body = resp.json()
        return body.get("data") if isinstance(body, dict) else None
    except (rq.exceptions.RequestException, ValueError):
        return None

def get_destination_default_hd_agent_id(group_id: str, deploy_key: str) -> Optional[str]:
    """Fetches a destination's default Hybrid Deployment agent ID via GET /v1/destinations/{id}
    (the destination id and group id are the same value -- groups and destinations are mapped
    1:1). Used only to log the fallback a new connection on an HD destination will receive when
    hybrid_deployment_agent_id isn't resolved from any other source. Best-effort: returns None
    on any failure (including request errors and malformed JSON) or when the destination has no
    default agent configured.
    """
    try:
        resp = rq.get(f"{constants.PRODUCTION_BASE_URL}/v1/destinations/{group_id}",
                      headers={**_auth_headers(deploy_key), "Accept": "application/json;version=2"},
                      timeout=10)
        if not resp.ok:
            return None
        body = resp.json()
        data = body.get("data") if isinstance(body, dict) else None
        return data.get("hybrid_deployment_agent_id") if isinstance(data, dict) else None
    except (rq.exceptions.RequestException, ValueError):
        return None

def get_connection_package_id(connection_id: str, deploy_key: str) -> Optional[str]:
    """Fetches the package_id currently bound to a connection via GET /v1/connectors/{id}.

    Returns None only if the connection has no package bound. Exits(1) on any lookup
    failure instead, since callers use this to decide whether a package is safe to
    overwrite or already in use.
    """
    response = rq.get(
        f"{constants.PRODUCTION_BASE_URL}/v1/connectors/{connection_id}",
        headers=_auth_headers(deploy_key),
        timeout=REQUEST_TIMEOUT_SECONDS)
    if not response.ok:
        try:
            error_details = json.loads(response.text).get("message", response.text)
        except json.JSONDecodeError:
            error_details = response.text
        print_library_log(
            f"failed to fetch connection {connection_id}, error: {response.reason}: {error_details}",
            level=Logging.Level.SEVERE, log_icon=Logging.LogIcon.FAILURE)
        if response.status_code == 401:
            print_library_log(INVALID_API_KEY_MESSAGE, Logging.Level.SEVERE)
        telemetry.record_api_error(response.status_code)
        sys.exit(1)
    try:
        payload = response.json() or {}
    except json.JSONDecodeError:
        print_library_log(
            f"failed to parse connection, response: {response.text}",
            level=Logging.Level.SEVERE, log_icon=Logging.LogIcon.FAILURE)
        sys.exit(1)
    data = payload.get("data")
    if not data:
        print_library_log(
            f"failed to parse connection, response: {response.text}",
            level=Logging.Level.SEVERE, log_icon=Logging.LogIcon.FAILURE)
        sys.exit(1)
    return (data.get("config") or {}).get("package_id")

def create_connection(deploy_key: str, group_id: str, config: dict, hd_agent_id: str, package_id: str, naming: str,
                      proxy_agent_id: str = None, paused: bool = True) -> rq.Response:
    """Creates a new connection with the given deployment key, group ID, and configuration.

    Args:
        deploy_key (str): The deployment key.
        group_id (str): The group ID.
        config (dict): The configuration dictionary.
        hd_agent_id (str): The hybrid deployment agent ID within the Fivetran system.
        package_id (str): The package ID.
        naming (str): The formatted naming strategy (e.g., "FIVETRAN_NAMING" or "SOURCE_NAMING").
        proxy_agent_id (str): The Proxy Agent ID used for proxy routing.
        paused (bool): Whether the connection starts paused. Defaults to True.

    Returns:
        rq.Response: The response object.
    """
    print_library_log("creating connection", log_icon=Logging.LogIcon.STEP)
    config["package_id"] = package_id
    log_setup_tests_running()
    json_payload = {
        "group_id": group_id,
        "service": "connector_sdk",
        "config": config,
        "paused": paused,
        "run_setup_tests": True,
        "sync_frequency": "360",
        "destination_schema_names": naming or (FIVETRAN_NAMING_VALUE + UNDERSCORE_NAMING),
        "hybrid_deployment_agent_id": hd_agent_id
    }
    if proxy_agent_id:
        json_payload["proxy_agent_id"] = proxy_agent_id
        json_payload["networking_method"] = NetworkingMethod.PROXY_AGENT.value

    response = rq.post(f"{constants.PRODUCTION_BASE_URL}/v1/connectors",
                       headers=_auth_headers(deploy_key),
                       json=json_payload,
                       timeout=REQUEST_TIMEOUT_SECONDS)
    return response


def create_package(project_path: str, configuration_form_method: Optional[Callable] = None) -> str:
    """Creates a package file for the given project path.

    Args:
        project_path (str): The path to the project directory.
        configuration_form_method: Optional callable returning a ConfigurationForm instance.

    Returns:
        str: The path to the packaged zip file.
    """
    print_library_log("packaging project for upload", log_icon=Logging.LogIcon.STEP)
    extra_files = _generate_configuration_form_bytes(configuration_form_method)
    zip_file_path = zip_folder(project_path, extra_files=extra_files)
    print_library_log("project packaged for upload", log_icon=Logging.LogIcon.SUCCESS)
    return zip_file_path


def _generate_configuration_form_bytes(configuration_form_method: Optional[Callable] = None) -> dict:
    """Generates the serialized ConfigurationFormResponse bytes for bundling into the package.

    Returns a dict of {filename: bytes} to be written into the zip, with an empty
    file sentinel if no configuration_form is defined.

    Args:
        configuration_form_method: Optional callable returning a ConfigurationForm instance.

    Returns:
        dict: {CONFIGURATION_FORM_FILENAME: bytes}.
    """
    if not configuration_form_method:
        return {CONFIGURATION_FORM_FILENAME: b''}
    if Logging.LOG_LEVEL is None:
        Logging.LOG_LEVEL = Logging.Level.INFO
    try:
        return {CONFIGURATION_FORM_FILENAME: configuration_form_method()._to_proto().serialize_to_string()}
    except Exception as e:
        print_library_log(
            f"failed to package configuration form response: {e}",
            Logging.Level.SEVERE
        )
        sys.exit(1)


def load_gitignore(directory_path: str) -> list[str]:
    """Load pattern lines from a .gitignore file in the specified directory.

    Follows gitignore conventions:
    - Blank lines are ignored
    - Lines starting with # are treated as comments and ignored
    - Leading and trailing whitespace is stripped from patterns

    Args:
        directory_path (str): The directory path to check for .gitignore file.

    Returns:
        list[str]: A list of non-empty, non-comment pattern strings from the .gitignore file.
                   Returns an empty list if the file doesn't exist or cannot be read
                   (OSError is logged as a warning).
    """
    gitignore_path = os.path.join(directory_path, constants.GITIGNORE_FILENAME)
    if os.path.exists(gitignore_path):
        try:
            with open(gitignore_path, 'r', encoding=constants.UTF_8) as file:
                patterns = []
                for line in file:
                    # Strip leading/trailing whitespace
                    line = line.strip()
                    # Skip empty lines and comments
                    if line and not line.startswith('#'):
                        patterns.append(line)
                print_library_log(f"loaded .gitignore with {len(patterns)} patterns")
                return patterns
        except OSError as e:
            print_library_log(f"failed to read .gitignore at {gitignore_path}: {e}", level=Logging.Level.WARNING, log_icon=Logging.LogIcon.FAILURE)
            print_library_log("using empty ignore patterns", Logging.Level.WARNING)
            return []
    return []


def get_default_ignore_patterns() -> list[str]:
    """Get default exclusion pattern strings for backwards compatibility.

    These patterns replicate the hardcoded exclusions from the original implementation.

    Returns:
        list[str]: A list of default ignore pattern strings.
    """
    # Convert EXCLUDED_DIRS to pathspec patterns with trailing slashes for directory matching
    default_patterns = [directory + '/' for directory in EXCLUDED_DIRS]
    # Add pattern to exclude hidden files and directories (starting with .)
    default_patterns.append('.*')
    #Exclude configuration.json
    default_patterns.append(CONFIGURATION_JSON)
    # destination.json describes where `fivetran run` writes, may hold credentials, and is not used on Fivetran
    default_patterns.append(DESTINATION_JSON)
    # options.toml holds local deployment settings and is not used on Fivetran
    default_patterns.append(OPTIONS_FILENAME)
    return default_patterns


def normalize_path_for_matching(path: str) -> str:
    """Normalize path to POSIX-style for cross-platform pattern matching.

    Converts backslashes to forward slashes to ensure .gitignore patterns
    (which use gitwildmatch/POSIX syntax) work correctly on Windows.

    Args:
        path (str): Path with platform-specific separators

    Returns:
        str: Path with forward slashes (POSIX-style)
    """
    # Replace Windows backslashes with forward slashes
    # This is a no-op on Unix systems where os.sep is already '/'
    if os.sep != '/':
        return path.replace(os.sep, '/')
    return path


def transform_gitignore_patterns(patterns: list[str], directory_rel_path: str) -> list[str]:
    """Transform .gitignore patterns to be relative to project root.

    Patterns in nested .gitignore files are relative to their containing directory.
    This function transforms them to be relative to the project root for correct
    hierarchical pattern matching, following gitignore semantics.

    Args:
        patterns: Pattern strings from a .gitignore file
        directory_rel_path: Relative path from project root to the directory containing the .gitignore
                           (must use forward slashes - call normalize_path_for_matching first)

    Returns:
        Transformed patterns relative to project root

    Examples:
        >>> transform_gitignore_patterns(['/secret.py'], 'src')
        ['src/secret.py']  # Anchored pattern becomes relative to src/

        >>> transform_gitignore_patterns(['*.log'], 'src')
        ['src/**/*.log']  # Unanchored pattern matches recursively under src/

        >>> transform_gitignore_patterns(['!/important.log'], 'src')
        ['!src/important.log']  # Negation with anchored pattern
    """
    if not directory_rel_path or directory_rel_path == '.':
        # At project root, no transformation needed
        return patterns

    transformed = []
    for pattern in patterns:
        if not pattern:
            continue

        # Handle negation patterns
        is_negation = pattern.startswith('!')
        if is_negation:
            pattern = pattern[1:]  # Remove '!' temporarily

        # Transform based on pattern type
        if pattern.startswith('/'):
            # Anchored pattern: /foo -> dirpath/foo
            # Matches only direct children of the directory
            transformed_pattern = f"{directory_rel_path}/{pattern[1:]}"
        else:
            # Unanchored pattern: foo -> dirpath/**/foo
            # Matches anywhere recursively under the directory
            transformed_pattern = f"{directory_rel_path}/**/{pattern}"

        # Re-add negation if present
        if is_negation:
            transformed_pattern = f"!{transformed_pattern}"

        transformed.append(transformed_pattern)

    return transformed


def _collect_zip_contents(zipf, project_path, extra_files, skip_tracker):
    connector_file_exists = False
    custom_drivers_exists = False
    custom_driver_installation_script_exists = False
    configuration_form_pb_exists = False

    for root, files in dir_walker(project_path, skip_tracker=skip_tracker):
        if os.path.basename(root) == DRIVERS:
            custom_drivers_exists = True
        if INSTALLATION_SCRIPT in files:
            custom_driver_installation_script_exists = True
        for file in files:
            if file == ROOT_FILENAME:
                connector_file_exists = True
            file_path = os.path.join(root, file)
            arcname = os.path.relpath(file_path, project_path)
            zipf.write(file_path, arcname)

    for arcname, data in (extra_files or {}).items():
        if arcname == CONFIGURATION_FORM_FILENAME:
            configuration_form_pb_exists = True
        zipf.writestr(arcname, data)

    return connector_file_exists, custom_drivers_exists, custom_driver_installation_script_exists, configuration_form_pb_exists


def _validate_zip_contents(connector_file_exists, custom_drivers_exists, custom_driver_installation_script_exists, configuration_form_pb_exists):
    if not connector_file_exists:
        print_library_log(
            "connector.py not found in the project root\nthis file is required to start a sync and must be named in lowercase",
            Logging.Level.SEVERE)
        sys.exit(1)

    if custom_drivers_exists and not custom_driver_installation_script_exists:
        print_library_log(INSTALLATION_SCRIPT_MISSING_MESSAGE, Logging.Level.SEVERE)
        sys.exit(1)

    if not configuration_form_pb_exists:
        print_library_log(
            f"{CONFIGURATION_FORM_FILENAME} not found in the package",
            Logging.Level.SEVERE)
        sys.exit(1)


def zip_folder(project_path: str, extra_files: dict = None) -> str:
    """Zips the folder at the given project path.

    Args:
        project_path (str): The path to the project.
        extra_files (dict): Optional mapping of {arcname: bytes} for in-memory files to include.

    Returns:
        str: The path to the zip file.
    """
    # Derive zip filename from project folder name for better local file identification
    # Use absolute path to handle relative paths like '.'
    abs_project_path = os.path.abspath(project_path)
    project_name = os.path.basename(abs_project_path)
    upload_filename = f"{project_name}.zip" if project_name else UPLOAD_FILENAME
    upload_filepath = os.path.join(project_path, OUTPUT_FILES_DIR, upload_filename)
    os.makedirs(os.path.dirname(upload_filepath), exist_ok=True)
    skip_tracker = {'has_skipped': False}

    with ZipFile(upload_filepath, 'w', ZIP_DEFLATED) as zipf:
        connector_file_exists, custom_drivers_exists, custom_driver_installation_script_exists, configuration_form_pb_exists = \
            _collect_zip_contents(zipf, project_path, extra_files, skip_tracker)

    _validate_zip_contents(connector_file_exists, custom_drivers_exists, custom_driver_installation_script_exists, configuration_form_pb_exists)

    if skip_tracker['has_skipped']:
        print_library_log("ignored files based on .gitignore patterns during packaging")

    return upload_filepath

def _initialize_walker_patterns(top, project_root, parent_patterns):
    """Initialize patterns for directory walking.

    Args:
        top (str): The current directory being processed.
        project_root (str): The root of the project, or None on first call.
        parent_patterns (list[str]): Pattern strings from parent directories, or None on first call.

    Returns:
        tuple: (project_root, combined_patterns, combined_spec, has_negation)
            - project_root (str): The project root directory
            - combined_patterns (list[str]): Combined pattern strings
            - combined_spec (pathspec.PathSpec): Compiled pattern matcher
            - has_negation (bool): True if any negation patterns exist
    """
    if project_root is None:
        project_root = top
        parent_patterns = get_default_ignore_patterns()

    local_patterns = load_gitignore(top)

    if project_root != top:
        directory_rel_path = os.path.relpath(top, project_root)
        directory_rel_path = normalize_path_for_matching(directory_rel_path)
        local_patterns = transform_gitignore_patterns(local_patterns, directory_rel_path)

    combined_patterns = parent_patterns + local_patterns

    try:
        combined_spec = pathspec.PathSpec.from_lines('gitwildmatch', combined_patterns)
    except Exception as e:
        print_library_log(f"failed to parse .gitignore error: {e}", level=Logging.Level.SEVERE, log_icon=Logging.LogIcon.FAILURE)
        sys.exit(1)

    has_negation = any(pattern.strip().startswith('!') for pattern in combined_patterns if pattern.strip())

    return project_root, combined_patterns, combined_spec, has_negation


def _is_virtual_environment(path):
    """Check if a directory is a virtual environment.

    Treats inaccessible directories (OSError) as virtual environments to ensure they are skipped.

    Args:
        path (str): Path to the directory to check.

    Returns:
        bool: True if the directory is a virtual environment or inaccessible, False otherwise.
    """
    try:
        return VIRTUAL_ENV_CONFIG in os.listdir(path)
    except OSError as e:
        Logging.warning(f"Directory '{path}' could not be accessed and will be skipped as a virtual environment. Reason: {e}")
        return True


def _should_include_directory(path, project_root, combined_spec, has_negation):
    """Determine if a directory should be included in traversal.

    Args:
        path (str): Path to the directory.
        project_root (str): The project root directory.
        combined_spec (pathspec.PathSpec): Compiled pattern matcher.
        has_negation (bool): True if negation patterns exist.

    Returns:
        bool: True if the directory should be traversed, False if it should be skipped.
    """
    rel_path = os.path.relpath(path, project_root)
    normalized_rel_path = normalize_path_for_matching(rel_path)
    dir_match_path = normalized_rel_path + '/'

    if combined_spec.match_file(dir_match_path) and not has_negation:
        return False
    return True


def _should_include_file(path, project_root, combined_spec, has_negation):
    """Determine if a file should be included based on patterns.

    Args:
        path (str): Full path to the file.
        project_root (str): The project root directory.
        combined_spec (pathspec.PathSpec): Compiled pattern matcher.
        has_negation (bool): True if negation patterns exist.

    Returns:
        bool: True if the file should be included, False otherwise.
    """
    # Always include files in the allowlist regardless of exclusion patterns
    if os.path.basename(path) in ALWAYS_INCLUDED_FILES:
        return True

    # Check against .gitignore patterns
    rel_path = os.path.relpath(path, project_root)
    normalized_rel_path = normalize_path_for_matching(rel_path)

    if has_negation:
        # When negations exist, use check_file for detailed result
        check_result = combined_spec.check_file(normalized_rel_path)
        if check_result.include is None:
            # No pattern matched, include the file
            return True
        else:
            # pathspec's include field is inverted for gitignore semantics:
            # include=True means "matched exclusion pattern" (exclude file)
            # include=False means "matched negation pattern" (include file)
            return not check_result.include
    else:
        # Fast path when no negations exist
        if combined_spec.match_file(normalized_rel_path):
            # Matched an exclusion pattern
            return False
        # No match, include the file
        return True


def _classify_directory_entries(top, project_root, combined_spec, has_negation, skip_tracker):
    """Classify directory entries into directories to recurse and files to include.

    Args:
        top (str): The current directory being processed.
        project_root (str): The project root directory.
        combined_spec (pathspec.PathSpec): Compiled pattern matcher.
        has_negation (bool): True if negation patterns exist.
        skip_tracker (dict):  Mutable dict to track if files were skipped

    Returns:
        tuple: (dirs, files) - lists of directory and file names to process.
    """
    dirs = []
    files = []

    for name in os.listdir(top):
        path = os.path.join(top, name)
        is_dir = os.path.isdir(path)

        if is_dir:
            if _is_virtual_environment(path):
                continue

            if _should_include_directory(path, project_root, combined_spec, has_negation):
                dirs.append(name)
        else:
            if _should_include_file(path, project_root, combined_spec, has_negation):
                files.append(name)
            elif name!=CONFIGURATION_JSON:
                skip_tracker['has_skipped'] = True

    return dirs, files


def dir_walker(top, project_root=None, parent_patterns=None, skip_tracker=None):
    """Walks the directory tree starting at the given top directory with .gitignore support.

    This function supports hierarchical .gitignore files following gitignore behavior.
    Default exclusion patterns are applied automatically for backwards compatibility.

    All file types are included unless excluded by .gitignore patterns.

    Args:
        top (str): The top directory to start the walk.
        project_root (str, optional): Internal use only. Set automatically during recursion.
        parent_patterns (list[str], optional): Internal use only. Set automatically during recursion.
        skip_tracker (dict): Tracks if files were skipped

    Yields:
        tuple: A tuple containing the current directory path and a list of files (root, files).
    """
    if skip_tracker is None:
        skip_tracker = {'has_skipped': False}

    project_root, combined_patterns, combined_spec, has_negation = \
        _initialize_walker_patterns(top, project_root, parent_patterns)

    dirs, files = _classify_directory_entries(top, project_root, combined_spec, has_negation, skip_tracker)

    yield top, files

    for name in dirs:
        new_path = os.path.join(top, name)
        yield from dir_walker(new_path, project_root, combined_patterns, skip_tracker)


def upload_package(local_path: str, deploy_key: str) -> Optional[str]:
    """Uploads a connector package to Fivetran's package management system.

    Always creates a new package via POST.

    Args:
        local_path (str): The absolute path to the package zip file.
        deploy_key (str): Base64-encoded Fivetran API key.

    Returns:
        Optional[str]: The package ID if upload succeeded, None if failed.
    """
    print_library_log("uploading package", log_icon=Logging.LogIcon.STEP)
    url = f"{constants.PRODUCTION_BASE_URL}/v1/connector-sdk/packages"

    with open(local_path, 'rb') as f:
        response = rq.post(url, files={'file': f}, headers=_auth_headers(deploy_key), timeout=REQUEST_TIMEOUT_SECONDS)

    if response.ok:
        try:
            response_data = response.json()
        except json.JSONDecodeError as e:
            print_library_log(
                f"package upload succeeded but failed to parse response JSON: {e}. Response text: {response.text}",
                Logging.Level.SEVERE)
            return None

        package_id = response_data.get('data', {}).get('id')
        if not package_id:
            print_library_log(
                "package upload succeeded but response missing package ID. Response: " + str(response_data),
                Logging.Level.SEVERE)
            return None

        print_library_log("package uploaded", log_icon=Logging.LogIcon.SUCCESS)
        return package_id

    try:
        error_details = json.loads(response.text).get("message", response.text)
    except json.JSONDecodeError:
        error_details = response.text
    error_message = f"{response.reason}: {error_details}"
    print_library_log(f"failed to upload the package error: {error_message}", level=Logging.Level.SEVERE, log_icon=Logging.LogIcon.FAILURE)
    telemetry.record_api_error(response.status_code)
    if response.status_code == 401:
        print_library_log(INVALID_API_KEY_MESSAGE, Logging.Level.SEVERE)
    return None


def update_package(local_path: str, package_id: str, deploy_key: str) -> bool:
    """Replaces the artifact for an existing package via PATCH /v1/connector-sdk/packages/{id}.

    Args:
        local_path (str): The absolute path to the package zip file.
        package_id (str): The ID of the package to update.
        deploy_key (str): Base64-encoded Fivetran API key.

    Returns:
        bool: True if the update succeeded, False otherwise.
    """
    print_library_log(f"updating package {package_id}", log_icon=Logging.LogIcon.STEP)
    with open(local_path, 'rb') as f:
        response = rq.patch(
            f"{constants.PRODUCTION_BASE_URL}/v1/connector-sdk/packages/{package_id}",
            files={'file': f},
            headers=_auth_headers(deploy_key),
            timeout=REQUEST_TIMEOUT_SECONDS
        )
    if response.ok:
        print_library_log("package updated", log_icon=Logging.LogIcon.SUCCESS)
        print_library_log(f"package id: {package_id}", indent=True)
        return True
    try:
        error_details = json.loads(response.text).get("message", response.text)
    except json.JSONDecodeError:
        error_details = response.text
    error_message = f"{response.reason}: {error_details}"
    print_library_log(f"failed to update package {package_id} error: {error_message}", level=Logging.Level.SEVERE,
                      log_icon=Logging.LogIcon.FAILURE)
    telemetry.record_api_error(response.status_code)
    if response.status_code == 401:
        print_library_log(INVALID_API_KEY_MESSAGE, Logging.Level.SEVERE)
    return False


def update_package_project(
        project_path: str,
        package_id: str,
        deploy_key: str,
        configuration_form_method: Optional[Callable] = None) -> None:
    """Packages connector code and updates an existing package."""
    package_file_path = create_package(project_path, configuration_form_method)
    try:
        success = update_package(package_file_path, package_id, deploy_key)
        if not success:
            sys.exit(1)
    finally:
        delete_file_if_exists(package_file_path)
        remove_dir_if_empty(os.path.join(project_path, OUTPUT_FILES_DIR))


def confirm_shared_package_update(package_id: str, package: dict, prompt_mode: PromptMode) -> None:
    """Exits(1) if the package is used by more than 1 connection and the user declines to proceed."""
    connection_count = _package_connection_count(package)
    if connection_count > 1:
        prompt = get_package_update_prompt(package_id, connection_count)
        if not resolve_confirmation(prompt, False, prompt_mode):
            print_library_log("update cancelled", log_icon=Logging.LogIcon.FAILURE)
            sys.exit(1)


def package_update(project_path: str, package_id: str, api_key: str, prompt_mode: PromptMode,
                   configuration_form_method: Optional[Callable] = None):
    """Packages connector code and replaces the artifact for an existing package."""
    package = get_package(package_id, api_key)
    if package is None:
        print_library_log(f"package-id not found: {package_id}", level=Logging.Level.SEVERE,
                          log_icon=Logging.LogIcon.FAILURE)
        sys.exit(1)
    confirm_shared_package_update(package_id, package, prompt_mode)
    validate_package_dependencies(project_path, prompt_mode)
    update_package_project(project_path, package_id, api_key, configuration_form_method)
    sys.exit(0)


def package_delete(package_id: str, api_key: str) -> None:
    """Deletes an existing package. The API rejects the delete if the package is missing or has linked connections."""
    response = rq.delete(f"{constants.PRODUCTION_BASE_URL}/v1/connector-sdk/packages/{package_id}",
                         headers=_auth_headers(api_key),
                         timeout=REQUEST_TIMEOUT_SECONDS)
    if not response.ok:
        try:
            error_details = json.loads(response.text).get("message", response.text)
        except json.JSONDecodeError:
            error_details = response.text
        print_library_log(f"failed to delete package {package_id}, error: {response.reason}: {error_details}",
                          level=Logging.Level.SEVERE, log_icon=Logging.LogIcon.FAILURE)
        telemetry.record_api_error(response.status_code)
        sys.exit(1)
    print_library_log(f"deleted package: {package_id}", log_icon=Logging.LogIcon.SUCCESS)
    sys.exit(0)


def _report_page_progress(page_number: int) -> None:
    """Overwrites the current terminal line with the page number being fetched.

    No-op when stdout isn't a terminal (e.g. piped or redirected to a file), so
    logs and CI output never contain raw carriage-return characters.
    """
    if sys.stdout.isatty():
        sys.stdout.write(f"\r  fetching page {page_number}...".ljust(PACKAGE_LIST_PAGE_PROGRESS_WIDTH))
        sys.stdout.flush()


def _clear_page_progress() -> None:
    """Erases the in-place progress line so the next output starts on a clean line."""
    if sys.stdout.isatty():
        sys.stdout.write("\r" + " " * PACKAGE_LIST_PAGE_PROGRESS_WIDTH + "\r")
        sys.stdout.flush()


def _exit_on_list_packages_failure(response) -> None:
    """Logs the failure and exits(1) for a non-ok GET /v1/connector-sdk/packages response."""
    _clear_page_progress()
    try:
        error_details = json.loads(response.text).get("message", response.text)
    except json.JSONDecodeError:
        error_details = response.text
    print_library_log(
        f"failed to list packages error: {response.reason}: {error_details}",
        level=Logging.Level.SEVERE, log_icon=Logging.LogIcon.FAILURE)
    if response.status_code == 401:
        print_library_log(INVALID_API_KEY_MESSAGE, Logging.Level.SEVERE)
    telemetry.record_api_error(response.status_code)
    sys.exit(1)


def _parse_packages_page(response) -> dict:
    """Parses the 'data' object from a GET /v1/connector-sdk/packages response.
    Exits(1) with if the body isn't valid JSON.
    """
    try:
        return (response.json() or {}).get("data") or {}
    except json.JSONDecodeError:
        _clear_page_progress()
        print_library_log(
            f"failed to parse packages, response: {response.text}",
            level=Logging.Level.SEVERE, log_icon=Logging.LogIcon.FAILURE)
        sys.exit(1)


def get_package(package_id: str, deploy_key: str) -> Optional[dict]:
    """Fetches package metadata via GET /v1/connector-sdk/packages/{id}.

    Args:
        package_id (str): The package ID to look up.
        deploy_key (str): Base64-encoded Fivetran API key.

    Returns:
        Optional[dict]: The package object (with keys such as "id", "connection_ids"),
                        or None if no package exists with that ID.
    """
    response = rq.get(
        f"{constants.PRODUCTION_BASE_URL}/v1/connector-sdk/packages/{package_id}",
        headers=_auth_headers(deploy_key),
        timeout=REQUEST_TIMEOUT_SECONDS)
    if response.status_code == 404:
        return None
    if not response.ok:
        try:
            error_details = json.loads(response.text).get("message", response.text)
        except json.JSONDecodeError:
            error_details = response.text
        print_library_log(
            f"failed to fetch package {package_id}, error: {response.reason}: {error_details}",
            level=Logging.Level.SEVERE, log_icon=Logging.LogIcon.FAILURE)
        if response.status_code == 401:
            print_library_log(INVALID_API_KEY_MESSAGE, Logging.Level.SEVERE)
        telemetry.record_api_error(response.status_code)
        sys.exit(1)
    try:
        package = (response.json() or {}).get("data")
    except json.JSONDecodeError:
        print_library_log(
            f"failed to parse package, response: {response.text}",
            level=Logging.Level.SEVERE, log_icon=Logging.LogIcon.FAILURE)
        sys.exit(1)
    if not package:
        print_library_log(
            f"failed to fetch package, response: {response.text}",
            level=Logging.Level.SEVERE, log_icon=Logging.LogIcon.FAILURE)
        sys.exit(1)
    return package


def is_package_shared(package_id: str, deploy_key: str) -> bool:
    """Returns True if more than one connection currently uses this package.

    This backs a safety guard that blocks overwriting a shared package via the
    standard 1:1 deploy flow. If the lookup fails, we must not silently assume
    "not shared" and let the guard pass unverified — get_package()'s error
    handling (including its sys.exit(1) on non-404 failures) is allowed to
    propagate so the deploy stops rather than risk a silent shared-package overwrite.
    """
    package = get_package(package_id, deploy_key)
    return package is not None and _package_connection_count(package) > 1


def validate_connection_package_update(
        connection: str, current_package_id: Optional[str],
        target_package_id: Optional[str], deploy_key: str) -> None:
    """Exits before an existing connection's package is changed, if that's not needed or safe:

    - Without --package-id: exits(1) if the current package is shared with other
      connections or is visible (is_visible=true), so a standard deploy never
      silently overwrites a shared/visible package.
    - With --package-id: exits(0) as a no-op if the connection already uses that package.
    """
    if target_package_id:
        if current_package_id == target_package_id:
            print_library_log(f"connection '{connection}' already uses package '{target_package_id}'",
                              log_icon=Logging.LogIcon.FAILURE)
            sys.exit(0)
        return

    if not current_package_id:
        return

    package = get_package(current_package_id, deploy_key)
    if package is None:
        return

    is_shared = _package_connection_count(package) > 1
    is_visible = bool(package.get("visible"))

    if is_shared:
        print_library_log(
            f"cannot update connection '{connection}'; its package '{current_package_id}' is "
            "shared with other connections. Run 'fivetran deploy --connection <name> "
            "--destination <destination> --package-id <package-id>' to rebind a connection to a "
            "different package.",
            level=Logging.Level.SEVERE, log_icon=Logging.LogIcon.FAILURE)
        sys.exit(1)

    if is_visible:
        print_library_log(
            f"cannot update connection '{connection}'; its package '{current_package_id}' is "
            "visible. Run 'fivetran deploy --connection <name> "
            "--destination <destination> --package-id <package-id>' to rebind a connection to a "
            "different package.",
            level=Logging.Level.SEVERE, log_icon=Logging.LogIcon.FAILURE)
        sys.exit(1)


def list_packages(api_key: str, limit: Optional[int] = None) -> list:
    """Fetches all packages in the account via paginated GET /v1/connector-sdk/packages calls.

    Args:
        api_key (str): Base64-encoded Fivetran API key.
        limit (Optional[int]): Maximum number of packages to return. Fetches all packages
                                in the account when not provided.

    Returns:
        list: Package objects as returned by the API (each a dict with keys such as
              "id", "connection_ids").
    """
    url = f"{constants.PRODUCTION_BASE_URL}/v1/connector-sdk/packages"
    headers = _auth_headers(api_key)
    packages = []
    # Tracks cursors already followed, if a previously-seen cursor is detected, stop instead of paginating forever.
    seen_cursors = set()

    def next_page_size() -> int:
        # Requests exactly the remaining count needed, capped at the API's max page size,
        # so the total fetched never exceeds `limit`.
        if limit is None:
            return PACKAGE_LIST_MAX_PAGE_SIZE
        return min(limit - len(packages), PACKAGE_LIST_MAX_PAGE_SIZE)

    page_number = 0
    params = {"limit": next_page_size()}
    while True:
        page_number += 1
        _report_page_progress(page_number)
        response = rq.get(url, headers=headers, params=params, timeout=REQUEST_TIMEOUT_SECONDS)
        if not response.ok:
            _exit_on_list_packages_failure(response)

        data = _parse_packages_page(response)
        packages.extend(data.get("items", []))

        if limit is not None and len(packages) >= limit:
            _clear_page_progress()
            return packages

        next_cursor = data.get("next_cursor")
        if not next_cursor:
            _clear_page_progress()
            return packages

        if next_cursor in seen_cursors:
            _clear_page_progress()
            print_library_log(
                f"stopped listing packages early due to an unexpected result from the server; "
                f"showing {len(packages)} package(s) found.",
                level=Logging.Level.WARNING)
            return packages
        seen_cursors.add(next_cursor)

        params = {"cursor": next_cursor, "limit": next_page_size()}


def _package_connection_count(package: dict) -> int:
    """Returns the number of connections linked to a package, based on its connection_ids field."""
    return len(package.get("connection_ids") or [])


def _format_package_table(packages: list) -> str:
    """Formats packages into a left-aligned table of PACKAGE ID / CONNECTIONS columns.

    The PACKAGE NAME and VISIBLE columns are only included when the response carries those
    fields (the feature flag that populates them is enabled); otherwise they are omitted so the
    table does not show empty/placeholder values. Each column's width is derived from the longest
    value in it (or its header, if longer), so values of any length stay aligned.
    """
    show_name_and_visible = any(
        "package_name" in pkg or "visible" in pkg for pkg in packages)

    headers = ["PACKAGE ID"]
    if show_name_and_visible:
        headers += ["PACKAGE NAME", "VISIBLE"]
    headers.append("CONNECTIONS")

    rows = []
    for pkg in packages:
        row = [pkg.get("id", "")]
        if show_name_and_visible:
            row.append(pkg.get("package_name") or pkg.get("id", ""))
            row.append("true" if pkg.get("visible") else "false")
        row.append(str(_package_connection_count(pkg)))
        rows.append(row)

    # Every column except the last is padded to its widest value (or header) plus 4 spaces.
    widths = [
        max([len(headers[col])] + [len(row[col]) for row in rows]) + 4
        for col in range(len(headers) - 1)
    ]

    def format_row(cells: list) -> str:
        return "".join(
            f"{cell:<{widths[col]}}" if col < len(widths) else cell
            for col, cell in enumerate(cells))

    return "\n".join([format_row(headers)] + [format_row(row) for row in rows])


def package_list(api_key: str, limit: Optional[int] = None) -> None:
    """Fetches and prints all packages in the account with their connection counts."""
    if limit is not None and limit <= 0:
        print_library_log("--limit must be a positive integer", level=Logging.Level.SEVERE,
                           log_icon=Logging.LogIcon.FAILURE)
        sys.exit(1)
    print_library_log("fetching packages", log_icon=Logging.LogIcon.STEP)
    packages = list_packages(api_key, limit)
    if not packages:
        print_library_log("no packages found in account", log_icon=Logging.LogIcon.INFO)
        sys.exit(0)
    print(_format_package_table(packages))
    sys.exit(0)


def cleanup_uploaded_code(deploy_key: str, package_id: str) -> bool:
    """Deletes an orphaned package when connection creation fails.

    Args:
        deploy_key (str): The deployment key.
        package_id (str): The package ID to delete.

    Returns:
        bool: True if the cleanup was successful, False otherwise.
    """
    print_library_log(f"cleaning up orphaned package: {package_id}", log_icon=Logging.LogIcon.STEP)
    response = rq.delete(f"{constants.PRODUCTION_BASE_URL}/v1/connector-sdk/packages/{package_id}",
                         headers=_auth_headers(deploy_key),
                         timeout=REQUEST_TIMEOUT_SECONDS)
    if response.ok:
        print_library_log("cleaned up orphaned package", log_icon=Logging.LogIcon.SUCCESS)
        return True

    print_library_log(f"failed to cleanup orphaned package error: {response.reason}",
                      level=Logging.Level.SEVERE, log_icon=Logging.LogIcon.FAILURE)
    return False

def get_os_arch_suffix() -> str:
    """
    Returns the operating system and architecture suffix for the current operating system.
    """
    system = platform.system().lower()
    machine = platform.machine().lower()

    if system not in OS_MAP:
        raise RuntimeError(f"unsupported OS: {system}")

    plat = OS_MAP[system]

    if machine not in ARCH_MAP:
        raise RuntimeError(f"unsupported architecture '{machine}' for {plat}")

    return f"{plat}-{ARCH_MAP[machine]}"

def get_user_agent() -> str:
    """
    Returns the User-Agent string with SDK version, OS and architecture information.

    Returns:
        str: User-Agent string in format "fivetran-connector-sdk/{version}/{os}-{arch}"
    """
    return f"fivetran-connector-sdk/{__version__}/{get_os_arch_suffix()}"

def _auth_headers(key: str) -> dict:
    """Standard headers for authenticated Fivetran API requests."""
    return {
        "Authorization": f"Basic {key}",
        "User-Agent": get_user_agent()
    }

def get_group_info(group: str, deploy_key: str) -> tuple[str, str]:
    """Retrieves the group information for the specified group and deployment key.

    Args:
        group (str): The group name.
        deploy_key (str): The deployment key.

    Returns:
        tuple[str, str]: A tuple containing the group ID and group name.
    """
    groups_url = f"{constants.PRODUCTION_BASE_URL}/v1/groups"

    params = {"limit": 500}
    headers = _auth_headers(deploy_key)
    resp = rq.get(groups_url, headers=headers, params=params, timeout=REQUEST_TIMEOUT_SECONDS)

    if not resp.ok:
        print_library_log(
            f"request failed error: {resp.status_code}\n{INVALID_API_KEY_MESSAGE}",
            Logging.Level.SEVERE)
        telemetry.record_api_error(resp.status_code)
        sys.exit(1)

    data = resp.json().get("data", {})
    groups = data.get("items")

    if not groups:
        print_library_log("failed to deploy; no destinations defined in account", level=Logging.Level.SEVERE, log_icon=Logging.LogIcon.FAILURE)
        sys.exit(1)

    if not group:
        if len(groups) == 1:
            return groups[0]['id'], groups[0]['name']
        else:
            print_library_log(
                "failed to deploy; multiple destinations found and --destination not provided",
                level=Logging.Level.SEVERE, log_icon=Logging.LogIcon.FAILURE)
            sys.exit(1)

    while True:
        for grp in groups:
            if grp['name'] == group:
                return grp['id'], grp['name']
        next_cursor = data.get("next_cursor")
        if not next_cursor:
            break

        params = {"cursor": next_cursor, "limit": 500}
        resp = rq.get(groups_url, headers=headers, params=params, timeout=REQUEST_TIMEOUT_SECONDS)
        data = resp.json().get("data", {})
        groups = data.get("items", [])

    print_library_log(
        f"failed to deploy; destination '{group}' not found in account", level=Logging.Level.SEVERE, log_icon=Logging.LogIcon.FAILURE)
    sys.exit(1)


def delete_file_if_exists(file_path):
    if os.path.exists(file_path):
        os.remove(file_path)

def remove_dir_if_empty(dir_path):
    """Remove a directory only if it exists and is empty.
    Best-effort: silently ignores OSError if the removal cannot be completed.
    """
    try:
        if os.path.isdir(dir_path) and not os.listdir(dir_path):
            os.rmdir(dir_path)
    except OSError:
        pass


def _build_missing_param_msg(flag: str, env_var_name: str) -> str:
    """Build error message for a missing required parameter.

    Args:
        flag (str): The CLI flag name (e.g., '--destination')
        env_var_name (str): The environment variable name (e.g., FIVETRAN_DESTINATION_NAME)

    Returns:
        str: Formatted error message for the missing parameter
    """
    return f"{flag} is required; provide it via the {flag} flag or the {env_var_name} environment variable."


def validate_required_deploy_params(ft_group: str, ft_connection: str, ft_deploy_key: str) -> None:
    """Validate resolved deployment parameters and exit with errors if any are missing.

    Collects all missing required parameters, logs each error message, then exits once if any are missing.

    Args:
        ft_group (str): Resolved destination group name
        ft_connection (str): Resolved connection name
        ft_deploy_key (str): Resolved API key
    """
    missing = []
    if not ft_group:
        missing.append(_build_missing_param_msg(flag_name(constants.FIELD_DESTINATION), FIVETRAN_DESTINATION_NAME_ENV))
    if not ft_connection:
        missing.append(_build_missing_param_msg(flag_name(constants.FIELD_CONNECTION), FIVETRAN_CONNECTION_NAME_ENV))
    if not ft_deploy_key:
        missing.append(_build_missing_param_msg(flag_name(constants.API_KEY_FIELD), FIVETRAN_API_KEY_ENV))
    if missing:
        for msg in missing:
            print_library_log(msg, level=Logging.Level.SEVERE, log_icon=Logging.LogIcon.FAILURE)
        sys.exit(1)


def validate_required_package_params(api_key: Optional[str]) -> None:
    """Validate resolved package parameters and exit with an error if any are missing."""
    if not api_key:
        print_library_log(
            _build_missing_param_msg(flag_name(constants.API_KEY_FIELD), FIVETRAN_API_KEY_ENV),
            level=Logging.Level.SEVERE,
            log_icon=Logging.LogIcon.FAILURE)
        sys.exit(1)


def validate_configuration(configuration: dict | None):
    if configuration is None:
        print_library_log(
            "configuration is required; provide it via the --configuration flag, the FIVETRAN_CONFIGURATION environment variable, or by placing configuration.json in the project folder."
            "\nIf your connector does not require configuration, pass an empty configuration.json file."
            "\nFor more information, see https://fivetran.com/docs/connector-sdk/connector-development-and-configuration/configuration-json.",
            level=Logging.Level.SEVERE, log_icon=Logging.LogIcon.FAILURE)
        sys.exit(1)


def get_update_prompt(connection: str, group: str, configuration: dict | None, config_path: str = None):
    """
    Generates the warning prompt for overwriting an existing Fivetran connection.
    """
    if configuration:
        prompt = (
            f"connection '{connection}' already exists in destination '{group}'.\n"
            f"updating it will overwrite the existing code and merge configuration keys and values from {config_path} into the existing configuration.\n"
            "keys you don't include will keep their existing value. To delete a key, set its value to null.\n"
        )
    else:
        prompt = (
            f"connection '{connection}' already exists in destination '{group}'\n"
            "updating it will overwrite the existing code\n"
        )

    prompt += (
        "tip: consider downloading the existing connector code from the Fivetran dashboard\n"
        "continue with update? (y/N): "
    )

    return prompt


def get_rebind_prompt(connection: str, group: str, target_package_id: str, configuration: dict | None,
                      config_path: str = None) -> str:
    """
    Generates the warning prompt for rebinding an existing Fivetran connection to a different package.
    """
    if configuration:
        prompt = (
            f"connection '{connection}' already exists in destination '{group}'.\n"
            f"updating it will replace its code with package '{target_package_id}' "
            f"and merge configuration keys and values from {config_path} into the existing configuration.\n"
            "keys you don't include will keep their existing value. To delete a key, set its value to null.\n"
        )
    else:
        prompt = (
            f"connection '{connection}' already exists in destination '{group}'.\n"
            f"updating it will replace its code with package '{target_package_id}'.\n"
        )

    prompt += "continue with update? (y/N): "

    return prompt


def _option_strings(parser):
    """Every option string (e.g. "--yes", "-f") the parser, including its subparsers, defines."""
    names = set()
    for action in parser._actions:
        names.update(action.option_strings)
        if isinstance(action, argparse._SubParsersAction):
            for subparser in action.choices.values():
                names |= _option_strings(subparser)
    return names


def safe_option_names_from_argv(parser, argv):
    """Extract the names of the options the parser defines (e.g. --yes) from argv, excluding their values.

    Safe for telemetry: only option names defined by the parser are returned, so dash-prefixed values
    and anything after the "--" delimiter are never included.
    """
    known_options = _option_strings(parser)
    names = []
    for token in argv:
        if token == "--":
            break
        name = token.split("=", 1)[0]
        if name in known_options:
            names.append(name)
    return names


def attempted_command_from_argv(argv):
    """Best-effort extraction of the command token for telemetry when argument parsing itself fails."""
    for token in argv:
        if not token.startswith("-"):
            command = token.lower()
            return command if command in constants.VALID_COMMANDS else "unknown"
    return "unknown"


def attempted_subcommands_from_argv(argv):
    """Best-effort extraction of the `package` subcommands for telemetry when argument parsing itself fails.

    Only allowlisted subcommand names are returned, so user-supplied values are never included.
    """
    tokens = [token for token in argv if not token.startswith("-")]
    if len(tokens) > 1 and tokens[0].lower() == "package" and tokens[1].lower() in constants.PACKAGE_SUBCOMMANDS:
        return [tokens[1].lower()]
    return []


def attempted_command_for_telemetry(argv):
    """Best-effort command string (command plus any package subcommand) for telemetry
    when argument parsing fails before a parsed command is available."""
    command = attempted_command_from_argv(argv)
    subcommands = attempted_subcommands_from_argv(argv)
    return " ".join([command, *subcommands]) if subcommands else command
  
def get_package_update_prompt(package_id: str, connection_count: int) -> str:
    """
    Generates the warning prompt for updating a package used by more than 1 connection.
    """
    return (
        f"{connection_count} connections are linked to the package '{package_id}' and will use the updated code "
        "on their next sync.\n"
        "continue with the update? (y/N): "
    )
