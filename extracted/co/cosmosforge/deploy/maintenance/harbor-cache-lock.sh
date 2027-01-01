#!/usr/bin/env bash
# Source before selecting/removing Harbor images; retain fd 8 until exit.
# Docker task runners hold a shared flock on this exact path for the full
# attempt, including gaps between sequential oracle and nop trials.
cache_root="${COSMOSFORGE_ROOT:-/data/cosmosforge}/image-cache"
mkdir -p "$cache_root"
exec 8>>"$cache_root/harbor-execution.lock"
if ! flock --exclusive --nonblock 8; then
    printf 'Harbor image GC deferred: local execution holds the cache lease\n'
    exit 0
fi
