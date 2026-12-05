"""Where a call gets its Mistral client: shared by the resource tools and the worker's own model calls."""

from collections.abc import Callable
from contextlib import AbstractAsyncContextManager

from mistralai.client import Mistral

type MistralClientFactory = Callable[[], AbstractAsyncContextManager[Mistral]]
