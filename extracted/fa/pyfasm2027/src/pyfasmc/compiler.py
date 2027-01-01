"""End-to-end compilation pipeline: frontend -> types/IR -> optimizer -> backend -> driver."""

from __future__ import annotations

from collections.abc import Sequence
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path

from pyfasmc.backend import EmitResult, Win64Backend, get_backend
from pyfasmc.driver import AssembleResult, FasmDriver, compute_cache_key, locate_sdk_dir
from pyfasmc.frontend import parse_and_validate
from pyfasmc.ir import IRModule
from pyfasmc.ir.builder import build_ir
from pyfasmc.ir.optimizer import optimize_module
from pyfasmc.ir.surface_lifetime import release_non_escaping_surfaces


@dataclass(frozen=True, slots=True)
class BuildResult:
    """Complete compilation output including optional emitted ASM, deps, and cache status."""

    ir_module: IRModule
    emit_result: EmitResult
    assemble_result: AssembleResult
    source_map_path: Path | None
    dependencies: tuple[Path, ...] = ()


def compile_to_asm(
    source: str,
    *,
    filename: str = "<input>",
    module_name: str = "main",
    target: str = "win64",
    opt_level: int = 1,
    sdk_path: Path | None = None,
    lib_paths: Sequence[Path] = (),
    override_paths: Sequence[Path] = (),
    compat: bool = False,
) -> tuple[IRModule, EmitResult]:
    """Compile Python source (and imported pure-Python libs) to IR and target FASM assembly."""
    parsed = parse_and_validate(
        source,
        filename=filename,
        module_name=module_name,
        lib_paths=lib_paths,
        override_paths=override_paths,
        target=target,
        compat=compat,
    )
    raw_ir = build_ir(parsed)
    opt_ir = release_non_escaping_surfaces(optimize_module(raw_ir, opt_level=opt_level))
    resolved_sdk = sdk_path.resolve() if sdk_path is not None else locate_sdk_dir()
    backend = get_backend(target, sdk_path=resolved_sdk, opt_level=opt_level)
    return opt_ir, backend.emit_module(opt_ir)


def build_file(
    source_path: Path,
    output_path: Path,
    *,
    target: str = "win64",
    opt_level: int = 1,
    emit_asm: bool = False,
    sdk_path: Path | None = None,
    use_cache: bool = True,
    cache_dir: Path | None = None,
    lib_paths: Sequence[Path] = (),
    override_paths: Sequence[Path] = (),
    compat: bool = False,
    icon_path: Path | None = None,
) -> BuildResult:
    """Compile and assemble a Python file (plus all imported pure-Python deps) to native code."""
    resolved_src = source_path.resolve()
    source_text = resolved_src.read_text(encoding="utf-8-sig")
    driver = FasmDriver(sdk_dir=sdk_path, cache_dir=cache_dir)
    parsed = parse_and_validate(
        source_text,
        filename=str(resolved_src),
        module_name=resolved_src.stem,
        lib_paths=lib_paths,
        override_paths=override_paths,
        target=target,
        compat=compat,
    )
    opt_ir = release_non_escaping_surfaces(optimize_module(build_ir(parsed), opt_level=opt_level))
    backend = get_backend(target, sdk_path=driver.sdk_dir, opt_level=opt_level)
    if isinstance(backend, Win64Backend) and icon_path is not None:
        backend.icon_path = icon_path.resolve()
    emit_res = backend.emit_module(opt_ir)

    asm_path = output_path.with_suffix(".asm")
    source_map_path: Path | None = None
    if emit_asm:
        source_map_path = output_path.with_suffix(".pyfasm.map.json")
        source_map_path.parent.mkdir(parents=True, exist_ok=True)
        emit_res.source_map.write_json(source_map_path)

    cache_key = compute_cache_key(
        source_text=source_text,
        target=target,
        opt_level=opt_level,
        fasm_bin=driver.fasm_bin,
        sdk_dir=driver.sdk_dir,
        dependencies=parsed.dependencies,
        asm_text=emit_res.asm,
    )
    assemble_res = driver.assemble(
        emit_res.asm,
        output_path,
        asm_path=asm_path,
        source_map=emit_res.source_map,
        cache_key=cache_key,
        use_cache=use_cache,
        python_file=str(resolved_src),
    )
    if not emit_asm and asm_path.is_file():
        with suppress(OSError):
            asm_path.unlink()
    return BuildResult(
        ir_module=opt_ir,
        emit_result=emit_res,
        assemble_result=assemble_res,
        source_map_path=source_map_path,
        dependencies=parsed.dependencies,
    )
