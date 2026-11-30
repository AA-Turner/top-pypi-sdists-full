import json
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor, wait

import requests as rq

from fivetran_connector_sdk_common.logger import Logging
from fivetran_connector_sdk_common.constants import AGENT_PLUGINS, SUPPORTED_AGENT_DISPLAY_NAMES, \
    AI_TOOLS_INSTALLATION_DOCS_URL, TOOLS_LATEST_VERSION_URL, TOOLS_PLUGIN_NAME, TOOLS_PLUGIN_SHORT_NAME
from fivetran_connector_sdk_common.helpers import print_library_log

# plugin statuses, shown next to each agent in the menu
NOT_INSTALLED = "not installed"
UP_TO_DATE = "up to date"
UPDATE_AVAILABLE = "update available"
STATUS_UNKNOWN = "status unknown"  # the installed or the latest version can't be read (e.g. Cursor has no command)

CHECK_TIMEOUT_SECONDS = 10  # all checks together; whatever is not known by then shows as unknown


def detect_installed_agents() -> dict:
    return {
        key: config["display_name"]
        for key, config in AGENT_PLUGINS.items()
        if shutil.which(config["cli_command"]) is not None
    }


def _print_plugin_install_guidance():
    print_library_log(
        "To install the plugin later, follow the AI tools guide:",
        log_icon=Logging.LogIcon.STEP,
    )
    print_library_log(AI_TOOLS_INSTALLATION_DOCS_URL, indent=True)


def _run_commands(commands: list) -> tuple | None:
    """Runs the commands in order with the terminal attached, so the agent's own output and prompts show.

    Returns None on success, else (failed command, reason); the reason is empty when the command exited non-zero.
    """
    for cmd in commands:
        try:
            result = subprocess.run(cmd)
        except OSError as e:
            return cmd, str(e)
        if result.returncode != 0:
            return cmd, ""
    return None


def _print_command_failure(verb: str, name: str, failure: tuple):
    cmd, reason = failure
    detail = f" ({reason})" if reason else ""
    print_library_log(f"failed to {verb} {name} plugin{detail}; to do it manually, run: {' '.join(cmd)}",
                      level=Logging.Level.WARNING, log_icon=Logging.LogIcon.FAILURE)
    _print_plugin_install_guidance()


def _print_plugin_update_guidance(config: dict):
    """Agents whose plugin can't be updated by init (no installed version to compare) get manual update steps."""
    print_library_log(f"to update the {config['display_name']} plugin, run:", log_icon=Logging.LogIcon.STEP)
    for cmd in config["update_commands"]:
        print_library_log(' '.join(cmd), indent=True)


def install_agent_plugin(agent_key: str) -> bool:
    config = AGENT_PLUGINS[agent_key]
    interactive = "interactive_install_steps" in config
    if interactive:  # the plugin isn't installed by these commands, so say what is happening, as before
        print_library_log(f"installing {config['display_name']} plugin", log_icon=Logging.LogIcon.STEP)
    failure = _run_commands(config["install_commands"])
    if failure:
        _print_command_failure("install", config["display_name"], failure)
        return False
    if interactive:
        for step in config["interactive_install_steps"]:
            print_library_log(step, indent=True)
        print_library_log("To finish installing the plugin, follow the steps above or see the AI tools guide:",
                          log_icon=Logging.LogIcon.STEP)
        print_library_log(AI_TOOLS_INSTALLATION_DOCS_URL, indent=True)
        _print_plugin_update_guidance(config)
    else:
        print_library_log(f"Installed Fivetran plugin for {config['display_name']}", log_icon=Logging.LogIcon.SUCCESS)
    return True


def _parse_installed_version(agent_key: str, output: str) -> str | None:
    if agent_key == "claude":
        return next((p["version"] for p in json.loads(output) if p.get("id") == TOOLS_PLUGIN_NAME), None)
    if agent_key == "codex":
        return next((p["version"] for p in json.loads(output)["installed"]
                     if p.get("pluginId") == TOOLS_PLUGIN_NAME), None)
    if agent_key == "gemini":
        # text output, e.g. "✓ fivetran-connector-sdk (0.5.17.11)"
        match = re.search(r"(?<!\S)" + re.escape(TOOLS_PLUGIN_SHORT_NAME) + r" \(v?([^)]+)\)", output)
        return match.group(1) if match else None
    if agent_key == "copilot":
        return next((p["version"] for p in json.loads(output)
                     if f"{p['name']}@{p['marketplace']}" == TOOLS_PLUGIN_NAME), None)
    return None


def get_installed_plugin_version(agent_key: str) -> str | None:
    """Returns the installed version, or None if the plugin is not installed. Raises if the check itself fails (the
    list command fails, times out or prints something unexpected), so a broken check is never mistaken for a missing
    plugin; the caller shows such an agent as status unknown."""
    list_command = AGENT_PLUGINS[agent_key]["list_command"]
    # no stdin: these run while the menu prompt owns the terminal, and an agent CLI that sees a terminal
    # may switch its input mode and leave it broken when interrupted
    result = subprocess.run(list_command, capture_output=True, text=True, timeout=10, check=True,
                            stdin=subprocess.DEVNULL)
    # Gemini prints its list to stderr
    return _parse_installed_version(agent_key, result.stdout or result.stderr)


def get_latest_plugin_version() -> str | None:
    """Returns the one version shared by all plugins, or None when it can't be read (offline, rate limited, ...)."""
    try:
        response = rq.get(TOOLS_LATEST_VERSION_URL, timeout=10)
        response.raise_for_status()
        return response.json()["version"]
    except (rq.RequestException, ValueError, KeyError, TypeError):
        return None


def update_agent_plugin(agent_key: str) -> bool:
    config = AGENT_PLUGINS[agent_key]
    failure = _run_commands(config["update_commands"])
    if failure:
        _print_command_failure("update", config["display_name"], failure)
        return False
    print_library_log(f"Updated {config['display_name']} plugin", log_icon=Logging.LogIcon.SUCCESS)
    return True


def is_agent_plugin_install_supported(agent_key: str) -> bool:
    config = AGENT_PLUGINS[agent_key]
    min_supported_version = config.get("min_supported_version")
    if min_supported_version is None:
        return True

    try:
        result = subprocess.run([config["cli_command"], "--version"], capture_output=True, text=True, timeout=30,
                                stdin=subprocess.DEVNULL)
    except (subprocess.TimeoutExpired, OSError):
        return True

    if result.returncode != 0:
        return True

    output = result.stdout or result.stderr
    match = re.search(r"(\d{1,5})\.(\d{1,5})\.(\d{1,5})", output)
    if not match:
        return True

    version = tuple(int(part) for part in match.groups())
    if version >= min_supported_version:
        return True

    detected_version = ".".join(str(part) for part in version)
    min_version = ".".join(str(part) for part in min_supported_version)
    print_library_log(
        f"detected {config['display_name']} {detected_version}; plugin setup requires {config['display_name']} {min_version} or newer",
        level=Logging.Level.WARNING,
        log_icon=Logging.LogIcon.FAILURE,
    )
    print_library_log(f"update {config['display_name']} and rerun agent setup", log_icon=Logging.LogIcon.STEP)
    _print_plugin_install_guidance()
    return False


def _get_agent_status(agent_key: str, name: str, installed_future, latest: str | None) -> dict:
    """Builds one agent's status from its installed-version check. A check that failed, did not finish in time
    or does not exist (installed_future is None) gives an unknown status."""
    agent = {"key": agent_key, "name": name, "installed": None, "latest": latest}
    if installed_future is None or not installed_future.done() or installed_future.exception():
        return {**agent, "status": STATUS_UNKNOWN}
    installed = installed_future.result()
    if installed is None:
        return {**agent, "status": NOT_INSTALLED}
    if latest is None:
        return {**agent, "installed": installed, "status": STATUS_UNKNOWN}
    status = UP_TO_DATE if latest == installed else UPDATE_AVAILABLE
    return {**agent, "installed": installed, "status": status}


def _get_statuses(detected: dict) -> list:
    """Checks the latest version and every agent's installed version in parallel, within CHECK_TIMEOUT_SECONDS."""
    executor = ThreadPoolExecutor(max_workers=len(detected) + 1)
    try:
        latest_future = executor.submit(get_latest_plugin_version)
        installed_futures = {key: executor.submit(get_installed_plugin_version, key)
                             for key in detected if "list_command" in AGENT_PLUGINS[key]}
        wait([latest_future, *installed_futures.values()], timeout=CHECK_TIMEOUT_SECONDS)
        latest = latest_future.result() if latest_future.done() else None
        return [_get_agent_status(key, name, installed_futures.get(key), latest) for key, name in detected.items()]
    finally:
        executor.shutdown(wait=False, cancel_futures=True)


def _status_label(agent: dict) -> str:
    if agent["status"] == UPDATE_AVAILABLE:
        return f"{UPDATE_AVAILABLE} ({agent['installed']} → {agent['latest']})"
    return agent["status"]


def _apply_agent_choice(agent: dict) -> bool:
    """Installs, updates or confirms the plugin for one agent, as its status says. Failures are reported, not raised."""
    key, name = agent["key"], agent["name"]
    if agent["status"] == UP_TO_DATE:
        print_library_log(f"{name} plugin already up to date", log_icon=Logging.LogIcon.SUCCESS)
        return True
    if not is_agent_plugin_install_supported(key):  # so an outdated CLI gets its upgrade guidance
        return False
    if agent["installed"] is None:  # not installed, or Cursor, whose install state can't be read
        return install_agent_plugin(key)
    return update_agent_plugin(key)


def _build_menu(statuses: list) -> dict:
    """Builds the menu text and numbers. Update all is offered when 2 or more plugins have an update available."""
    outdated = [s for s in statuses if s["status"] == UPDATE_AVAILABLE]
    name_width = max(len(s["name"]) for s in statuses) + 3

    lines = [f"{i}. {s['name']:<{name_width}}{_status_label(s)}" for i, s in enumerate(statuses, 1)]
    next_number = len(statuses) + 1
    update_all_number = None
    if len(outdated) >= 2:
        update_all_number = next_number
        lines.append(f"{next_number}. Update all ({', '.join(s['name'] for s in outdated)})")
        next_number += 1
    skip_number = next_number
    lines.append(f"{skip_number}. Skip AI setup")
    if outdated:
        lines.append("Selecting an agent with an update available will update it.")

    if update_all_number:
        default_number = update_all_number
    elif len(outdated) == 1:
        default_number = statuses.index(outdated[0]) + 1
    else:
        default_number = skip_number
    text = ("Which agent should we install or update the Fivetran plugin for?\n" + "\n".join(lines)
            + f"\nPlease enter your selection [Enter = {default_number}]: ")
    return {"text": text, "outdated": outdated, "update_all_number": update_all_number,
            "skip_number": skip_number, "default_number": default_number}


def _choose_agents(statuses: list) -> list | None:
    """Shows the menu and returns the agents (with their statuses) the user chose, or None to skip setup."""
    menu = _build_menu(statuses)
    choice = input(menu["text"]).strip()
    try:
        choice_number = int(choice) if choice else menu["default_number"]
    except ValueError:
        choice_number = 0
    if not 1 <= choice_number <= menu["skip_number"]:
        print_library_log("invalid choice; skipping agent setup", log_icon=Logging.LogIcon.FAILURE)
        return None

    if choice_number == menu["skip_number"]:
        print_library_log("skipping plugin setup", log_icon=Logging.LogIcon.STEP)
        _print_plugin_install_guidance()
        return None
    if choice_number == menu["update_all_number"]:
        return menu["outdated"]
    return [statuses[choice_number - 1]]


def setup_ai_agent() -> bool:
    """Returns True if every plugin the user chose is installed and current (installed, updated or already
    up to date)."""
    detected = detect_installed_agents()

    if not detected:
        print_library_log(
            f"no supported coding agents detected ({SUPPORTED_AGENT_DISPLAY_NAMES}); skipping plugin setup",
            log_icon=Logging.LogIcon.STEP,
        )
        _print_plugin_install_guidance()
        return False

    selected = _choose_agents(_get_statuses(detected))
    if selected is None:
        return False
    results = []
    for index, agent in enumerate(selected):
        if index:
            print()  # blank line between agents, since each prints its own output
        results.append(_apply_agent_choice(agent))
    return all(results)
