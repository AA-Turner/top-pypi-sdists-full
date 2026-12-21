"""Model facts a user may state on any completion config, and what each adapter can do."""

from typing import Annotated, ClassVar

from pydantic import BaseModel, Field

from .profile import AdapterCapabilities, InputModality


def _unset(value: object) -> bool:
    return value is None


class ModelFactSettings(BaseModel):
    """What the user knows about the model; `None` leaves it to the profile compile.

    Each config class also states, in `adapter_capabilities`, what its adapter can send
    and report, whatever the model can do.
    """

    adapter_capabilities: ClassVar[AdapterCapabilities]

    context_window: Annotated[int | None, Field(gt=0)] = Field(default=None, exclude_if=_unset)
    max_output_tokens: Annotated[int | None, Field(gt=0)] = Field(default=None, exclude_if=_unset)
    # The kinds of input the model reads, such as ["text", "image"]. The model gets
    # only those its adapter can also send; text always.
    input_modalities: list[InputModality] | None = Field(default=None, exclude_if=_unset)
    # The most images one request may hold. It wins over the model card, the known-model
    # table and the wire format's default; set it when the provider takes another count.
    # At most 2**32 - 1, the largest count Core reads (a u32): `MAXIMUM_IMAGE_LIMIT` in
    # `profile.types`.
    max_images: Annotated[int | None, Field(gt=0, le=2**32 - 1)] = Field(
        default=None, exclude_if=_unset
    )

    def configured_reasoning(self) -> str | None:
        """The reasoning setting as written: a standard one or the provider's own name."""
        return None

    def pinned_max_tokens(self) -> int | None:
        """The output cap every request on this route sends, where the user pinned one."""
        return None


__all__ = ["ModelFactSettings"]
