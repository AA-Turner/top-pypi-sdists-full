import pytest

from beta9 import terminal
from beta9.abstractions import vm as vm_module
from beta9.abstractions.image import Image
from beta9.abstractions.sandbox import Sandbox
from beta9.type import GpuType, Pool


@pytest.mark.parametrize(
    "options,base",
    [
        ({"use_vm": True, "gpu": GpuType.RTX4090}, vm_module.DEFAULT_VM_GPU_BASE_IMAGE),
        ({"use_vm": True, "gpu": ["RTX4090"]}, vm_module.DEFAULT_VM_GPU_BASE_IMAGE),
        ({"use_vm": True, "pool": Pool(gpu="RTX4090")}, vm_module.DEFAULT_VM_GPU_BASE_IMAGE),
        ({"use_vm": True}, ""),
        ({"gpu": GpuType.RTX4090}, ""),
        # The gateway refuses a VM more than one GPU type, so there is no image to choose.
        ({"use_vm": True, "gpu": ["RTX4090", "A10G"]}, ""),
    ],
)
def test_default_sandbox_image_brings_the_vm_gpu_driver(options, base):
    sandbox = Sandbox(**options)
    assert sandbox.image.base_image == base
    assert sandbox.image.python_version == "python3.11"
    assert sandbox.image.ignore_python is True


def test_default_sandbox_images_are_not_shared():
    gpu_vm = Sandbox(use_vm=True, gpu=GpuType.RTX4090)
    sandbox = Sandbox()
    assert sandbox.image is not gpu_vm.image
    assert sandbox.image.base_image == ""


def test_explicit_sandbox_image_is_unchanged_on_a_gpu_vm():
    image = Image(python_version="python3.12")
    sandbox = Sandbox(use_vm=True, gpu=GpuType.RTX4090, image=image)
    assert sandbox.image is image
    assert image.base_image == ""
    assert image.python_version == "python3.12"


def test_image_none_keeps_the_gateway_python_version():
    assert Sandbox(image=None).image.python_version == "python3"
    gpu_vm = Sandbox(use_vm=True, gpu=GpuType.RTX4090, image=None)
    assert gpu_vm.image.base_image == vm_module.DEFAULT_VM_GPU_BASE_IMAGE
    assert gpu_vm.image.python_version == "python3"


@pytest.mark.parametrize("gpu", [GpuType.Any, GpuType.V100, GpuType.V100_32, GpuType.GAUDI2])
def test_vm_sandbox_without_a_default_gpu_driver_keeps_the_default_image(gpu, monkeypatch):
    warnings = []
    monkeypatch.setattr(terminal, "warn", warnings.append)
    assert Sandbox(use_vm=True, gpu=gpu).image.base_image == ""
    assert len(warnings) == 1
    assert "no guest driver" in warnings[0]
    # Containers use the host driver through nvproxy.
    assert Sandbox(gpu=gpu).image.base_image == ""
    assert len(warnings) == 1


def test_unknown_vm_gpu_fails_when_the_sandbox_is_created():
    sandbox = Sandbox(use_vm=True, gpu="MI300X")
    assert sandbox.image.base_image == ""
    with pytest.raises(ValueError):
        sandbox.parse_gpu(sandbox.gpu)
