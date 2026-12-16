"""Shared rules for showing a model the project instruction files, such as AGENTS.md.

A host reads the files and keeps what it has shown. This module says which folders to look
in, builds the shell command that reads them in a sandbox, checks what that command prints,
and writes the text the model reads. Every host that shows these files uses it, so they all
find the same files and cut them the same way; each host passes its own byte budget, the tag
that wraps the text and the opening line above it.

It is internal to the hosts of this package, and no package exports it. Each host may pin
another release of this package, so its names change only in ways that keep the callers of
earlier releases working.

It imports only the standard library: a host that loads it at start pays nothing for it.
"""

import base64
import posixpath
import re
import shlex
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field, replace

__all__ = [
    "MAX_CHILD_FOLDERS",
    "MAX_CHILD_FOLDERS_LIMIT",
    "MAX_NESTED_FOLDERS",
    "MAX_NESTED_FOLDERS_LIMIT",
    "FoundFile",
    "Lookup",
    "LookupRequest",
    "check_file_names",
    "file_text",
    "folders_to_read",
    "is_instruction_file",
    "lookup_command",
    "names_an_instruction_file",
    "nested_block",
    "printable_path",
    "section",
    "shown_in_full",
    "within_budget",
]

MAX_NESTED_FOLDERS = 32
"""The most folders one read looks in, the deepest: the lookup names each one.

The default of ``folders_to_read``: a host may pass another, up to
``MAX_NESTED_FOLDERS_LIMIT``.
"""
MAX_NESTED_FOLDERS_LIMIT = 64
"""The most folders a host may have ``folders_to_read`` keep.

The lookup's command names each folder in full, and Linux caps one argument, such as the
command a sandbox passes to ``sh -c``, at 128 KiB: 64 paths of about 2,000 bytes fill it, as do
32 of about 4,000, near the longest path Linux takes.
"""
MAX_CHILD_FOLDERS = 64
"""The most folders directly below a folder that one lookup looks in.

The default of ``lookup_command``: a host may pass another, up to ``MAX_CHILD_FOLDERS_LIMIT``.
"""
MAX_CHILD_FOLDERS_LIMIT = 1024
"""The most folders directly below a folder that a host may have one lookup look in.

The folders come from the folder's listing, not from the host, so this bounds the work and the
output of one lookup however many folders the sandbox holds.
"""

_RECORD = "@"
_DONE = "="
_END = ";"
# The largest size `wc -c` prints: a larger one, which goes into the text the model reads,
# is not a file's.
_MAX_FILE_SIZE = (1 << 63) - 1
_SECTION = "Contents of {path} (project instructions for this directory):\n\n{content}"
_CUT = "\n\n[Cut at {shown} of {size} bytes: read {path} for the rest.]"
_NOT_SHOWN = "[Not shown, {size} bytes: read {path}.]"
# The fewest first bytes of a file that the lookup checks for more than blank space.
_BLANK_CHECK = 64 * 1024
# A UTF-8 byte-order mark, in base64: the lookup compares a file's first bytes as text.
_BYTE_ORDER_MARK = base64.b64encode("\ufeff".encode()).decode()
# A path is printed with its control characters and line separators as escapes, so that a
# folder's name cannot start a line of its own in the text the model reads.
_ESCAPES = {code: f"\\x{code:02x}" for code in (*range(0x20), 0x7F, *range(0x80, 0xA0))} | {
    ord("\t"): "\\t",
    ord("\n"): "\\n",
    ord("\r"): "\\r",
    0x2028: "\\u2028",
    0x2029: "\\u2029",
}


@dataclass(frozen=True, slots=True)
class FoundFile:
    """An instruction file: its folder, name and size, and its first bytes, all when they fit.

    ``real_path`` is where the file is once symbolic links are followed, spelt below the root
    as the host gave it: ``path`` when neither the file nor its folder is a link. Two names for
    the same file have the same ``real_path``.
    """

    directory: str
    name: str
    size: int
    content: bytes
    real_path: str

    @property
    def path(self) -> str:
        return posixpath.join(self.directory, self.name)

    @property
    def shown(self) -> int:
        """How many of the file's bytes ``content`` holds."""

        return len(self.content)


@dataclass(frozen=True, slots=True)
class Lookup:
    """What a lookup found.

    Its files, outermost first, and the folders whose file it skipped because the folder's name
    or the file's real path is not UTF-8.
    """

    files: list[FoundFile]
    skipped: list[bytes]


@dataclass(frozen=True, slots=True)
class LookupRequest:
    """A lookup of instruction files in a sandbox: the command to run, and how to read its output.

    Built by ``lookup_command``, which holds the arguments that both need. It holds ``folders``
    and ``children_of`` as ``posixpath.normpath`` spells them, each folder once.
    """

    root: str
    folders: tuple[str, ...]
    names: tuple[str, ...]
    budget: int
    children_of: str | None
    max_child_folders: int
    command: str = field(init=False, repr=False)

    def __post_init__(self) -> None:
        if not 1 <= self.max_child_folders <= MAX_CHILD_FOLDERS_LIMIT:
            raise ValueError(
                f"max_child_folders must be from 1 to {MAX_CHILD_FOLDERS_LIMIT}, "
                f"not {self.max_child_folders!r}"
            )
        paths = [self.root, *self.folders]
        if self.children_of is not None:
            paths.append(self.children_of)
        for path in paths:
            if not posixpath.isabs(path):
                raise ValueError(f"the lookup takes absolute folders only, not {path!r}")
        check_file_names(self.names)
        # The command charges the budget for each folder it looks in, and the parser for each
        # folder once: each is looked in once, under one spelling.
        folders = tuple(dict.fromkeys(map(posixpath.normpath, self.folders)))
        object.__setattr__(self, "folders", folders)
        if self.children_of is not None:
            parent = posixpath.normpath(self.children_of)
            object.__setattr__(self, "children_of", parent)
            for folder in folders:
                # The lookup would read such a folder twice, and charge its file twice.
                if folder != parent and posixpath.dirname(folder) == parent:
                    raise ValueError(f"{folder!r} is also a folder directly below {parent!r}")
        object.__setattr__(self, "command", _command(self))

    def parse(self, output: str) -> Lookup:
        """The files in the output of ``command``.

        The sandbox prints the output, so it is checked again here: only the folders asked about,
        and the first ``max_child_folders`` directly below ``children_of``, each once, files
        whose real path is in the root, and no more bytes than ``budget`` in all. A record it
        cannot read is left out.

        Raises:
            ValueError: The output does not end with the command's last record, or that record
                counts other records than the output holds: the output was cut, or is not the
                command's, such as a shell's error. The folders are then not known to hold no
                file. The message holds none of the output, which holds file content.
        """

        return _parse(self, output)


def check_file_names(names: Sequence[str]) -> None:
    """Check that each of ``names`` is a file's name, as the lookup takes them.

    A name is anything but empty, ``.`` or ``..``, with no slash and no null character. The
    lookup's command joins each name after the folder it looks in, so a name that is a path, or
    names a folder, would read another file than the folder's own.

    Raises:
        ValueError: One of ``names`` is not a file's name.
    """

    for name in names:
        if name in ("", ".", "..") or "/" in name or "\0" in name:
            raise ValueError(f"the lookup takes file names only, not {name!r}")


def folders_to_read(
    root: str,
    directory: str,
    *,
    include_root: bool,
    max_nested_folders: int = MAX_NESTED_FOLDERS,
) -> list[str]:
    """The folders from ``root`` down to ``directory``, outermost first, to look in.

    At most the ``max_nested_folders`` deepest, ``MAX_NESTED_FOLDERS`` unless the host passes
    another number. Without ``include_root``, ``root`` is left out, as when its file is shown
    another way. Empty when ``directory`` is not ``root`` or below it.

    Raises:
        ValueError: ``max_nested_folders`` is less than 1 or more than
            ``MAX_NESTED_FOLDERS_LIMIT``.
    """

    if not 1 <= max_nested_folders <= MAX_NESTED_FOLDERS_LIMIT:
        raise ValueError(
            f"max_nested_folders must be from 1 to {MAX_NESTED_FOLDERS_LIMIT}, "
            f"not {max_nested_folders!r}"
        )
    root, directory = posixpath.normpath(root), posixpath.normpath(directory)
    folders = [directory]
    while folders[-1] != root:
        parent = posixpath.dirname(folders[-1])
        if parent == folders[-1]:
            return []
        folders.append(parent)
    if not include_root:
        folders.pop()
    return folders[::-1][-max_nested_folders:]


def lookup_command(
    root: str,
    folders: Sequence[str],
    names: Sequence[str],
    budget: int,
    *,
    children_of: str | None = None,
    max_child_folders: int = MAX_CHILD_FOLDERS,
) -> LookupRequest:
    """A lookup of the instruction files of ``folders``, as a POSIX shell command and its parser.

    In each folder it takes the first of ``names`` that holds more than blank space. With
    ``children_of``, it also looks in the first ``max_child_folders`` folders directly below it,
    ``MAX_CHILD_FOLDERS`` unless the host passes another number, skipping symbolic links and
    folders whose name starts with a dot. The files share ``budget`` bytes, in the order it finds
    them.

    It looks in each folder once, however many times and spellings ``folders`` gives it, such
    as ``/w/a``, ``/w/a/`` and ``/w/./a``, so that its file takes its bytes from ``budget`` once:
    a host may name a folder twice, as when it is both the root and the folder read.

    Blank space is ASCII blank space, after an optional UTF-8 byte-order mark. Other blank
    space, such as a no-break space, is text to the lookup: a host that strips it, and so drops
    such a file, shows none of the names after it in that folder.

    It reads nothing that a symbolic link takes out of ``root``, neither a folder nor a file,
    and follows the links that stay in it. A file it cannot read is skipped, not the others. A
    process in the sandbox can swap a file between these checks and the read: that gives it
    nothing it could not write in an instruction file itself.

    The command exits with 3 when it cannot enter ``root``, and with 4 when the sandbox has no
    ``base64`` or ``head``. It prints the folders, paths and bytes in base64, so that nothing on
    the way back from the sandbox can change them, nor see them: a sandbox driver that masks
    secrets in what a command prints does not mask them here, and a host passes its masks to
    ``file_text``.

    Raises:
        ValueError: ``root``, a folder or ``children_of`` is not absolute, a folder is
            directly below ``children_of``, so that it would be read twice, one of ``names`` is
            empty, ``.`` or ``..``, or holds a slash or a null character, or
            ``max_child_folders`` is less than 1 or more than ``MAX_CHILD_FOLDERS_LIMIT``.
    """

    return LookupRequest(
        root=root,
        folders=tuple(folders),
        names=tuple(names),
        budget=budget,
        children_of=children_of,
        max_child_folders=max_child_folders,
    )


def within_budget(files: Iterable[FoundFile], budget: int) -> list[FoundFile]:
    """``files``, outermost first, cut so that they share ``budget`` bytes in that order.

    For a host that reads the files one by one rather than with ``lookup_command``.
    """

    cut: list[FoundFile] = []
    for file in files:
        cut.append(replace(file, content=file.content[: max(budget, 0)]))
        budget -= cut[-1].shown
    return cut


def shown_in_full(file: FoundFile, budget: int) -> bool:
    """Whether ``file`` holds all that a read with ``budget`` brings: all of it, or ``budget``.

    Such a file needs no second showing. One cut shorter, because the files before it used the
    budget, does.
    """

    return file.shown >= min(file.size, budget)


def file_text(
    file: FoundFile,
    *,
    mask: Callable[[str], str] = str,
    mask_cut: Callable[[str], str] | None = None,
    decode: Callable[[bytes], str] | None = None,
) -> str:
    """The text the model reads for ``file``: its content, or the part shown and the rest's path.

    Empty for an empty file. ``decode`` turns the bytes shown into text, by default as UTF-8
    with a replacement character for each byte that is not, so that a host can apply its own
    rules, such as for byte-order marks, UTF-16 or line endings. A cut file's bytes are its
    first bytes only: a decoder that guesses an encoding may guess from part of the file.

    ``mask`` runs on the text of a whole file, and ``mask_cut`` (``mask`` by default) on that of
    a cut one, before the note is added: a cut can end inside a secret, whose start only a mask
    meant for cut text finds. The lookup brings the bytes in base64, past any masking of the
    sandbox's output, so a host that masks secrets passes its masks here. The path in a note
    is written as ``section`` writes it.
    """

    path = printable_path(file.path)
    if not file.content:
        return _NOT_SHOWN.format(size=file.size, path=path) if file.size else ""
    text = (decode or _decode_utf8)(file.content).strip()
    if file.shown < file.size:
        # A cut in the middle of a character decodes to a replacement character.
        text = (mask_cut or mask)(text.rstrip(chr(0xFFFD)).rstrip())
        return f"{text}{_CUT.format(shown=file.shown, size=file.size, path=path)}".strip()
    return mask(text)


def printable_path(path: str) -> str:
    """``path`` with its control characters and line separators written as escapes.

    A folder's name comes from the sandbox, so a host that prints a path in its own text writes
    it this way: a name cannot then add lines of its own.
    """

    return path.translate(_ESCAPES)


def section(path: str, text: str) -> str:
    """One file's part of the text a read adds: its path, then its text.

    The path's control characters and line separators are written as escapes, such as ``\\n``,
    so that a folder's name cannot add a line of its own.
    """

    return _SECTION.format(path=printable_path(path), content=text.strip())


def nested_block(sections: Sequence[str], *, tag: str, preamble: str | None = None) -> str:
    """The text a read adds after its result: ``sections`` in ``tag``, after any ``preamble``.

    A closing ``tag`` in the block, in any case, is written ``<\\/tag``, so that neither a file
    nor a folder's name in a section's path can end the block and write past it.
    """

    body = "\n\n".join(sections if preamble is None else [preamble, *sections])
    closing = re.compile(re.escape(f"</{tag}"), re.IGNORECASE)
    body = closing.sub(lambda match: "<\\/" + match[0][2:], body)
    return f"<{tag}>\n{body}\n</{tag}>"


def is_instruction_file(path: str, names: Sequence[str]) -> bool:
    """Whether ``path`` is that of an instruction file: one of ``names``, in any case.

    A host that does not look in a folder twice looks again once such a file in it is written.
    """

    name = posixpath.basename(path).casefold()
    return any(name == candidate.casefold() for candidate in names)


def names_an_instruction_file(command: str, names: Sequence[str]) -> bool:
    """Whether ``command`` names one of ``names``, in any case: it may have written one."""

    folded = command.casefold()
    return any(name.casefold() in folded for name in names)


def _command(request: LookupRequest) -> str:
    quoted_names = " ".join(shlex.quote(name) for name in request.names)
    quoted_folders = " ".join(shlex.quote(folder) for folder in request.folders)
    children = (
        # Without the trailing slash, a folder of `/` would give `//repo`, not the folder `/repo`.
        # The pattern gives folders and links to them only, or itself when nothing matches,
        # which `look` cannot enter.
        f'for child in {shlex.quote(request.children_of.rstrip("/"))}/*/; do child="${{child%/}}"; '
        '[ ! -L "$child" ] || continue; '
        f'count=$((count + 1)); [ "$count" -gt {request.max_child_folders} ] && break; '
        'look "$child"; done; '
        if request.children_of is not None
        else ""
    )
    return (
        # The leading separator keeps whatever the sandbox prints first out of the first record.
        f"printf '{_END}'; "
        "command -v base64 >/dev/null 2>&1 && command -v head >/dev/null 2>&1 || "
        "{ echo 'the lookup needs base64 and head' >&2; exit 4; }; "
        f"left={request.budget}; count=0; records=0; "
        # Each `$(...)` ends with `.`, cut off after: a substitution drops the line breaks that
        # end its output, and so those that end a name.
        f"root=$(cd -P -- {shlex.quote(request.root)} 2>/dev/null && pwd -P && printf .) || "
        "{ echo 'cannot enter the root folder' >&2; exit 3; }; "
        "root=${root%.}; root=${root%?}; root=${root%/}; "
        "b64() { base64 | tr -d '\\n\\r '; }; "
        'inside() { case "$1" in "$root"/*) return 0 ;; esac; return 1; }; '
        # The real path of the file `$1`, through at most 8 links: empty when a link is broken
        # or goes deeper.
        "real_file() { "
        'f=$1; hops=0; while [ -L "$f" ]; do '
        'hops=$((hops + 1)); [ "$hops" -gt 8 ] && return 0; '
        # `-n` prints the target alone: a readlink without it adds a line break, and on macOS
        # only after a target that does not end with one, so no fixed cut finds the target.
        't=$(readlink -n -- "$f" && printf .) || return 0; t=${t%.}; '
        'case "$t" in /*) f=$t ;; *) f=${f%/*}/$t ;; esac; done; '
        # The slash makes the folder of `/name` `/`: some shells take `cd ""` as staying put.
        'd=$(cd -P -- "${f%/*}/" 2>/dev/null && pwd -P && printf .) || return 0; '
        "d=${d%.}; d=${d%?}; "
        'printf "%s/%s" "${d%/}" "${f##*/}"; }; '
        # Whether the file `$1` holds more than blank space in its first bytes. As many are
        # checked as the budget, all that a read could show, and no fewer than `_BLANK_CHECK`,
        # so that text past a budget the other files spent still gets a note on where to read
        # it. A huge blank file costs no more than that. A leading byte-order mark is no text:
        # the bytes after it are checked.
        "holds_text() { "
        f'if [ "$(head -c 3 "$1" 2>/dev/null | b64)" = {_BYTE_ORDER_MARK} ]; then '
        f'head -c {max(request.budget, _BLANK_CHECK) + 3} "$1" 2>/dev/null | tail -c +4; '
        f'else head -c {max(request.budget, _BLANK_CHECK)} "$1" 2>/dev/null; fi '
        "| LC_ALL=C grep -q '[^[:space:]]'; }; "
        "look() { "
        # Checked on the folder's real path: a link to a folder outside the root is not read.
        'real=$(cd -P -- "$1" 2>/dev/null && pwd -P && printf .) || return 0; '
        # Without its slash, `/` joins names as `/name`, not `//name`, as the root does.
        "real=${real%.}; real=${real%?}; real=${real%/}; "
        'inside "$real/" || return 0; '
        "index=0; "
        f"for name in {quoted_names}; do "
        # In a folder's real path, only a link needs resolving: a subshell for each name and
        # folder would make the lookup several times slower.
        "file=$real/$name; "
        'if [ -L "$file" ]; then file=$(real_file "$file"; printf .); file=${file%.}; fi; '
        # A file of blank space gives way to the next name.
        'if inside "$file" && [ -f "$file" ] && holds_text "$file"; then '
        'size=$(wc -c < "$file" 2>/dev/null | tr -d " "); '
        'if [ "$size" -gt "$left" ]; then shown=$left; else shown=$size; fi; '
        f'printf "{_RECORD} %s %s %s " "$index" "$size" "$shown"; '
        'printf "%s" "$1" | b64; printf " "; '
        'printf "%s" "${file#"$root"/}" | b64; printf " "; '
        'head -c "$shown" "$file" 2>/dev/null | b64; '
        f'printf "{_END}"; '
        "left=$((left - shown)); records=$((records + 1)); "
        "return 0; "
        "fi; "
        "index=$((index + 1)); "
        "done; "
        "}; "
        f'for folder in {quoted_folders}; do look "$folder"; done; '
        f"{children}"
        # The last record counts the others: output without it, or with others, was cut.
        f'printf "{_DONE} %s{_END}" "$records"; '
        "exit 0"
    )


def _parse(request: LookupRequest, output: str) -> Lookup:
    asked = {_encode(posixpath.normpath(folder)) for folder in request.folders}
    parent = (
        None if request.children_of is None else _encode(posixpath.normpath(request.children_of))
    )
    root = posixpath.normpath(request.root)
    files: list[FoundFile] = []
    skipped: list[bytes] = []
    seen: set[bytes] = set()
    children = 0
    left = request.budget
    records = 0
    # The first part is what the sandbox printed before the command's leading separator.
    for record in output.split(_END)[1:]:
        parts = record.split()
        if parts and parts[0] == _DONE:
            if parts[1:] != [str(records)]:
                raise ValueError(f"the lookup's last record does not count its {records} records")
            return Lookup(files=files, skipped=skipped)
        if not parts or parts[0] != _RECORD:
            continue
        records += 1
        if len(parts) not in (6, 7):
            continue
        try:
            index, size, shown = int(parts[1]), int(parts[2]), int(parts[3])
            directory = posixpath.normpath(base64.b64decode(parts[4], validate=True))
            below_root = posixpath.normpath(base64.b64decode(parts[5], validate=True))
            content = base64.b64decode(parts[6] if len(parts) == 7 else "", validate=True)
        except ValueError:
            continue
        if (
            not 0 <= index < len(request.names)
            or below_root.startswith(b"/")
            or below_root in (b".", b"..")
            or below_root.startswith(b"../")
            or len(content) != shown
            or shown > min(size, left)
            or size > _MAX_FILE_SIZE
        ):
            continue
        # A relative folder is neither asked about nor below `children_of`, both absolute.
        child = directory not in asked
        if directory in seen or (
            child
            and (posixpath.dirname(directory) != parent or children >= request.max_child_folders)
        ):
            continue
        seen.add(directory)
        children += child
        left -= shown
        try:
            text_directory, text_below_root = directory.decode(), below_root.decode()
        except UnicodeDecodeError:
            # Not a name the model could read a file in.
            skipped.append(directory)
            continue
        files.append(
            FoundFile(
                directory=text_directory,
                name=request.names[index],
                size=size,
                content=content,
                real_path=posixpath.join(root, text_below_root),
            )
        )
    raise ValueError(
        f"the lookup's output ends before its last record, after {len(output)} characters"
    )


def _encode(path: str) -> bytes:
    # A name read from a file system as `os.fsdecode` does goes back to its bytes.
    return path.encode("utf-8", "surrogateescape")


def _decode_utf8(content: bytes) -> str:
    return content.decode("utf-8", errors="replace")
