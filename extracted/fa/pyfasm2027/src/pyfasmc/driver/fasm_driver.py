"""FASM Modern SDK discovery, subprocess invocation, error mapping, and hash cache."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Sequence
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path

from pyfasmc import __version__
from pyfasmc.backend.emitter import SourceMap
from pyfasmc.errors import DriverError, FasmAssemblyError, SourceSpan

_FASM_ERROR_LINE_RE = re.compile(r"^(?P<path>.+?)\s*\[(?P<line>\d+)\]\s*:\s*$", re.MULTILINE)
_FASM_ERROR_MSG_RE = re.compile(r"^error:\s*(?P<msg>.+)$", re.MULTILINE | re.IGNORECASE)
_DEFAULT_MEMORY_KB = 65536


@dataclass(frozen=True, slots=True)
class AssembleResult:
    """Result of assembling an ASM file into a native executable."""

    output_path: Path
    asm_path: Path
    stdout: str
    stderr: str
    from_cache: bool


def locate_sdk_dir(explicit: Path | None = None) -> Path:
    """Locate the FASM Modern SDK root directory."""
    candidates: list[Path] = []
    if explicit is not None:
        candidates.append(explicit)
    env_sdk = os.environ.get("PYFASMC_SDK") or os.environ.get("FASM_MODERN_SDK")
    if env_sdk:
        candidates.append(Path(env_sdk))
    candidates.extend(
        [
            Path.cwd() / "sdk",
            Path(__file__).resolve().parents[1] / "sdk",
            Path(__file__).resolve().parents[3] / "sdk",
        ]
    )
    found = next((c.resolve() for c in candidates if (c / "bin").is_dir()), None)
    if found is None:
        searched = ", ".join(str(c) for c in candidates)
        raise DriverError(f"FASM Modern SDK not found (searched: {searched})")
    return found


def locate_fasm_binary(sdk_dir: Path) -> Path:
    """Find the host-appropriate FASM 1.73 executable inside sdk/bin."""
    bin_dir = sdk_dir / "bin"
    if os.name == "nt":
        names: tuple[str, ...] = ("fasm.exe", "FASM.EXE")
    elif sys.platform.startswith("darwin"):
        names = ("fasm.darwin", "fasm")
    else:
        names = ("fasm.x64", "fasm")
    found: Path | None = None
    for name in names:
        cand = bin_dir / name
        if not cand.is_file():
            continue
        if sys.platform.startswith("darwin"):
            with suppress(OSError), cand.open("rb") as fh:
                if fh.read(4) == b"\x7fELF":
                    continue
        found = cand
        break
    if found is None:
        hint = (
            " (bundled Linux ELF fasm.x64 cannot run on macOS; "
            "use check/emit-asm or provide a native binary via --sdk)"
            if sys.platform.startswith("darwin")
            else ""
        )
        raise DriverError(f"FASM binary not found in {bin_dir} (expected one of {names}){hint}")
    if os.name != "nt":
        with suppress(OSError):
            found.chmod(found.stat().st_mode | 0o111)
    return found.resolve()


def parse_fasm_error(output: str) -> tuple[int | None, str]:
    """Extract failing assembly line number and error message from FASM output."""
    line_match = _FASM_ERROR_LINE_RE.search(output)
    msg_match = _FASM_ERROR_MSG_RE.search(output)
    asm_line = int(line_match.group("line")) if line_match else None
    message = msg_match.group("msg").strip() if msg_match else (output.strip() or "FASM failed")
    return asm_line, message


def compute_cache_key(
    *,
    source_text: str,
    target: str,
    opt_level: int,
    fasm_bin: Path,
    sdk_dir: Path,
    dependencies: Sequence[Path] = (),
    asm_text: str = "",
) -> str:
    """Compute a deterministic SHA-256 build cache key covering emitted ASM and dependencies."""
    digest = hashlib.sha256()
    for part in (__version__, target, str(opt_level), str(fasm_bin.stat().st_size)):
        digest.update(part.encode("utf-8"))
        digest.update(b"\0")
    inc_dir = sdk_dir / "include"
    if inc_dir.is_dir():
        for inc_file in sorted(inc_dir.glob("*.inc")):
            digest.update(inc_file.name.encode("utf-8"))
            digest.update(b"\0")
            digest.update(inc_file.read_bytes())
            digest.update(b"\0")
    for dep in sorted((p.resolve() for p in dependencies), key=str):
        digest.update(str(dep).encode("utf-8"))
        digest.update(b"\0")
        if dep.is_file():
            digest.update(dep.read_bytes())
        digest.update(b"\0")
    digest.update(source_text.encode("utf-8"))
    if asm_text:
        digest.update(b"\0ASM\0")
        digest.update(asm_text.encode("utf-8"))
    return digest.hexdigest()


class FasmDriver:
    """Invokes FASM Modern SDK assembler with source map diagnostics and caching."""

    def __init__(
        self,
        sdk_dir: Path | None = None,
        *,
        cache_dir: Path | None = None,
        memory_kb: int = _DEFAULT_MEMORY_KB,
    ) -> None:
        self.sdk_dir = locate_sdk_dir(sdk_dir)
        self.fasm_bin = locate_fasm_binary(self.sdk_dir)
        self.include_core = self.sdk_dir / "include" / "core"
        self.cache_dir = cache_dir if cache_dir is not None else Path.cwd() / ".pyfasmc_cache"
        self.memory_kb = memory_kb

    def is_host_runnable(self, target: str) -> bool:
        return (target == "win64" and os.name == "nt") or (
            target == "linux64" and sys.platform.startswith("linux")
        )

    def _build_env(self) -> dict[str, str]:
        env = dict(os.environ)
        env["INCLUDE"] = str(self.include_core)
        return env

    def assemble(
        self,
        asm_text: str,
        output_path: Path,
        *,
        asm_path: Path | None = None,
        source_map: SourceMap | None = None,
        cache_key: str | None = None,
        use_cache: bool = True,
        python_file: str = "<input>",
    ) -> AssembleResult:
        """Assemble `asm_text` into `output_path` using SDK FASM."""
        output_path = output_path.resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        effective_asm = (
            asm_path.resolve()
            if asm_path is not None
            else output_path.with_suffix(".asm")
        )
        effective_asm.parent.mkdir(parents=True, exist_ok=True)
        effective_asm.write_text(asm_text, encoding="utf-8")

        cached_bin = (
            self.cache_dir / f"{cache_key}{output_path.suffix}"
            if cache_key
            else None
        )
        if use_cache and cached_bin is not None and cached_bin.is_file():
            shutil.copy2(cached_bin, output_path)
            if os.name != "nt":
                output_path.chmod(output_path.stat().st_mode | 0o111)
            return AssembleResult(
                output_path=output_path,
                asm_path=effective_asm,
                stdout="",
                stderr="",
                from_cache=True,
            )

        cmd = [
            str(self.fasm_bin),
            "-m",
            str(self.memory_kb),
            str(effective_asm),
            str(output_path),
        ]
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=self._build_env(),
                check=False,
                timeout=60,
            )
        except OSError as exc:
            raise DriverError(f"Failed to launch FASM ({self.fasm_bin}): {exc}") from exc
        except subprocess.TimeoutExpired as exc:
            raise DriverError(f"FASM timed out after 60s assembling {effective_asm}") from exc

        if proc.returncode != 0:
            combined = "\n".join(part for part in (proc.stdout, proc.stderr) if part)
            asm_line, message = parse_fasm_error(combined)
            mapped_span: SourceSpan | None = None
            if asm_line is not None and source_map is not None:
                mapped_span = source_map.lookup(asm_line)
                if mapped_span is None:
                    message = f"{message} [runtime/static section]"
            raise FasmAssemblyError(
                message,
                asm_line=asm_line,
                raw_output=combined,
                span=mapped_span,
                filename=source_map.python_file if source_map else python_file,
            )

        if os.name != "nt" and output_path.is_file():
            output_path.chmod(output_path.stat().st_mode | 0o111)

        if use_cache and cached_bin is not None and output_path.is_file():
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(output_path, cached_bin)

        return AssembleResult(
            output_path=output_path,
            asm_path=effective_asm,
            stdout=proc.stdout,
            stderr=proc.stderr,
            from_cache=False,
        )
