from pathlib import Path

from setuptools import setup
from setuptools_rust import Binding, RustExtension

server_manifest = Path("chalk-remote-call-rs/chalk-remote-call-server/Cargo.toml")
if not server_manifest.is_file():
    server_manifest = Path("../rust-crates") / server_manifest

setup(
    rust_extensions=[
        RustExtension(
            "chalk_remote_call._native",
            path=str(server_manifest),
            binding=Binding.PyO3,
        )
    ],
)
