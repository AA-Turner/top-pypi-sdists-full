#!/bin/bash
# Builds krepis-scan.tar.gz, the program and its rules, with the C library of the server it runs on, and starts it there once.
set -euo pipefail
cd "$(dirname "$0")"
rustup toolchain install
home="$(rustc --print sysroot)"
docker run --rm --volume "$PWD:/src" --volume "$home:/rust:ro" --workdir /src --env PATH=/rust/bin:/usr/bin --env CARGO_HOME=/src/target/cargo \
  public.ecr.aws/amazonlinux/amazonlinux:2023.12.20261219.0 bash -euo pipefail -c '
    dnf --quiet --assumeyes install gcc-c++ cmake
    cargo build --release --locked
    # Without a socket it stops, after it read its rules and found a made-up secret.
    { target/release/krepis-scan rules.toml 2>&1 || true; } | tee /dev/stderr | grep --quiet "start it with a systemd socket"'
tar --create --gzip --file krepis-scan.tar.gz --owner=0 --group=0 --directory target/release krepis-scan --directory "$PWD" rules.toml
