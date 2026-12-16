from __future__ import annotations

import re
from collections.abc import Iterator
from itertools import takewhile

SHELLS = frozenset({"sh", "bash", "zsh", "dash", "ksh", "fish"})
SHELL_BREAKS = frozenset({";", "&&", "||", "|", "&", "(", ")", ";;", "|&", ";&", ";;&"})
REDIRECTS = frozenset({"<", ">", ">>", "<>", "<&", ">&", ">|", "&>", "&>>", "<<"})
HERE_TEXT = "<<<"
COMMAND_PREFIXES = frozenset(
    {
        "!",
        "and",
        "begin",
        "builtin",
        "command",
        "coproc",
        "do",
        "elif",
        "else",
        "env",
        "exec",
        "if",
        "nohup",
        "not",
        "or",
        "sudo",
        "then",
        "time",
        "until",
        "while",
        "{",
    }
)
PROGRAMS_THAT_START_NOTHING = frozenset(
    {
        "ack",
        "ag",
        "cat",
        "cd",
        "cp",
        "echo",
        "egrep",
        "fgrep",
        "grep",
        "ls",
        "mkdir",
        "mv",
        "printf",
        "rg",
        "rm",
        "touch",
        "which",
    }
)
FIRST_WORDS_THAT_START_NOTHING = frozenset(
    {
        "[",
        "[[",
        "case",
        "for",
        "man",
        "print",
        "select",
        "test",
        "type",
    }
)
PACKAGE_MANAGERS = frozenset(
    {
        "apk",
        "apt",
        "apt-get",
        "brew",
        "choco",
        "conda",
        "dnf",
        "pip",
        "pip3",
        "pipx",
        "port",
        "scoop",
        "snap",
        "winget",
        "yum",
        "zypper",
    }
)
PACKAGE_VERBS = frozenset(
    {
        "add",
        "info",
        "install",
        "list",
        "reinstall",
        "remove",
        "search",
        "show",
        "uninstall",
        "update",
        "upgrade",
    }
)
PACKAGE_OPTIONS_WITH_VALUES = frozenset(
    {
        "-c",
        "-o",
        "-t",
        "--cache-dir",
        "--config",
        "--installroot",
        "--option",
        "--releasever",
        "--target-release",
    }
)
PROGRAMS_THAT_RUN_TEXT = frozenset(
    {
        "cmd",
        "concurrently",
        "entr",
        "eval",
        "hyperfine",
        "parallel",
        "powershell",
        "pwsh",
        "screen",
        "ssh",
        "tmux",
        "trap",
        "watch",
    }
)
SHELL_TEXT_FLAG = re.compile(r"-[A-Za-z]*c[A-Za-z]*|--command")
TEXT_FLAGS = {
    **dict.fromkeys(SHELLS, SHELL_TEXT_FLAG),
    "brew": re.compile(r"--cmd"),
    "env": re.compile(r"-[A-Za-z]*S|--split-string"),
    "flock": SHELL_TEXT_FLAG,
    "nix": re.compile(r"-c|--command"),
    "nix-shell": re.compile(r"--run|--command"),
    "npm": re.compile(r"-c|--call"),
    "npx": re.compile(r"-c|--call"),
    "runuser": SHELL_TEXT_FLAG,
    "script": SHELL_TEXT_FLAG,
    "sg": SHELL_TEXT_FLAG,
    "su": SHELL_TEXT_FLAG,
}
REBASE_TEXT_FLAG = re.compile(r"-x|--exec")
LANGUAGES = re.compile(
    r"(?:python|pypy|node|deno|bun|perl|ruby|php|osascript|[gmn]?awk)[0-9.]*"
)
CODE_FLAG = re.compile(r"-[A-Za-z]*[ceEpr]|--eval|--print")
PROGRAMS_FED_BY_INPUT = frozenset({"xargs", "parallel"})
GIT_OPTIONS_WITH_VALUES = frozenset(
    {
        "-C",
        "-c",
        "--attr-source",
        "--config-env",
        "--git-dir",
        "--namespace",
        "--super-prefix",
        "--work-tree",
    }
)
GIT_COMMANDS_THAT_NEVER_PUSH = frozenset(
    {
        "add",
        "blame",
        "branch",
        "cat-file",
        "checkout",
        "cherry-pick",
        "clone",
        "commit",
        "config",
        "describe",
        "diff",
        "fetch",
        "grep",
        "help",
        "init",
        "log",
        "ls-files",
        "merge",
        "mv",
        "notes",
        "pull",
        "reflog",
        "remote",
        "reset",
        "restore",
        "rev-list",
        "rev-parse",
        "rm",
        "shortlog",
        "show",
        "stash",
        "status",
        "switch",
        "tag",
        "worktree",
    }
)
GIT_COMMANDS_THAT_PUSH = frozenset({"push", "send-pack", "http-push"})
GIT_PROGRAMS_THAT_PUSH = frozenset(f"git-{name}" for name in GIT_COMMANDS_THAT_PUSH)
GIT_COMMANDS_WITH_THEIR_OWN_PUSH = frozenset({"subtree", "lfs"})
GIT_COMMANDS_THAT_RUN_A_COMMAND = {"submodule": "foreach", "bisect": "run"}
GIT_SETTING_FLAGS = frozenset({"-c", "--config-env"})
PROGRAMS_THAT_MAY_WRITE = frozenset(
    {"git", "gh", *GIT_PROGRAMS_THAT_PUSH, *TEXT_FLAGS, *PACKAGE_MANAGERS}
)
PACKAGE_SETTING_FLAG = re.compile(r"-o|--option")
GH_OPTIONS_WITH_VALUES = frozenset({"-R", "--repo"})
GH_COMMAND = re.compile(r"[A-Za-z][\w-]*|[${].*", re.DOTALL)
LOOKUP_FLAG = re.compile(r"-[pvV]*[vV][pvV]*")
ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\+?=")
ROUGH_WORD = re.compile(r"&&|\|\||[;&|()\n]|[^\s;&|()]+")
BREAK = re.compile(r";;&|;;|;&|&&|\|\||\|&|[;&|()\n]")
REDIRECT = re.compile(r"&>>|&>|<<<|<<|<>|<&|>>|>&|>\||>|<")
HERE_DOCUMENT = re.compile(r"<<(-?)[ \t]*(['\"\\]?)([A-Za-z0-9_.-]+)['\"]?")
PLAIN = re.compile(r"[^\s\\'\"`$<>;&|()#]+")
PLAIN_IN_QUOTES = re.compile(r"[^\\\"`$]+")
BACKTICKS = re.compile(r"`((?:[^`\\]|\\.)*)`?", re.DOTALL)
CODE_PUNCTUATION = re.compile(r"[\[\]'\"{}\\]|,\s*")
ANSI_C_QUOTE = re.compile(r"\$'((?:[^'\\]|\\.)*)'", re.DOTALL)
ANSI_C_ESCAPE = re.compile(
    r"\\(x[0-9A-Fa-f]{1,2}|u[0-9A-Fa-f]{1,4}|U[0-9A-Fa-f]{1,8}|[0-7]{1,3}|c.|.)",
    re.DOTALL,
)
ANSI_C_LETTERS = {
    "a": "\a",
    "b": "\b",
    "e": "\x1b",
    "E": "\x1b",
    "f": "\f",
    "n": "\n",
    "r": "\r",
    "t": "\t",
    "v": "\v",
    "\\": "\\",
    "'": "'",
    '"': '"',
    "?": "?",
}


def _ansi_c_character(escape: re.Match[str]) -> str:
    code = escape[1]
    if code[0] in "xuU":
        return chr(min(int(code[1:], 16), 0x10FFFF))
    if code[0] in "01234567":
        return chr(int(code, 8))
    if code[0] == "c" and len(code) == 2:
        return chr(ord(code[1]) & 31)
    return ANSI_C_LETTERS.get(code, "\\" + code)


def _ansi_c_text(body: str) -> str:
    return ANSI_C_ESCAPE.sub(_ansi_c_character, body)


def _rough_words(text: str) -> list[str]:
    return [
        ";" if word == "\n" else word.strip("'\"")
        for word in ROUGH_WORD.findall(text.replace("`", ";"))
    ]


def _here_document(
    text: str, at: int, search_from: int
) -> tuple[str, int, bool, int] | None:
    start = HERE_DOCUMENT.match(text, at)
    if start is None or search_from < 0:
        return None
    tabs = r"\t*" if start[1] else ""
    last_line = re.compile(rf"\n{tabs}{re.escape(start[3])}(?=\n|\Z)")
    end = last_line.search(text, search_from)
    if end is None:
        return None
    body = text[search_from + 1 : end.start()]
    return body, start.end(), start[2] == "", end.end()


def _read_shell(text: str, at: int = 0, nested: bool = False) -> tuple[list[str], int]:
    words: list[str] = []
    inner: list[str] = []
    word: str | None = None
    quote_start = -1
    depth = 0
    line_end = body_end = -1

    def finish() -> None:
        nonlocal word
        if word is not None:
            words.append(word)
        word = None

    while at < len(text):
        char = text[at]
        in_quotes = quote_start >= 0
        plain = (PLAIN_IN_QUOTES if in_quotes else PLAIN).match(text, at)
        if plain is not None:
            word = (word or "") + plain[0]
            at = plain.end()
        elif char == "\\":
            escaped = text[at + 1 : at + 2]
            if escaped != "\n":
                kept = "\\" if in_quotes and escaped not in '$`"\\' else ""
                word = (word or "") + kept + escaped
            at += 2
        elif char == "`":
            ticks = BACKTICKS.match(text, at)
            assert ticks is not None
            inner += [";", *shell_words(ticks[1].replace("\\`", "`"))]
            word = (word or "") + ticks[0]
            at = ticks.end()
        elif text.startswith("$(", at) or (
            not in_quotes and text.startswith(("<(", ">("), at)
        ):
            found, end = _read_shell(text, at + 2, nested=True)
            inner += [";", *found]
            word = (word or "") + text[at:end]
            at = end
        elif char == '"':
            word = word or ""
            quote_start = -1 if in_quotes else at
            at += 1
        elif not in_quotes and (ansi := ANSI_C_QUOTE.match(text, at)) is not None:
            word = (word or "") + _ansi_c_text(ansi[1])
            at = ansi.end()
        elif not in_quotes and text.startswith('$"', at):
            at += 1
        elif in_quotes or char == "$" or (char == "#" and word is not None):
            word = (word or "") + char
            at += 1
        elif char == "'":
            end = text.find("'", at + 1)
            if end < 0:
                quote_start = at
                break
            word = (word or "") + text[at + 1 : end]
            at = end + 1
        elif char == "#":
            end = text.find("\n", at)
            at = len(text) if end < 0 else end
        elif (redirect := REDIRECT.match(text, at)) is not None:
            if word is not None and word.isdigit():
                word = None
            finish()
            search_from = body_end if line_end >= at else text.find("\n", at)
            document = (
                _here_document(text, at, search_from) if redirect[0] == "<<" else None
            )
            if document is None:
                words.append(redirect[0])
                at = redirect.end()
            else:
                line_end = line_end if line_end >= at else search_from
                body, at, expands, body_end = document
                words += [HERE_TEXT, body]
                if expands:
                    inner += shell_words(f'"{body.replace(chr(34), " ")}"')[1:]
        elif (stop := BREAK.match(text, at)) is not None:
            finish()
            if stop[0] == ")" and nested and depth == 0:
                return [*words, *inner], at + 1
            depth += {"(": 1, ")": -1}.get(stop[0], 0)
            words.append(";" if stop[0] == "\n" else stop[0])
            at = body_end if at == line_end else stop.end()
        else:
            finish()
            at += 1
    if quote_start >= 0:
        return [*words, *_rough_words(text[quote_start:]), *inner], len(text)
    finish()
    return [*words, *inner], len(text)


def shell_words(text: str) -> list[str]:
    return _read_shell(text.replace("\r\n", "\n").replace("\r", "\n"))[0]


def _code_words(code: str) -> list[str]:
    return shell_words(CODE_PUNCTUATION.sub(" ", code))


def _commands(words: list[str]) -> list[list[str]]:
    commands: list[list[str]] = [[]]
    is_target = False
    for word in words:
        if is_target:
            is_target = False
        elif word in REDIRECTS or word == HERE_TEXT:
            is_target = True
        elif word in SHELL_BREAKS:
            commands.append([])
        else:
            commands[-1].append(word)
    return [command for command in commands if command]


def _program_name(word: str) -> str:
    return re.split(r"[\\/]", word)[-1].lower().removesuffix(".exe")


def _has_space(word: str) -> bool:
    return any(char.isspace() for char in word)


def _after_options(words: list[str], with_values: frozenset[str]) -> list[str]:
    at = 0
    while at < len(words) and words[at].startswith("-"):
        at += 2 if words[at] in with_values else 1
    return words[at:]


def _attached_text(flag: re.Pattern[str], word: str) -> list[str]:
    if not word.startswith("-") or word.startswith("--"):
        return []
    for end in range(2, len(word)):
        if flag.fullmatch(word[:end]) is not None:
            return [word[end:]]
    return []


def _texts_after(flag: re.Pattern[str], words: list[str]) -> Iterator[str]:
    for at, word in enumerate(words):
        name, has_value, value = word.partition("=")
        if flag.fullmatch(name) is None:
            yield from _attached_text(flag, word)
        elif has_value:
            yield value
        else:
            yield from _after_options(words[at + 1 :], frozenset())[:1]


def _text_writes(text: str) -> bool:
    words = shell_words(text)
    if len(words) == 1 and words[0] != text and _has_space(words[0]):
        return _text_writes(words[0])
    return writes_to_github(words)


def _git_settings(words: list[str]) -> Iterator[tuple[str, str]]:
    at = 0
    while at < len(words) and words[at].startswith("-"):
        flag, has_value, value = words[at].partition("=")
        if flag in GIT_SETTING_FLAGS and has_value:
            yield flag, value
        elif words[at] in GIT_SETTING_FLAGS and at + 1 < len(words):
            yield words[at], words[at + 1]
        at += 2 if words[at] in GIT_OPTIONS_WITH_VALUES else 1


def _git_setting_writes(flag: str, setting: str) -> bool:
    key, _, value = setting.partition("=")
    is_alias = key.lower().startswith("alias.")
    if flag == "--config-env":
        return is_alias
    if is_alias and not value.startswith("!"):
        return _git_writes(shell_words(value), True, False) is True
    return _text_writes(value.removeprefix("!"))


def _git_writes(words: list[str], first: bool, fed_by_input: bool) -> bool | None:
    if any(_git_setting_writes(*setting) for setting in _git_settings(words)):
        return True
    command, *args = _after_options(words, GIT_OPTIONS_WITH_VALUES) or [""]
    if command in GIT_COMMANDS_THAT_PUSH:
        return True
    if command in GIT_COMMANDS_THAT_NEVER_PUSH:
        return False
    if command in GIT_COMMANDS_WITH_THEIR_OWN_PUSH:
        return "push" in args
    if command == "rebase":
        return any(_text_writes(text) for text in _texts_after(REBASE_TEXT_FLAG, args))
    if command in GIT_COMMANDS_THAT_RUN_A_COMMAND:
        starter = GIT_COMMANDS_THAT_RUN_A_COMMAND[command]
        if starter not in args:
            return False
        started = _after_options(args[args.index(starter) + 1 :], frozenset())
        return (
            _text_writes(started[0]) if len(started) == 1 else writes_to_github(started)
        )
    if fed_by_input and (command == "" or command.startswith("{")):
        return True
    return True if first and "push" in args else None


def _gh_runs(words: list[str], fed_by_input: bool) -> bool:
    at = 0
    while at < len(words) and (
        words[at] in GH_OPTIONS_WITH_VALUES or words[at].startswith("--repo=")
    ):
        at += 2 if words[at] in GH_OPTIONS_WITH_VALUES else 1
    if at >= len(words):
        return fed_by_input
    return GH_COMMAND.fullmatch(words[at]) is not None


def _looks_up_names(name: str, args: list[str]) -> bool:
    options = takewhile(lambda arg: arg.startswith("-"), args)
    return name == "command" and any(LOOKUP_FLAG.fullmatch(arg) for arg in options)


def _package_settings_write(args: list[str]) -> bool:
    settings = _texts_after(PACKAGE_SETTING_FLAG, args)
    return any(_text_writes(setting.partition("=")[2]) for setting in settings)


def _only_handles_packages(name: str, args: list[str]) -> bool:
    verb = _after_options(args, PACKAGE_OPTIONS_WITH_VALUES)[:1]
    return (
        name in PACKAGE_MANAGERS
        and verb != []
        and verb[0] in PACKAGE_VERBS
        and not _package_settings_write(args)
    )


def _starts_nothing(name: str, first: bool) -> bool:
    return name in PROGRAMS_THAT_START_NOTHING or (
        first and name in FIRST_WORDS_THAT_START_NOTHING
    )


def _program_writes(
    program: str, args: list[str], first: bool, fed_by_input: bool
) -> bool | None:
    name = _program_name(program)
    if name == "git":
        return _git_writes(args, first, fed_by_input)
    if name == "gh":
        return first or _gh_runs(args, fed_by_input) or None
    if name in GIT_PROGRAMS_THAT_PUSH:
        return True
    if name in PACKAGE_MANAGERS and _package_settings_write(args):
        return True
    if name in TEXT_FLAGS:
        texts = _texts_after(TEXT_FLAGS[name], args)
        return any(_text_writes(text) for text in texts) or None
    return _code_writes(args) or None


def _command_writes(command: list[str], first: bool) -> bool:
    runs_text = fed_by_input = False
    for at, word in enumerate(command):
        if word.startswith("-"):
            first = False
        elif ASSIGNMENT.match(word):
            continue
        elif _has_space(word):
            first = False
            if runs_text and _text_writes(word):
                return True
        else:
            name = _program_name(word)
            args = command[at + 1 :]
            if first and (
                _starts_nothing(name, first)
                or _looks_up_names(name, args)
                or _only_handles_packages(name, args)
            ):
                return False
            if name in PROGRAMS_THAT_MAY_WRITE or LANGUAGES.fullmatch(name):
                writes = _program_writes(word, args, first, fed_by_input)
                if writes is not None:
                    return writes
            runs_text = runs_text or name in PROGRAMS_THAT_RUN_TEXT
            fed_by_input = fed_by_input or name in PROGRAMS_FED_BY_INPUT
            first = first and name in COMMAND_PREFIXES
    return False


def _code_writes(words: list[str]) -> bool:
    code = [
        *_texts_after(CODE_FLAG, words),
        *(word for word in words if "system(" in word),
    ]
    return any(writes_to_github(_code_words(text), first=False) for text in code)


def _reads_its_script(command: list[str]) -> bool:
    for at, word in enumerate(command):
        name = _program_name(word)
        if _starts_nothing(name, at == 0):
            return False
        if name in SHELLS:
            rest = command[at + 1 :]
            return "-s" in rest or all(arg.startswith("-") for arg in rest)
    return False


def _printed_text(command: list[str]) -> str:
    for at, word in enumerate(command):
        if _program_name(word) in {"echo", "printf"}:
            return " ".join(command[at + 1 :]).replace("\\n", "\n")
    return ""


def _input_writes(words: list[str], commands: list[list[str]]) -> bool:
    here = [words[at + 1] for at, word in enumerate(words[:-1]) if word == HERE_TEXT]
    names = {_program_name(word) for command in commands for word in command}
    scripts = here if names & (SHELLS | {"ssh"}) else []
    if any(_reads_its_script(command) for command in commands):
        scripts = [*scripts, *(_printed_text(command) for command in commands)]
    code = here if any(LANGUAGES.fullmatch(name) for name in names) else []
    return any(_text_writes(text) for text in scripts) or any(
        writes_to_github(_code_words(text), first=False) for text in code
    )


def writes_to_github(words: list[str], first: bool = True) -> bool:
    commands = _commands(words)
    return any(_command_writes(command, first) for command in commands) or (
        _input_writes(words, commands)
    )
