from beta9.abstractions import base as base_module
from beta9.abstractions.image import Image


def test_a_catalog_image_is_a_name_that_the_gateway_resolves(monkeypatch):
    # A deployed module names its images again in every container that imports it, so
    # a lookup here would be paid on each cold start.
    def no_channel():
        raise AssertionError("naming an image must not connect to the gateway")

    monkeypatch.setattr(base_module, "get_channel", no_channel)

    assert Image.from_catalog("debian").base_image == "catalog://debian"
    assert Image.ubuntu().base_image == "catalog://ubuntu"
    assert Image.nvidia().base_image == "catalog://nvidia"

    # The name travels in the request that builds the image, with what was added to it.
    image = Image.nvidia().apt_install("blender").pip_install("numpy")
    assert image._verify_request().existing_image_uri == "catalog://nvidia"
    assert [step.type for step in image.build_steps] == ["shell", "pip"]
