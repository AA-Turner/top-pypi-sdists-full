"""Keep the operator's rollout runtime on the build host between tasks."""

import hashlib
import tempfile
from pathlib import Path

from cosmosforge.core.images import builder
from cosmosforge.core.images.assets import overlay_assets
from cosmosforge.core.images.remote import build, exists


def runtime_image(source, harness):
    path = Path(source).resolve()
    info = path.stat()
    identity = repr((str(path), harness, info.st_size, info.st_mtime_ns, info.st_mode))
    return f"cf-runtime-{harness}-{hashlib.sha256(identity.encode()).hexdigest()[:24]}:v1"


def runtime_copy(source, harness, output, env):
    image = runtime_image(source, harness)
    if harness == "pi":
        filename = "pi-runtime.tar.gz"
        instruction = f"ADD {filename} /runtime/\n"
        target = "/opt/cosmosforge-pi/"
    else:
        filename = "agent"
        instruction = f"COPY {filename} /runtime\n"
        target = "/usr/local/bin/claude" if harness == "claude-code" else f"/usr/local/bin/{harness}"
    with builder.build_lock(image.removesuffix(":v1")):
        if not exists(image, env):
            with tempfile.TemporaryDirectory(dir=output, prefix="runtime-") as temporary:
                context = Path(temporary)
                (context / "Dockerfile").write_text("FROM scratch\n" + instruction)
                with overlay_assets(context, [(source, filename)]):
                    build(context, image, output / "runtime", 1200, env)
    return f"COPY --from={image} /runtime {target}"
