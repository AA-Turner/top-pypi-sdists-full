# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Compute preprocessed-source keys for kernel builds."

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading

logger = logging.getLogger(__name__)

#: Bump when what the digest covers or how it is normalised changes, so no
#: index record of the old meaning is read as the new.
PP_SCHEMA = "tkv-pp/2"

_LINEINFO_FLAGS = ("-lineinfo", "--generate-line-info", "-G", "--device-debug", "-g")

_MEMO_LOCK = threading.Lock()
_MEMO: dict[tuple[str, str], str | None] = {}


_MARKERS = re.compile(rb"^#(?:line)? \d+(?: [^\n]*)?\n", re.M)
_TRAILING = re.compile(rb"[ \t\r\f\v]+\n")
_BLANKS = re.compile(rb"\n{2,}")


def normalise(text: bytes, replacements: list[tuple[bytes, bytes]], keep_lines: bool) -> bytes:
    "Normalize preprocessed text by removing host- and checkout-specific details."
    text = text.replace(b"\r\n", b"\n")
    if not text.endswith(b"\n"):
        text += b"\n"
    text = _TRAILING.sub(b"\n", text)
    if not keep_lines:
        text = _MARKERS.sub(b"", text)
    text = _BLANKS.sub(b"\n", text).lstrip(b"\n")
    for old, new in replacements:
        text = text.replace(old, new)
    return text


def _replacements(roles: dict[str, str]) -> list[tuple[bytes, bytes]]:
    """Path -> role, longest path first, for both the path and its realpath."""
    pairs: dict[bytes, bytes] = {}
    for role, path in roles.items():
        if not path:
            continue
        for p in {path.rstrip(os.sep), os.path.realpath(path).rstrip(os.sep)}:
            if len(p) > 1:
                pairs[p.encode()] = f"<{role}>".encode()
    return sorted(pairs.items(), key=lambda kv: -len(kv[0]))


def digest_preprocessed(
    commands: list[list[str]],
    *,
    roles: dict[str, str],
    keep_lines: bool,
    header: list[str],
    cwd: str,
    timeout_s: float = 300.0,
) -> str | None:
    "Return a digest of the header and normalized preprocessor outputs, or None on failure."
    reps = _replacements(roles)
    h = hashlib.sha256()
    h.update(PP_SCHEMA.encode() + b"\0")
    for part in header:
        h.update(normalise(part.encode(), reps, keep_lines=True) + b"\0")
    # Each pass is normalised and digested in a child process reading the
    # preprocessor's stdout: the text never enters this process, so a bake's
    # pool of these runs on every core instead of queueing on one GIL.
    digester = [
        sys.executable,
        os.path.abspath(__file__),
        "--digest",
        json.dumps([[o.decode(), n.decode()] for o, n in reps]),
        "1" if keep_lines else "0",
    ]
    for argv in commands:
        try:
            pre = subprocess.Popen(argv, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            dig = subprocess.run(
                digester, stdin=pre.stdout, capture_output=True, timeout=timeout_s, check=False
            )
            pre.stdout.close()
            err = pre.stderr.read()
            pre.stderr.close()
            rc = pre.wait(timeout=timeout_s)
        except (OSError, subprocess.SubprocessError) as exc:
            logger.info("tkv pp key: %s did not run (%s)", argv[:1], exc)
            return None
        out = dig.stdout.decode().strip()
        if rc != 0 or dig.returncode != 0 or not re.fullmatch(r"[0-9a-f]{64}", out):
            logger.info(
                "tkv pp key: preprocessing exited %s (digest %s): %s",
                rc,
                dig.returncode,
                err.decode(errors="replace")[-400:],
            )
            return None
        h.update(out.encode() + b"\0")
    return h.hexdigest()[:16]


def _digest_stdin(replacements: str, keep_lines: str) -> int:
    """``--digest``: sha256 of the normalised text on stdin; an empty text fails."""
    text = sys.stdin.buffer.read()
    if not text.strip():
        return 1
    reps = [(o.encode(), n.encode()) for o, n in json.loads(replacements)]
    print(hashlib.sha256(normalise(text, reps, keep_lines == "1")).hexdigest())
    return 0


def _strip_paths(flags: str, roles: dict[str, str]) -> str:
    reps = _replacements(roles)
    out = flags.encode()
    for old, new in reps:
        out = out.replace(old, new)
    return out.decode()


def _ninja_vars(path: str) -> dict[str, str]:
    out: dict[str, str] = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            m = re.match(r"^(\w+) = (.*)$", line.rstrip("\n"))
            if m:
                out[m.group(1)] = m.group(2)
    return out


def _nvcc_preprocess_commands(
    nvcc: str, cuda_cflags: str, src: str, workdir: str
) -> list[list[str]] | None:
    "Return nvcc preprocessing commands as argument lists, or None if unavailable."
    obj = os.path.join(workdir, "probe.o")
    try:
        dry = subprocess.run(
            f"{shlex.quote(nvcc)} --dryrun {cuda_cflags} -c {shlex.quote(src)} -o {shlex.quote(obj)}",
            shell=True,
            cwd=workdir,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    cmds = _preprocessor_runs(dry.stdout + dry.stderr)
    # One host pass and at least one device pass, or this is not the nvcc
    # this module knows how to read.
    if len(cmds) < 2:
        logger.info("tkv pp key: nvcc --dryrun listed %d preprocessor run(s)", len(cmds))
        return None
    return cmds


def _preprocessor_runs(dryrun_output: str) -> list[list[str]]:
    """The preprocessor commands an ``nvcc --dryrun`` listing names, each writing to stdout."""
    cmds = []
    for line in dryrun_output.splitlines():
        if not line.startswith("#$ "):
            continue
        argv = shlex.split(line[3:])
        if "-E" not in argv or "-o" not in argv:
            continue
        i = argv.index("-o")
        del argv[i : i + 2]
        cmds.append(argv)
    return cmds


def device_pp_key(cmd: list[str], *, generation: str, roles: dict[str, str]) -> str | None:
    """The preprocessed key of a device-only build ``[nvcc, -fatbin, *flags, -o, OUT, SRC]``, or ``None``.

    The digest covers the generation, every flag but the include roots, the output and the source
    path (``roles`` names those directories; what nvcc reads through them is in the text), and the
    text of each device preprocessor pass nvcc's own ``--dryrun`` lists for exactly this command.
    Two builds with one key hand cicc and ptxas the same input under the same flags and toolchain.
    """
    try:
        i = cmd.index("-o")
        flags = [f for f in [*cmd[1:i], *cmd[i + 2 : -1]] if not f.startswith("-I")]
        cwd = os.path.dirname(os.path.abspath(cmd[i + 1]))
        dry = subprocess.run(
            [cmd[0], "--dryrun", *cmd[1:]],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
        commands = _preprocessor_runs(dry.stdout + dry.stderr)
        # A device-only build has device passes only: a host pass here means
        # the command is not the one this key is defined for.
        if (
            dry.returncode != 0
            or not commands
            or any("__CUDA_ARCH__" not in " ".join(c) for c in commands)
        ):
            logger.info(
                "tkv pp key: nvcc --dryrun listed no device-only preprocessing for %s", cmd[-1]
            )
            return None
        keep_lines = any(f in flags for f in _LINEINFO_FLAGS)
        header = [generation, _strip_paths(shlex.join(flags), roles)]
        return digest_preprocessed(
            commands, roles=roles, keep_lines=keep_lines, header=header, cwd=cwd
        )
    except Exception:  # noqa: BLE001 -- an unknown key is a compile, never an outage
        logger.info("tkv pp key: not computed for %s", cmd[-1:], exc_info=True)
        return None


def pp_key(kwargs: dict, generation: str) -> str | None:
    """The preprocessed key of the ``load_inline(**kwargs)`` build, or ``None``."""
    try:
        return _pp_key(kwargs, generation)
    except Exception:  # noqa: BLE001 -- an unknown key is a compile, never an outage
        logger.info("tkv pp key: not computed for %s", kwargs.get("name"), exc_info=True)
        return None


def _pp_key(kwargs: dict, generation: str) -> str | None:
    import torch.utils.cpp_extension as cpp_extension

    name = kwargs["name"]
    if kwargs.get("sycl_sources") or kwargs.get("use_pch"):
        return None
    writer = getattr(cpp_extension, "_write_ninja_file_to_build_library", None)
    if writer is None:
        return None
    cpp_sources = kwargs.get("cpp_sources") or []
    cpp_sources = [cpp_sources] if isinstance(cpp_sources, str) else list(cpp_sources)
    cuda_sources = kwargs.get("cuda_sources") or []
    cuda_sources = [cuda_sources] if isinstance(cuda_sources, str) else list(cuda_sources)
    if not cuda_sources:
        return None
    no_implicit = bool(kwargs.get("no_implicit_headers", False))
    include_paths = [str(p) for p in kwargs.get("extra_include_paths") or []]
    extra_cflags = list(kwargs.get("extra_cflags") or [])
    extra_cuda_cflags = list(kwargs.get("extra_cuda_cflags") or [])
    extra_ldflags = list(kwargs.get("extra_ldflags") or [])

    work = tempfile.mkdtemp(prefix=f"tkv-pp-{name[:40]}-")
    try:
        # The two files load_inline writes, composed from the same texts. The
        # composition only has to be injective: every input it reads is also
        # in the digest header below as given.
        main_cpp = os.path.join(work, "main.cpp")
        cuda_cu = os.path.join(work, "cuda.cu")
        cpp_text = ([] if no_implicit else ["#include <torch/extension.h>"]) + cpp_sources
        cuda_text = (
            []
            if no_implicit
            else ["#include <torch/types.h>", "#include <cuda.h>", "#include <cuda_runtime.h>"]
        ) + cuda_sources
        with open(main_cpp, "w", encoding="utf-8") as fh:
            fh.write("\n".join(cpp_text))
        with open(cuda_cu, "w", encoding="utf-8") as fh:
            fh.write("\n".join(cuda_text))
        writer(
            path=os.path.join(work, "build.ninja"),
            name=name,
            sources=[main_cpp, cuda_cu],
            extra_cflags=extra_cflags,
            extra_cuda_cflags=extra_cuda_cflags,
            extra_sycl_cflags=[],
            extra_ldflags=extra_ldflags,
            extra_include_paths=include_paths,
            with_cuda=True,
            with_sycl=False,
            is_standalone=False,
        )
        ninja = _ninja_vars(os.path.join(work, "build.ninja"))
        cflags, cuda_cflags = ninja.get("cflags", ""), ninja.get("cuda_cflags", "")
        nvcc, cxx = ninja.get("nvcc", ""), ninja.get("cxx", "")
        if not nvcc or not cxx or not cuda_cflags:
            return None
        cuda_home = os.path.dirname(os.path.dirname(os.path.realpath(shutil.which(nvcc) or nvcc)))
        roles = {f"I{i}": p for i, p in enumerate(include_paths)}
        roles.update(
            BUILD=work,
            TORCH=os.path.dirname(os.path.realpath(cpp_extension.__file__)),
            CUDA=cuda_home,
        )
        keep_lines = any(f in (cuda_cflags + " " + cflags).split() for f in _LINEINFO_FLAGS)
        commands = _nvcc_preprocess_commands(nvcc, cuda_cflags, cuda_cu, work)
        if commands is None:
            return None
        # main.cpp is the binding stub: torch's extension header and the
        # declarations. Preprocessing it would read all of torch again (most of
        # the cost); it is keyed instead by its text and the bytes of every
        # file under the include roots it can include, as the content key
        # keys it -- the safe superset, and a stub includes no kernel header.
        from tkv.kernels import _jit_publish as publish

        try:
            main_closure = publish._include_closure(
                ["\n".join(cpp_text)], [], include_paths, fresh=True
            )
        except Exception:  # noqa: BLE001 -- an unresolvable include: no key
            return None
        header = [
            generation,
            "\n".join(cpp_text),
            main_closure,
            json.dumps(
                {
                    k: v
                    for k, v in sorted(kwargs.items())
                    if k not in ("cpp_sources", "cuda_sources", "build_directory", "verbose")
                },
                sort_keys=True,
                default=str,
            ),
            _strip_paths(cflags, roles),
            _strip_paths(cuda_cflags, roles),
            _strip_paths(ninja.get("ldflags", ""), roles),
        ]
        return digest_preprocessed(
            commands, roles=roles, keep_lines=keep_lines, header=header, cwd=work
        )
    finally:
        shutil.rmtree(work, ignore_errors=True)


def memo_pp_key(kwargs: dict, generation: str, content_key: str) -> str | None:
    """:func:`pp_key`, computed once per (module, content key) in this process."""
    memo = (kwargs.get("name", ""), content_key)
    with _MEMO_LOCK:
        if memo in _MEMO:
            return _MEMO[memo]
    key = pp_key(kwargs, generation)
    with _MEMO_LOCK:
        _MEMO[memo] = key
    return key


if __name__ == "__main__":
    # Run by path, as a child of digest_preprocessed: stdlib only, no package.
    if len(sys.argv) == 4 and sys.argv[1] == "--digest":
        sys.exit(_digest_stdin(sys.argv[2], sys.argv[3]))
    sys.exit(2)
