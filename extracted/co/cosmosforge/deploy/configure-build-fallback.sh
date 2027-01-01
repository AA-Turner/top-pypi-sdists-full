#!/usr/bin/env bash
set -euo pipefail

# Run as the Docker worker user. The relay must already be running locally.
proxy="${COSMOSFORGE_FALLBACK_PROXY:-http://127.0.0.1:13128}"
builder="${COSMOSFORGE_FALLBACK_BUILDER:-cf-overseas}"
image="moby/buildkit:v0.25.2"
curl --noproxy '' --proxy "$proxy" --connect-timeout 10 --max-time 30 +  --fail --silent --show-error --output /dev/null https://pypi.org/simple/
if ! docker image inspect "$image" >/dev/null 2>&1; then
  temporary="$(mktemp -d)"
  trap 'rm -rf "$temporary"' EXIT
  HTTPS_PROXY="$proxy" HTTP_PROXY="$proxy" skopeo copy +    --override-os linux --override-arch amd64 +    "docker://docker.io/$image" "docker-archive:$temporary/buildkit.tar:$image"
  docker load -i "$temporary/buildkit.tar"
fi
if ! docker buildx inspect "$builder" >/dev/null 2>&1; then
  docker buildx create --name "$builder" --driver docker-container +    --driver-opt "image=$image" --driver-opt network=host +    --driver-opt "env.HTTP_PROXY=$proxy" --driver-opt "env.HTTPS_PROXY=$proxy" +    --driver-opt env.NO_PROXY=localhost +    --buildkitd-flags '--allow-insecure-entitlement network.host'
fi
docker buildx inspect "$builder" --bootstrap
