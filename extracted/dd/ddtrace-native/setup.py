"""Build script: compiles the Rust extension in ``native/`` into ``_ddtrace_native._native``.

The Rust crate under ``native/`` is copied verbatim from dd-trace-py's
``src/native``, and so are the C++ and Cython sources under ``ext/``, which
build ``_ddtrace_native._threads`` and ``_ddtrace_native._msgpack``. This
script is a focused port of dd-trace-py's ``setup.py``: the ``RustExtension``
wiring, the build of those two extensions, the
``DD_COMPILE_MODE``/``DD_FAST_BUILD`` knobs, and sccache interposition.
The native profiler (libdd_wrapper, ``ddup``, ``stack`` and memalloc) is built
here too, from ``src/_ddtrace_native/profiling``, so ``libdd_wrapper`` links
``_native`` inside this wheel. Everything else in dd-trace-py's setup.py
(libddwaf downloads, its other Cython extensions, the heap-gotter crate)
stayed behind in dd-trace-py.
"""

import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
import sysconfig
import time
import warnings
from pathlib import Path
from typing import cast

import cmake  # pyright: ignore[reportMissingTypeStubs] -- only used for CMAKE_BIN_DIR
from Cython.Build import cythonize  # pyright: ignore[reportUnknownVariableType] -- untyped
from setuptools import Extension, setup
from setuptools.command.build_ext import build_ext
from setuptools_rust import Binding, RustExtension
from setuptools_rust.build import build_rust

HERE = Path(__file__).resolve().parent
CURRENT_OS = platform.system()


def _compile_mode() -> str:
    """Resolve the cargo build profile from DD_COMPILE_MODE/DD_COMPILE_DEBUG.

    Same semantics as dd-trace-py's setup.py: only ``DD_COMPILE_MODE=Debug``
    builds with cargo's debug profile; every other value (Release,
    RelWithDebInfo, MinSizeRel -- the default here) builds the release
    profile, which carries debug line tables via Cargo.toml's
    ``[profile.release]``.
    """
    if "DD_COMPILE_DEBUG" in os.environ:
        warnings.warn(
            "The DD_COMPILE_DEBUG environment variable is deprecated and will be deleted, "
            "use DD_COMPILE_MODE=Debug|Release|RelWithDebInfo|MinSizeRel.",
            stacklevel=2,
        )
        return "Debug"
    return os.environ.get(
        "DD_COMPILE_MODE", "Release" if CURRENT_OS == "Windows" else "RelWithDebInfo"
    )


COMPILE_MODE = _compile_mode()

FAST_BUILD = os.getenv("DD_FAST_BUILD", "false").lower() in ("1", "yes", "on", "true")
if FAST_BUILD:
    print("WARNING: DD_FAST_BUILD is enabled, some optimizations will be disabled")
    # Trade binary size for compilation speed in dev environments by disabling
    # LTO and increasing codegen parallelism. Never used for release wheels.
    os.environ.setdefault("CARGO_PROFILE_RELEASE_LTO", "off")
    os.environ.setdefault("CARGO_PROFILE_RELEASE_CODEGEN_UNITS", "16")
    os.environ.setdefault("CARGO_PROFILE_RELEASE_OPT_LEVEL", "2")

SERVERLESS_BUILD = os.getenv("DD_SERVERLESS_BUILD", "0").lower() in ("1", "yes", "on", "true")
WHEEL_FLAVOR = "-serverless" if SERVERLESS_BUILD else ""
PACKAGE_NAME = f"ddtrace-native{WHEEL_FLAVOR}"

SCCACHE_COMPILE = os.getenv("DD_USE_SCCACHE", "0").lower() in ("1", "yes", "on", "true")

NATIVE_CRATE = HERE / "native"
PROFILING_DIR = HERE / "src" / "_ddtrace_native" / "profiling"
# Per-Python-version cargo target dir, so builds for different interpreters
# (e.g. the test matrix) never fight over the same target directory.
# Windows CI overrides this to keep lock-prone Rust DLLs out of the checkout.
CARGO_TARGET_DIR = Path(
    os.getenv(
        "_DD_NATIVE_CARGO_TARGET_DIR",
        NATIVE_CRATE / f"target{sys.version_info.major}.{sys.version_info.minor}",
    )
).absolute()

DD_CARGO_ARGS = shlex.split(os.getenv("DD_CARGO_ARGS", ""))

if sys.platform == "win32":
    # The native module uses CPython APIs which PyO3's raw-dylib mode does not declare.
    os.environ.setdefault("PYO3_USE_RAW_DYLIB", "0")

# libdatadog (see native/Cargo.toml) requires rust 1.91.1.
RUST_MINIMUM_VERSION = (1, 91, 1)

LIBDATADOG_REV = "v52.0.0"
PROFILING_HEADERS = PROFILING_DIR / "libdatadog" / LIBDATADOG_REV / "include"

SCCACHE_START_MAX_ATTEMPTS = 3
SCCACHE_START_TIMEOUT = 60


def check_rust_toolchain() -> None:
    """Fail fast when the Rust toolchain is older than libdatadog requires."""
    for tool in ("cargo", "rustc"):
        result = subprocess.run(  # noqa: S603 - fixed argv
            [tool, "--version"], capture_output=True, text=True, check=False
        )
        if result.returncode != 0:
            raise OSError(f"{tool} is required to build this package")
        match = re.match(rf"{tool} (\d+)\.(\d+)(?:\.(\d+))?", result.stdout)
        if not match:
            raise OSError(f"could not parse {tool} version from {result.stdout!r}")
        version = tuple(int(group or 0) for group in match.groups())
        if version < RUST_MINIMUM_VERSION:
            found = ".".join(str(part) for part in version)
            required = ".".join(str(part) for part in RUST_MINIMUM_VERSION)
            raise OSError(f"{tool} version {required} or later required, {found} found")


def start_sccache_server(sccache_path: str) -> bool:
    """Start the sccache server up front and report whether it is usable.

    The server health-checks the storage backend (S3 in CI) when it starts,
    and SCCACHE_IGNORE_SERVER_IO_ERROR does not cover that check: without
    this, a transient backend error fails the first compile instead of just
    the cache. ``--dist-status`` rather than ``--start-server`` or
    ``--show-stats``: it connects to a running server or starts one, and
    exits nonzero if the storage check fails, as the first compile would.

    Args:
        sccache_path: Path to the sccache executable.

    Returns:
        True if the sccache server is usable, False otherwise.
    """
    for attempt in range(1, SCCACHE_START_MAX_ATTEMPTS + 1):
        try:
            subprocess.run(  # noqa: S603 - fixed argv
                [sccache_path, "--dist-status"],
                check=True,
                capture_output=True,
                text=True,
                timeout=SCCACHE_START_TIMEOUT,
            )
            return True
        except (subprocess.SubprocessError, OSError) as e:  # noqa: PERF203 -- intentional retry loop
            # sccache reports why it failed on stderr, not in the exception text
            reason = (getattr(e, "stderr", None) or "").strip() or e
            print(
                f"WARNING: sccache server unavailable (attempt {attempt}/{SCCACHE_START_MAX_ATTEMPTS}): {reason}"
            )
            if attempt < SCCACHE_START_MAX_ATTEMPTS:
                time.sleep(2**attempt)
    return False


def interpose_sccache() -> None:
    """Inject sccache into the cargo build when DD_USE_SCCACHE is set.

    Unlike dd-trace-py's setup.py this only sets ``RUSTC_WRAPPER``: there are
    no C/C++ extensions here, so the CC/CXX wrapper interposition for the
    CMake builds has nothing to wrap.
    """
    if not SCCACHE_COMPILE:
        return

    # Honor both SCCACHE_PATH and SCCACHE env vars for compatibility with docs
    sccache_path = os.getenv("SCCACHE_PATH") or os.getenv("SCCACHE") or shutil.which("sccache")
    if sccache_path is None:
        print(
            "WARNING: sccache not found in SCCACHE_PATH, SCCACHE, or PATH, skipping sccache interposition"
        )
        return
    if Path(sccache_path).is_file() and os.access(sccache_path, os.X_OK):
        if not start_sccache_server(sccache_path):
            print("WARNING: sccache server did not start, building without sccache")
            return
        os.environ["RUSTC_WRAPPER"] = str(Path(sccache_path).resolve())
    else:
        print(
            f"WARNING: sccache path {sccache_path!r} is not an executable file, skipping sccache interposition"
        )


def is_64_bit_python() -> bool:
    """Return whether the current interpreter is 64-bit."""
    return sys.maxsize > (1 << 32)


# Feature selection mirrors dd-trace-py's setup.py. crashtracker and profiling
# are Linux/macOS 64-bit only (libdatadog platform support). The profiling
# feature re-exports libdatadog's ``ddog_prof_*`` C API from ``_native``, which
# ``libdd_wrapper`` links against.
# The serverless flavor (DD_SERVERLESS_BUILD) drops crashtracker, ffe, and
# agentless Remote Config, and ships as `ddtrace-native-serverless`, like
# dd-trace-py's `ddtrace-serverless`; it installs the same `_ddtrace_native`
# package.
rust_features = ["stats"]
NATIVE_PROFILING = (
    CURRENT_OS in ("Linux", "Darwin") and is_64_bit_python() and sys.version_info < (3, 16)
)
if NATIVE_PROFILING:
    rust_features.append("profiling")
    if not SERVERLESS_BUILD:
        rust_features.append("crashtracker")
if not SERVERLESS_BUILD:
    rust_features.extend(["ffe", "rc-agentless"])


def set_distribution_name(name: str) -> None:
    """Rewrite ``[project] name`` in pyproject.toml for the requested flavor.

    The name is static metadata, so it cannot be set from here at build time
    any other way. dd-trace-py does the same (with sed) and it is safe because
    setuptools reads pyproject.toml only after this file has run.
    """
    pyproject = HERE / "pyproject.toml"
    text = pyproject.read_text()
    rewritten = re.sub(r'(?m)^name = ".*"$', f'name = "{name}"', text, count=1)
    if rewritten != text:
        pyproject.write_text(rewritten)


set_distribution_name(PACKAGE_NAME)
print(f"INFO: building package '{PACKAGE_NAME}' with features {rust_features}")

check_rust_toolchain()
interpose_sccache()

rust_env = os.environ.copy()
rust_env["CARGO_TARGET_DIR"] = str(CARGO_TARGET_DIR)

# The C++ and Cython extensions ported from dd-trace-py, built with the flags
# dd-trace-py's setup.py uses for them. Sources are relative to this directory,
# as setuptools requires.
if CURRENT_OS == "Windows":
    threads_compile_args = ["/std:c++20", "/MT"]
    msgpack_libraries = ["ws2_32"]
else:
    threads_compile_args = ["-std=c++20", "-Wall", "-Wextra"] + (["-O0"] if FAST_BUILD else [])
    msgpack_libraries = []

msgpack_extensions = cast(
    "list[Extension]",
    cythonize(
        [
            Extension(
                "_ddtrace_native._msgpack",
                ["ext/_msgpack.pyx"],
                include_dirs=["ext"],
                depends=["ext/pack.h", "ext/pack_template.h", "ext/sysdep.h"],
                libraries=msgpack_libraries,
                define_macros=[(f"__{sys.byteorder.upper()}_ENDIAN__", "1")],
            )
        ],
        compile_time_env={
            "PY_MAJOR_VERSION": sys.version_info.major,
            "PY_MINOR_VERSION": sys.version_info.minor,
            "PY_MICRO_VERSION": sys.version_info.micro,
            "PY_VERSION_HEX": sys.hexversion,
        },
        compiler_directives={"language_level": "3"},
    ),
)


class CMakeExtension(Extension):
    """An extension built by its own CMakeLists.txt, linking ``libdd_wrapper``."""

    def __init__(self, name: str, source_dir: Path, cmake_args: "list[str] | None" = None) -> None:
        """Point the extension at the CMake project in ``source_dir``."""
        super().__init__(name, sources=[])
        self.source_dir = source_dir
        self.cmake_args = cmake_args or []


class CustomBuildExt(build_ext):
    """build_ext that builds ``_native`` first, then the CMake-built profiler on top of it.

    ``libdd_wrapper`` links the ``_native`` binary using the bundled C headers, so
    they have to exist before any CMake extension is configured.
    """

    def run(self) -> None:
        """Build ``_native`` and ``libdd_wrapper`` before the extensions that link them."""
        self.suffix = sysconfig.get_config_var("EXT_SUFFIX")
        # setuptools' build_ext.run clears self.inplace while building the extensions, so
        # resolve the directory now for the CMake extensions to find _native and libdd_wrapper.
        base = HERE / "src" if self.inplace else Path(self.build_lib)
        self.package_output_dir = (base / "_ddtrace_native").resolve()
        if NATIVE_PROFILING:
            self.build_native()
            self.build_libdd_wrapper()
        super().run()

    def build_native(self) -> None:
        """Build the Rust ``_native`` extension now, ahead of ``build_ext``'s own order."""
        build_rust_cmd = build_rust(self.distribution)
        build_rust_cmd.initialize_options()
        build_rust_cmd.inplace = bool(self.inplace)
        build_rust_cmd.finalize_options()
        build_rust_cmd.run()

        native = self.package_output_dir / f"_native{self.suffix}"
        if not native.exists():
            raise RuntimeError(f"Not able to find the native library {native}")

        # The cdylib has no SONAME, so linking libdd_wrapper against it would record the
        # absolute build path in DT_NEEDED, which does not exist once pip removes the build
        # directory. With a SONAME, the linker records the bare file name and the rpath finds it.
        # Idempotent, like dd-trace-py's setup.py.
        if CURRENT_OS == "Linux":
            subprocess.run(["patchelf", "--set-soname", native.name, native], check=True)  # noqa: S603, S607

    def _cmake_args(
        self, source_dir: Path, build_dir: Path, output_dir: Path, name: str
    ) -> list[str]:
        """Point each CMake project at the Python and libdatadog ABI of this wheel."""
        args = [
            f"-DCMAKE_BUILD_TYPE={COMPILE_MODE}",
            f"-DFETCHCONTENT_BASE_DIR={Path(self.build_temp).resolve() / '_cmake_deps' / Path(name).stem}",
            f"-S{source_dir}",
            f"-B{build_dir}",
            f"-DPython3_ROOT_DIR={Path(sys.base_prefix).resolve()}",
            f"-DPython3_EXECUTABLE={sys.executable}",
            f"-DPYTHON_EXECUTABLE={sys.executable}",
            f"-DLIB_INSTALL_DIR={output_dir}",
            f"-DEXTENSION_NAME={name}",
            f"-DEXTENSION_SUFFIX={self.suffix}",
            f"-DNATIVE_EXTENSION_LOCATION={self.package_output_dir}",
            f"-DRUST_GENERATED_HEADERS_DIR={PROFILING_HEADERS}",
            f"-DCMAKE_MODULE_PATH={PROFILING_DIR / 'cmake'}",
            f"-DDD_WRAPPER_DIR={self.package_output_dir / 'profiling'}",
            "-DBUILD_TESTING=OFF",
        ]
        if CURRENT_OS == "Darwin":
            archs = re.findall(r"-arch (\S+)", os.environ.get("ARCHFLAGS", ""))
            if archs:
                args += [
                    "-DBUILD_MACOS=ON",
                    "-DCMAKE_OSX_ARCHITECTURES={}".format(";".join(archs)),
                ]
        if FAST_BUILD:
            args += [
                f"-DCMAKE_C_FLAGS_{COMPILE_MODE.upper()}=-O0",
                f"-DCMAKE_CXX_FLAGS_{COMPILE_MODE.upper()}=-O0",
            ]
        return args

    def _run_cmake(self, args: list[str], build_dir: Path) -> None:
        build_dir.mkdir(parents=True, exist_ok=True)
        cmake_command = str((Path(cmake.CMAKE_BIN_DIR) / "cmake").resolve())  # type: ignore[attr-defined]
        build_args = ["--config", COMPILE_MODE, f"-j{os.cpu_count() or 1}"]
        subprocess.run([cmake_command, *args], cwd=build_dir, check=True)  # noqa: S603
        subprocess.run([cmake_command, "--build", ".", *build_args], cwd=build_dir, check=True)  # noqa: S603
        install = [cmake_command, "--install", ".", "--config", COMPILE_MODE]
        subprocess.run(install, cwd=build_dir, check=True)  # noqa: S603

    def build_libdd_wrapper(self) -> None:
        """Build libdd_wrapper into ``_ddtrace_native/profiling``, linking ``_native`` one directory up."""
        wrapper_name = f"libdd_wrapper{self.suffix}"
        output_dir = self.package_output_dir / "profiling"
        output_dir.mkdir(parents=True, exist_ok=True)
        build_dir = Path(self.build_temp).resolve() / "libdd_wrapper"
        self._run_cmake(
            self._cmake_args(PROFILING_DIR / "dd_wrapper", build_dir, output_dir, wrapper_name),
            build_dir,
        )

    def build_extension(self, ext: Extension) -> None:
        """Build a CMake extension with CMake and anything else the usual way."""
        if not isinstance(ext, CMakeExtension):
            super().build_extension(ext)  # pyright: ignore[reportUnknownMemberType] -- untyped setuptools method
            return
        full_path = Path(self.get_ext_fullpath(ext.name)).resolve()
        build_dir = Path(self.build_temp).resolve() / ext.name
        args = ext.cmake_args + self._cmake_args(
            ext.source_dir, build_dir, full_path.parent, full_path.name
        )
        self._run_cmake(args, build_dir)


ext_modules: list[Extension] = [
    Extension(
        "_ddtrace_native._threads",
        sources=["ext/_threads.cpp"],
        extra_compile_args=threads_compile_args,
    ),
    *msgpack_extensions,
]

if NATIVE_PROFILING:
    memalloc_cmake_args: list[str] = []
    if os.environ.get("DD_PROFILING_MEMALLOC_ASSERT_ON_REENTRY", "0") not in ("0", ""):
        memalloc_cmake_args.append("-DMEMALLOC_ASSERT_ON_REENTRY=ON")
    ext_modules += [
        CMakeExtension(
            "_ddtrace_native.profiling.collector._memalloc",
            PROFILING_DIR / "collector",
            cmake_args=memalloc_cmake_args,
        ),
        CMakeExtension("_ddtrace_native.profiling.ddup._ddup", PROFILING_DIR / "ddup"),
        CMakeExtension("_ddtrace_native.profiling.stack._stack", PROFILING_DIR / "stack"),
        # Links nothing from libdd_wrapper: it only includes the header-only clock.hpp.
        CMakeExtension("_ddtrace_native.profiling.gc_pause._gc_pause", PROFILING_DIR / "gc_pause"),
        CMakeExtension(
            "_ddtrace_native.profiling.gc_monitor._gc_monitor", PROFILING_DIR / "gc_monitor"
        ),
    ]

setup(
    cmdclass={"build_ext": CustomBuildExt},
    ext_modules=ext_modules,
    rust_extensions=[
        RustExtension(
            # The Python import path of the extension (inside the package):
            "_ddtrace_native._native",
            # Path to the Cargo.toml so setuptools-rust can infer names:
            path=str(HERE / "native" / "Cargo.toml"),
            py_limited_api="auto",
            binding=Binding.PyO3,
            debug=COMPILE_MODE.lower() == "debug",
            features=rust_features,
            env=rust_env,
            args=DD_CARGO_ARGS,
        )
    ],
)
