from __future__ import annotations
from pydantic import Field
from typing import Optional
from typing import Any
from typing import Union
from .utils.base_model import BaseModel


class ResultModelUsage(BaseModel):
    """ResultModelUsage

    :param name: name
    :type name: str
    :param provider: provider, defaults to None
    :type provider: str, optional
    :param n_input_tokens: All input tokens: uncached input plus cache reads and cache writes., defaults to None
    :type n_input_tokens: int, optional
    :param n_output_tokens: n_output_tokens, defaults to None
    :type n_output_tokens: int, optional
    :param n_cache_read_input_tokens: Input tokens read from the prompt cache, included in n_input_tokens. null means not reported; 0 means the client reported zero. Omitting the field is the same as null., defaults to None
    :type n_cache_read_input_tokens: int, optional
    :param n_cache_write_input_tokens: Input tokens written to the prompt cache, included in n_input_tokens. null means not reported; 0 means the client reported zero. Omitting the field is the same as null. Stored as reported, without cross-field checks., defaults to None
    :type n_cache_write_input_tokens: int, optional
    :param cost_usd: cost_usd, defaults to None
    :type cost_usd: float, optional
    """

    name: str
    provider: Optional[str] = Field(default=None)
    n_input_tokens: Optional[int] = Field(default=None)
    n_output_tokens: Optional[int] = Field(default=None)
    n_cache_read_input_tokens: Optional[int] = Field(default=None)
    n_cache_write_input_tokens: Optional[int] = Field(default=None)
    cost_usd: Optional[float] = Field(default=None)
