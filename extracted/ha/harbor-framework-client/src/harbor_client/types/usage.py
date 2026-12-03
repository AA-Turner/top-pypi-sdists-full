from __future__ import annotations
from pydantic import Field
from typing import Optional
from typing import Any
from typing import Union
from .utils.base_model import BaseModel


class Usage(BaseModel):
    """Usage

    :param n_input_tokens: All input tokens: uncached input plus cache reads and cache writes.
    :type n_input_tokens: float
    :param n_cache_read_input_tokens: Input tokens read from the prompt cache, included in n_input_tokens. null means the client did not report cache reads; 0 means it reported zero.
    :type n_cache_read_input_tokens: float
    :param n_cache_write_input_tokens: Input tokens written to the prompt cache, included in n_input_tokens. null means the client did not report cache writes; 0 means it reported zero.
    :type n_cache_write_input_tokens: float
    :param n_output_tokens: n_output_tokens
    :type n_output_tokens: float
    :param cost_usd: cost_usd
    :type cost_usd: float
    """

    n_input_tokens: Optional[float] = Field(
        description="All input tokens: uncached input plus cache reads and cache writes."
    )
    n_cache_read_input_tokens: Optional[float] = Field(
        description="Input tokens read from the prompt cache, included in n_input_tokens. null means the client did not report cache reads; 0 means it reported zero."
    )
    n_cache_write_input_tokens: Optional[float]
    n_output_tokens: Optional[float]
    cost_usd: Optional[float]
