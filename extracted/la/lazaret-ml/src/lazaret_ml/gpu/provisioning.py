"""Select an operator-approved rental for a serving job's exact GPU count."""

from __future__ import annotations

import re

from lazaret_ml.config import AUTO, GpuTestConfig

# Published full-model serving recipes. These counts do not guarantee sufficient VRAM.
# https://huggingface.co/moonshotai/Kimi-K2-Instruct/blob/b215bf7476a2287207d8f7f519eaccb136144512/docs/deploy_guidance.md
# https://huggingface.co/MiniMaxAI/MiniMax-M1-80k/blob/8d1494b1a260e22040d5b9b2eb332eb44500b34d/docs/vllm_deployment_guide.md
# https://huggingface.co/MiniMaxAI/MiniMax-Text-01-hf#4-quickstart
SERVING_GPU_MINIMUM = {"kimi_k2": 16, "minimax_m1": 8, "minimax_text_01": 8, "minimax": 8}


class GpuCapacityUnavailable(Exception):
    """No configured rental can meet the requested count."""

    def __init__(self, count: int, provider: str, detail: str | None = None) -> None:
        why = f": {detail}" if detail else ""
        super().__init__(f"not exercised: no {count}-GPU instance from {provider}{why}")


def select_machine(gpu: GpuTestConfig, count: int) -> GpuTestConfig:
    """Choose a size before making a launch request; leave the user's settings intact."""
    if gpu.provider == "local" or (
        gpu.provider == "digitalocean" and gpu.digitalocean.size == AUTO
    ):  # auto: lazaret_ml.gpu.rental picks the size, for at least this many GPUs
        return gpu.model_copy(update={"gpus": count})

    configured = count == gpu.gpus
    override: dict[str, object] = {}
    slug = ""
    pattern = ""
    if gpu.provider == "digitalocean":
        do = gpu.digitalocean
        size = do.sizes_by_gpu_count.get(count)
        if size is not None:
            override["digitalocean"] = do.model_copy(update=size.model_dump())
        slug = size.size if size is not None else do.size
        pattern = r"^gpu-[a-z0-9]+x([1-9][0-9]*)-"
    elif gpu.provider == "lambda":
        cloud = gpu.lambda_cloud
        instance = cloud.instance_types_by_gpu_count.get(count)
        if instance is not None:
            override["lambda_cloud"] = cloud.model_copy(update={"instance_type": instance})
        slug = instance or cloud.instance_type
        pattern = r"^gpu_([1-9][0-9]*)x_"
    elif gpu.provider == "aws":
        aws = gpu.aws
        instance = aws.instance_types_by_gpu_count.get(count)
        if instance is not None:
            override["aws"] = aws.model_copy(update={"instance_type": instance})

    if not configured and not override:
        raise GpuCapacityUnavailable(count, gpu.provider)
    match = re.match(pattern, slug) if pattern else None
    if match and match[1] != str(count):
        raise GpuCapacityUnavailable(count, gpu.provider)
    if pattern and not match and not override and count > 1:
        raise GpuCapacityUnavailable(count, gpu.provider)
    return gpu.model_copy(update={"gpus": count, **override})
