# ---------------------------------------------------------------------------
# `--manual`: THE TASK REQUIRES THIS COMMAND, OR THE PERSON ASKED FOR IT. It does not set who
# controls the mode (`probe session control manual`). The CLI takes it out of every command line.
# ---------------------------------------------------------------------------

MANUAL_FLAG = "--manual"
#: Its old spelling: read exactly the same, printed nowhere (open chats, notes, scripts and the install pages hold it).
OLD_MANUAL_FLAG = "--directed"
#: Every spelling a command line may hold.
MANUAL_FLAGS = frozenset({MANUAL_FLAG, OLD_MANUAL_FLAG})
#: runtime.json's key (`service_api.cli_runtime.MANUAL_FLAG_KEY`): the CLI that wrote it takes `--manual`. An older CLI writes none.
RUNTIME_MANUAL_FLAG = "manual_flag"
_MANUAL_FLAG_WORD = re.compile(r"(?<![\w-])" + MANUAL_FLAG + r"(?![\w-])")


def drop_manual_flag(args: "list[str]") -> "list[str]":
    """These args (after `probe`) without the flag, in either spelling."""
    return [arg for arg in args if arg not in MANUAL_FLAGS]


def rewrite_manual_flag(text: str) -> str:
    """One of Probe's own texts, naming the flag as this machine's CLI takes it. The plugin and the CLI update on their
    own, so the hooks' copy of this file may be newer than the CLI: there a CLI that never said it takes `--manual`
    (older, or its runtime.json unreadable) gets the old spelling, which every CLI takes. The CLI's own copy changes
    nothing. Reads one small file, and only for a text that names the flag."""
    if MANUAL_FLAG not in text or not _is_hooks_copy() or _does_cli_take_manual():
        return text
    return _MANUAL_FLAG_WORD.sub(OLD_MANUAL_FLAG, text)


def _is_hooks_copy() -> bool:
    """Is this the plugin's copy (`_service_paths.py` beside it), not the CLI's own?"""
    return Path(__file__).with_name("_service_paths.py").exists()


def _does_cli_take_manual() -> bool:
    try:
        data = json.loads((service_root() / "runtime.json").read_text(encoding="utf-8"))
        if data.get(RUNTIME_MANUAL_FLAG) is not True:
            return False
        python = data.get("python")
        if python is not None and not os.access(python, os.X_OK):
            return False  # removed: the CLI in use is another one (`start.runtime_python`)
        # On a home several machines share, another one's CLI says nothing of this one's (`start.get_cli_python`).
        return data.get("machine") is None or data["machine"] == _load_hooks_sibling("_service_paths").install_key()
    except (OSError, ValueError, TypeError, AttributeError, RuntimeError, ImportError):
        return False


