# SPDX-License-Identifier: Apache-2.0
"Registry fragment for JIT kernel-build configuration flags."

from __future__ import annotations

from tkv._config_parsers import (
    FlagSpec,
    _parse_bool,
    _parse_float,
    _parse_int,
    _parse_str_stripped,
    _spec,
)

#: The public kernel store: the default of TKV_KERNEL_STORE_URL.
PUBLIC_KERNEL_STORE_URL = "https://arbi-tkv-kernels.s3.uk.io.cloud.ovh.net"

JIT_FLAG_SPECS: dict[str, FlagSpec] = {
    "target_machine": _spec(
        "TKV_TARGET_MACHINE",
        "",
        "str",
        "The host machine a torch module is built FOR, when a host "
        "cross-compiles for another one (an x86_64 builder baking for "
        "aarch64 GH200, GB200 or GB10). It joins the module key of every "
        "non-x86_64 host build, so an x86_64 host object is never served to "
        "an Arm boot. Empty = this host's machine.",
        _parse_str_stripped,
    ),
    "bake_jobs": _spec(
        "TKV_BAKE_JOBS",
        0,
        "int",
        "Kernel variants to compile CONCURRENTLY at bake/precompile/warm time. "
        "Each variant is its own translation unit with its own build dir and "
        "build lock, so this is the axis MAX_JOBS cannot reach (ninja sees one "
        "file per extension). 0 = size automatically from free memory, usable "
        "cores and current load. An explicit value overrides that sizing, "
        "including the memory budget — set it only when you know the builder's "
        "RAM, since each worker carries a whole nvcc resident set. "
        "1 = serial.",
        _parse_int,
    ),
    "bake_max_workers": _spec(
        "TKV_BAKE_MAX_WORKERS",
        4,
        "int",
        "Ceiling on automatic TKV_BAKE_JOBS sizing. Bounds the pool even on a "
        "machine with cores and RAM to spare, so a build never takes over a "
        "host that is also serving or benchmarking.",
        _parse_int,
    ),
    "bake_cpu_share": _spec(
        "TKV_BAKE_CPU_SHARE",
        0.5,
        "float",
        "Share of the cores left free by the current load that automatic "
        "TKV_BAKE_JOBS sizing may occupy (each worker is one single-threaded "
        "nvcc). The default leaves half to whatever else the host is doing; a "
        "builder that is the host's own job, such as the GPU CI lane's prebuild "
        "phase, sets 1. The memory budget still applies either way.",
        _parse_float,
    ),
    "bake_decode_cells": _spec(
        "TKV_BAKE_DECODE_CELLS",
        "",
        "str",
        "A bake of the every-boot core: the single-token decode cells to build besides each "
        'family\'s device-derived static default, as JSON {"<codec vector width>": {"full"|"swa": '
        "[[tile_tokens, min_blocks, hpw], ...]}} (tkv.runtime.autotune.bake_decode_cells, from "
        "published split tables). Set, the other race arms are left to the boot whose sweep "
        "times them; empty = every arm the sweep can time (the full served set).",
        _parse_str_stripped,
    ),
    "bake_reservation_dir": _spec(
        "TKV_BAKE_RESERVATION_DIR",
        "",
        "str",
        "A directory every kernel bake on this HOST shares (build_engine.sh "
        "mounts one into each bake and slice container). Each running bake "
        "keeps a heartbeat file there, and automatic TKV_BAKE_JOBS sizing "
        "takes a fair share of the cores among the live bakes instead of "
        "reading the load average, which counts the bake's own previous group "
        "and other bakes' transient peaks (v0.64.0's fills sized themselves "
        "to 1 worker each on a 24-core host). Empty = size from the load "
        "average, as a serving boot sharing its host does.",
        _parse_str_stripped,
    ),
    "bake_shard": _spec(
        "TKV_BAKE_SHARD",
        "",
        "str",
        "I/N: build only the I-th of N round-robin slices of every group of "
        "independent kernel compiles (tkv/kernels/_parallel_bake.py). N jobs "
        "with I = 1..N together build exactly what one unsliced bake builds, "
        "each on its own CPUs, and meet in the fleet kernel share "
        "(TKV_KERNEL_SHARE_DIR); an unsliced bake then copies the whole set. "
        "Empty = build everything.",
        _parse_str_stripped,
    ),
    "jit_recipe_log": _spec(
        "TKV_JIT_RECIPE_LOG",
        "",
        "str",
        "Append one JSON line per kernel variant this process compiles or "
        "loads to this file (tkv/kernels/_jit_recipe.py). The GPU CI lane "
        "sets it, and `python -m tkv.kernels.jit_prebuild` replays the "
        "recorded set as one parallel build before the next run's tests. "
        "Read once at import. Empty = record nothing.",
        _parse_str_stripped,
    ),
    "jit_request_log": _spec(
        "TKV_JIT_REQUEST_LOG",
        "",
        "str",
        "Append the cache name of every tkv kernel module this process asks "
        "the build path for -- found on disk or not -- to this file, one per "
        "line (tkv.kernels._jit_common.require_jit_or_precompiled). The engine "
        "images' validate lane sets it to record what a served boot requests. "
        "Empty = record nothing.",
        _parse_str_stripped,
    ),
    "baked_kernel_dir": _spec(
        "TKV_BAKED_KERNEL_DIR",
        "",
        "str",
        "Read-only root of kernel modules an image baked at build time "
        "(the engine images set /opt/tkv-kernels). Consulted before the "
        "writable TORCH_EXTENSIONS_DIR, by content key and arch coverage, so a "
        "cache volume mounted over the extension dir cannot hide the bake. "
        "Empty = no baked root.",
        _parse_str_stripped,
    ),
    "device_cuda_home": _spec(
        "TKV_DEVICE_CUDA_HOME",
        "",
        "str",
        "CUDA toolkit whose nvcc builds the device-only kernel modules (the "
        "`_dev.fatbin` files, tkv/kernels/_devmod.py) "
        "and whose release line keys their `dev-` generation. Lets an image "
        "whose torch needs an older CUDA_HOME for its once-per-torch launch pipeline build "
        "the device modules with the fleet's one device nvcc, so one module "
        "serves every image. Empty = CUDA_HOME.",
        _parse_str_stripped,
    ),
    "kernel_share_dir": _spec(
        "TKV_KERNEL_SHARE_DIR",
        "",
        "str",
        "Fleet-shared root of built kernel modules (CI mounts a shared "
        "network path). A module this process's extension "
        "cache lacks is copied from it when an entry with the same content key "
        "passes its provenance checks, and a module built here is re-keyed "
        "after the build and published to it (tkv/kernels/_jit_share.py). "
        "Every failure is a miss that builds. Empty = no share.",
        _parse_str_stripped,
    ),
    "kernel_share_readonly": _spec(
        "TKV_KERNEL_SHARE_READONLY",
        False,
        "bool",
        "Read TKV_KERNEL_SHARE_DIR, never write it: a lookup still copies an "
        "entry that passes its provenance checks into the local extension "
        "cache, but nothing is published, indexed, memoised or touched on the "
        "share (tkv/kernels/_jit_share.py). For a process that must not change "
        "a fleet tier. 1 = on.",
        _parse_bool,
    ),
    "kernel_share_pp": _spec(
        "TKV_KERNEL_SHARE_PP",
        False,
        "bool",
        "When a module's content key misses the fleet kernel share, key it on "
        "its preprocessed translation units (tkv/kernels/_jit_pp.py) and copy "
        "a build of the same preprocessed text if the share has one, instead "
        "of compiling. Pays off for an edit inside #if branches only some "
        "variants compile (a feature selected by a -D define); an edit to a "
        "template body every TU holds still compiles. A device-only module "
        "(tkv/kernels/_devmod.py) preprocesses only when it is about to "
        "compile, so a plan or another shard's module never pays it. The "
        "share-filling builders turn it on (served-kernel-compile.yml, "
        "run_tkv_kernel_artifact_bake.sh). Acts only with "
        "TKV_KERNEL_SHARE_DIR; costs one preprocessing per compile. 1 = on.",
        _parse_bool,
    ),
    "kernel_share_pp_backfill": _spec(
        "TKV_KERNEL_SHARE_PP_BACKFILL",
        False,
        "bool",
        "Also index, by preprocessed key, every module this process takes "
        "from the share or its own cache, so a module published before the "
        "index existed can serve a later edit that leaves its preprocessed "
        "text alone. For share-filling builders; costs one preprocessing per "
        "module. 0 = index only what this process compiles or aliases.",
        _parse_bool,
    ),
    "kernel_share_timeout_s": _spec(
        "TKV_KERNEL_SHARE_TIMEOUT_S",
        60.0,
        "float",
        "How long one look-up or publish on TKV_KERNEL_SHARE_DIR may take before "
        "the share counts as hung. A network share mounted hard blocks a "
        "process indefinitely when its server stops answering. Past this the "
        "caller builds the module locally, and this process stops using the "
        "share. A liveness bound, not a speed threshold: the default matches "
        "the fleet mounts' NFS timeo=600 (60 s), the point at which the "
        "client itself reports the server as not responding. 0 = unbounded.",
        _parse_float,
    ),
    "kernel_store_url": _spec(
        "TKV_KERNEL_STORE_URL",
        PUBLIC_KERNEL_STORE_URL,
        "str",
        "The kernel object store, shared by turbo-attn and arbi-serve: an S3 "
        "endpoint plus bucket, virtual-hosted "
        "(https://<bucket>.s3.<region>.io.cloud.ovh.net) or path-style. A module "
        "that the baked root, the local cache and the fleet share lack is "
        "fetched by key and checked against a signed release manifest before "
        "it is used (tkv/kernels/_kernel_store.py, docs/kernel-store.md). Reads "
        "are anonymous unless TKV_KERNEL_STORE_ACCESS_KEY/"
        "TKV_KERNEL_STORE_SECRET_KEY are set. Every failure is a miss that "
        "builds, or that TKV_NO_JIT=1 refuses, naming the key. Unset = the "
        "public store; 'off' (or empty) = no store, nothing is fetched.",
        _parse_str_stripped,
    ),
    "kernel_store_manifest": _spec(
        "TKV_KERNEL_STORE_MANIFEST",
        "",
        "str",
        "Comma-separated signed release manifests that the kernel store serves "
        "from: bucket keys (tkv/v1/manifests/<release>/<toolchain>-<arch>.json), "
        "https URLs or local files, each with a .sig beside it. Empty = every "
        "manifest under tkv/v1/manifests/<this release>/, which needs a bucket "
        "that permits listing.",
        _parse_str_stripped,
    ),
    "kernel_store_pubkey": _spec(
        "TKV_KERNEL_STORE_PUBKEY",
        "",
        "str",
        "Extra ed25519 public keys (base64 of the 32 raw bytes, comma-separated) "
        "trusted to sign kernel store manifests, besides the ones embedded in "
        "tkv/kernels/_store_manifest.py. For key rotation and tests.",
        _parse_str_stripped,
    ),
    "kernel_store_access_key": _spec(
        "TKV_KERNEL_STORE_ACCESS_KEY",
        "",
        "str",
        "Read-only access key of the kernel store, for a bucket that is not "
        "public-read. Requests are signed with SigV4 when this and "
        "TKV_KERNEL_STORE_SECRET_KEY are both set. Empty = anonymous GETs.",
        _parse_str_stripped,
    ),
    "kernel_store_secret_key": _spec(
        "TKV_KERNEL_STORE_SECRET_KEY",
        "",
        "str",
        "Secret half of TKV_KERNEL_STORE_ACCESS_KEY. Never a write credential: "
        "only CI writes the store (scripts/kernel_store.py).",
        _parse_str_stripped,
    ),
    "kernel_store_region": _spec(
        "TKV_KERNEL_STORE_REGION",
        "",
        "str",
        "SigV4 region of the kernel store. Empty = read from the endpoint "
        "(s3.<region>.io.cloud.ovh.net), else us-east-1.",
        _parse_str_stripped,
    ),
    "kernel_store_timeout_s": _spec(
        "TKV_KERNEL_STORE_TIMEOUT_S",
        10.0,
        "float",
        "Per-request timeout of the kernel store, in seconds, with one retry. "
        "A transport failure while loading the manifests, or three in a row "
        "after, marks the store down for the rest of the process, so an "
        "offline host pays at most one such window per process.",
        _parse_float,
    ),
    "kernel_store_index_newest": _spec(
        "TKV_KERNEL_STORE_INDEX_NEWEST",
        4,
        "int",
        "Key indexes of this device's arch that the kernel store loads, newest "
        "first (tkv/v1/manifests/index/<arch tag>/, docs/kernel-store.md). An "
        "index lists objects by content key whatever release wrote it, so a "
        "release that moved no kernel key is served without its own bake. "
        "0 = release manifests only.",
        _parse_int,
    ),
    "kernel_store_publish": _spec(
        "TKV_KERNEL_STORE_PUBLISH",
        False,
        "bool",
        "This host may publish modules it compiled back to the kernel store "
        "(python -m tkv.kernels.bake_manifest store-publish-back). Also needs "
        "TKV_KERNEL_STORE_WRITE_KEY/_WRITE_SECRET and "
        "TKV_KERNEL_MANIFEST_SIGNING_KEY, which only CI's kernel-store "
        "environment (and a deliberately provisioned fleet host) holds; "
        "without all of them publish-back is local-only.",
        _parse_bool,
    ),
    "kernel_store_jobs": _spec(
        "TKV_KERNEL_STORE_JOBS",
        16,
        "int",
        "Parallel fetches in a kernel store prefetch "
        "(python -m tkv.kernels.bake_manifest store-prefetch).",
        _parse_int,
    ),
    "jit_build_log": _spec(
        "TKV_JIT_BUILD_LOG",
        "",
        "str",
        "Append one JSON line per kernel module this process COMPILES (not "
        "loads) to this file. The decode-numerics GPU jobs set it to show that "
        "a warm kernel share left them nothing to build. Empty = record nothing.",
        _parse_str_stripped,
    ),
    "jit_hit_log": _spec(
        "TKV_JIT_HIT_LOG",
        "",
        "str",
        "Append one JSON line per kernel module this process COPIED from the "
        "fleet kernel share (TKV_KERNEL_SHARE_DIR) instead of compiling it. "
        "With TKV_JIT_BUILD_LOG it gives every consumer an explicit hit/miss "
        "count (tkv/kernels/share_report.py). Empty = record nothing.",
        _parse_str_stripped,
    ),
    "jit_miss_log": _spec(
        "TKV_JIT_MISS_LOG",
        "",
        "str",
        "With TKV_NO_JIT=1: record a kernel module that is not on disk to this "
        "file (cache name, label, parameters) and build it, instead of "
        "refusing. The validate lane sets it so one boot names every kernel "
        "the image's bake missed, not only the first. Empty = refuse as "
        "TKV_NO_JIT=1 always does.",
        _parse_str_stripped,
    ),
    "jit_lock_timeout_s": _spec(
        "TKV_JIT_LOCK_TIMEOUT_S",
        900.0,
        "float",
        "Seconds to wait for another process's in-flight build of the SAME "
        "kernel extension before failing loud. Bounds torch's FileBaton wait, "
        "which is otherwise a sleep-poll with no deadline: a lock file "
        "abandoned by a killed build wedges every later build of that "
        "extension forever. 0 = wait forever (torch's own behaviour).",
        _parse_float,
    ),
    "jit_lock_progress_s": _spec(
        "TKV_JIT_LOCK_PROGRESS_S",
        30.0,
        "float",
        "Seconds between 'still waiting on a kernel build lock' log lines. "
        "A silent wait is indistinguishable from a slow build. 0 = silent.",
        _parse_float,
    ),
    "jit_lock_heartbeat_s": _spec(
        "TKV_JIT_LOCK_HEARTBEAT_S",
        5.0,
        "float",
        "Seconds between the mtime touches a builder keeps on the lock it "
        "holds. Silence past a few of these is what marks the lock abandoned, "
        "which is the only liveness evidence every reader shares: a stamped "
        "PID means nothing to a reader in a different PID namespace, and PIDs "
        "restart from low numbers in each one, so the same number is routinely "
        "live and unrelated. 0 = stamp no heartbeat and fall back to the "
        "PID/age rule (locks written that way are always judged by it).",
        _parse_float,
    ),
    "jit_lock_stale_s": _spec(
        "TKV_JIT_LOCK_STALE_S",
        600.0,
        "float",
        "Age at which an unreleased build lock is treated as ABANDONED and "
        "broken, rather than waited on. torch's FileBaton records no holder "
        "PID, so age is the only evidence available; a single extension's "
        "nvcc invocation is tens of seconds, so a lock this old means the "
        "builder died. Breaking it is always logged. 0 = never break "
        "(wait out jit_lock_timeout_s, then fail).",
        _parse_float,
    ),
}
