"""Memory and resource estimates for a model on a dataset's compute."""

from __future__ import annotations

import os
from typing import Any, cast

#: The user's ``torch.nn.Module`` and custom loss: typed only by their files.
UserModel = Any
UserLoss = Any


def estimate_training_memory_gb(
    num_params: float, full_finetune: bool = True, dtype_bytes: int = 4
) -> float:
    """Rough peak training-memory estimate (GB) for a model.

    Full fine-tuning holds weights + grads + two optimizer moments
    (~4x params), plus ~30% headroom for activations/runtime. LoRA-only
    holds the base weights but trains tiny adapters (~1.3x params).
    Deliberately approximate — it only drives a soft warning.
    """
    factor = 4.0 if full_finetune else 1.3
    overhead = 1.3
    return (num_params * dtype_bytes * factor * overhead) / (1024**3)


def resource_fit_warning(num_params: Any, resources: object, model_name: str = "") -> str | None:
    """OPTIONAL pre-link fit check — returns a formatted warning string if the
    model likely won't run on the dataset's assigned compute, else ``None``.

    ``resources`` is whatever the link/check-model API returns about the
    dataset's edge compute. This is a NO-OP (returns ``None``) until the
    backend starts returning it, so the check can ship now and activate
    automatically once the API is updated. Expected shape (see backend
    ticket)::

        {"cpu_cores": int, "memory_gb": float,
         "gpu": bool, "gpu_memory_gb": float | null}

    The model is linked regardless; this only warns.
    """
    if not isinstance(resources, dict) or not num_params:
        return None
    fields = cast("dict[str, Any]", resources)
    gpu = fields.get("gpu")
    gpu_mem = fields.get("gpu_memory_gb")
    cpu_mem = fields.get("memory_gb")
    if gpu:
        # A GPU is present, so training runs on GPU memory — never compare
        # against CPU RAM here. If the GPU's memory wasn't reported, we can't
        # assess fit, so skip (rather than falsely warn / mislabel "no GPU").
        if not gpu_mem:
            return None
        available, where = float(gpu_mem), "GPU memory"
    elif cpu_mem is not None:
        available, where = float(cpu_mem), "CPU RAM, no GPU"
    else:
        return None  # no usable memory field yet -> skip
    required = estimate_training_memory_gb(num_params, full_finetune=True)
    if required <= available:
        return None
    return (
        "\n"
        "  ⚠️  Resource warning — this model may not run on the selected dataset\n"
        "\n"
        f"      Model              : {model_name}\n"
        f"      Estimated memory   : ~{required:.1f} GB  (full fine-tuning, "
        f"{num_params:,} params)\n"
        f"      Available on edge  : {available:.1f} GB  ({where})\n"
        "\n"
        "      The model has been linked, but training may fail with an\n"
        "      out-of-memory error or run very slowly on this dataset's\n"
        "      assigned compute.\n"
        "\n"
        "      Suggestion: pick a smaller model, or enable LoRA in the\n"
        "      training plan to cut trainable parameters and memory.\n"
    )


def get_cpu_gpu_estimate(
    input_data: Any,
    output_data: Any,
    model: UserModel,
    batchsize: int,
    loss: UserLoss,
    take_gpu_est: bool = True,
    output_scale: float = 1.0,
) -> str | None:
    """``output_scale`` sizes ``output_data`` to the items the estimate assumes
    it covers when the caller measured a smaller batch."""
    estimated_cpu_memory = estimate_cpu_memory(batchsize)

    total_input_bytes = get_dataset_size(input_data, batchsize)
    total_output_bytes = int(get_output_size(output_data, batchsize) * output_scale)
    total_model_params = get_model_memory_usage(model, loss)
    total_bytes_count = total_input_bytes + total_output_bytes + total_model_params

    if take_gpu_est:
        data_parallel_factor = (
            1  # Increase if using data parallelism, e.g., 2 for two GPUs
        )
        precision_factor = (
            0.5  # Adjust if changing precision, e.g., 0.5 if using float16 on GPU
        )
        optimizer_memory_factor = 3
        estimated_gpu_memory = int(
            estimated_cpu_memory
            * data_parallel_factor
            * precision_factor
            * optimizer_memory_factor
        )
    else:
        estimated_gpu_memory = 0

    # The limit refuses the upload, and it was set on a total without Adam's
    # state: that state moves the category, never what uploads.
    if check_limit(total_bytes_count - get_adam_state_size(model)):
        return categorize_utilization(
            total_bytes_count, estimated_cpu_memory, estimated_gpu_memory
        )
    else:
        return None


def categorize_utilization(total_memory: float, cpu_memory: float, gpu_memory: float) -> str:
    """
    Categorizes memory utilization as "high" or "low" based on predefined thresholds.

    Parameters:
        total_memory (float): The total memory usage in bytes.
        cpu_memory (float): The estimated CPU memory usage in bytes.
        gpu_memory (float): The estimated GPU memory usage in bytes.

    Returns:
        str: "high" when any one of the three is above its threshold, else "low".
    """
    thresholds = {
        "total": 603590000,  # 603.59 million bytes for total memory
        "cpu": 90637600000,  # 90.64 billion bytes for CPU memory
        "gpu": 165956400000,  # 165.96 billion bytes for GPU memory
    }
    categories = {
        "total": 1 if total_memory > thresholds["total"] else 0,
        "cpu": 1 if cpu_memory > thresholds["cpu"] else 0,
        "gpu": 1 if gpu_memory > thresholds["gpu"] else 0,
    }

    # Count how many are 'High'
    high_count = sum(category for category in categories.values())

    # Any one of the three above its threshold makes the model "high"
    overall_util_category = "high" if high_count >= 1 else "low"
    return overall_util_category


def get_dataset_size(data_loader: Any, batchsize: int) -> int:
    total_size = 0
    # Iterate through all the batches in the data loader
    for batch in data_loader:
        # Handle complex batch structures such as dictionaries or tuples of tensors
        total_size += recurse_through_structure(batch)
    if batchsize > 10:
        total_size = int(total_size * (batchsize / 10))
    return total_size


def recurse_through_structure(element: Any) -> int:
    import torch

    size = 0
    if isinstance(element, dict):
        for value in cast("dict[Any, Any]", element).values():
            size += recurse_through_structure(value)
    elif isinstance(element, (list, tuple)):
        for item in cast("list[Any] | tuple[Any, ...]", element):
            size += recurse_through_structure(item)
    elif torch.is_tensor(element):
        size += element.nelement() * element.element_size()
    return size


def get_output_size(outputs: Any, batchsize: int) -> int:
    total_size = 0
    for output in outputs:  # outputs might be a list of dictionaries
        total_size += recurse_through_structure(output)
    if batchsize > 10:
        total_size = int(total_size * (batchsize / 10))
    return total_size


def get_adam_state_size(model: UserModel) -> int:
    """Bytes Adam keeps for ``model`` once it steps: two moments the size of each
    trainable parameter. Computed, because the optimizer holds none before a step."""
    return 2 * sum(p.numel() * p.element_size() for p in model.parameters() if p.requires_grad)


def get_model_memory_usage(model: UserModel, loss: UserLoss) -> int:
    """Bytes of the model's parameters, Adam's state and the loss's parameters."""
    total_param_size = sum(p.numel() * p.element_size() for p in model.parameters())

    # Additional memory used by custom loss function (if applicable)
    total_loss_size = 0
    if loss is not None and hasattr(loss, "parameters"):
        total_loss_size = sum(p.numel() * p.element_size() for p in loss.parameters())

    return total_param_size + get_adam_state_size(model) + total_loss_size


def estimate_cpu_memory(batchsize: int) -> int:
    # psutil loads on first use: `import tracebloc` reaches this module.
    import psutil

    scale_factor = int(batchsize / 10)
    # Get the current process
    process = psutil.Process(os.getpid())
    # Get memory usage in bytes
    memory_info = process.memory_info()
    memory_used = memory_info.rss
    max_memory_util = memory_used * scale_factor
    return max_memory_util


def check_limit(total_memory: float) -> bool:
    # Define the memory threshold (2 GB in bytes)
    memory_threshold = 2000000000

    # Check if the total memory usage exceeds the threshold
    if total_memory > memory_threshold:
        return False

    return True
