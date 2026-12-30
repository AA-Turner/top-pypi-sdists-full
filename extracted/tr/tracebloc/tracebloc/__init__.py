import os as _os

# With `kernels` installed, as transformers 5.25 requires, `from_pretrained` downloads
# compiled kernels from the Hugging Face Hub into the model unless this is off. The
# training images keep it off, so the SDK runs the same stock layers; a set value wins.
_os.environ.setdefault("USE_HUB_KERNELS", "NO")

from .user import User as User  # noqa: E402
