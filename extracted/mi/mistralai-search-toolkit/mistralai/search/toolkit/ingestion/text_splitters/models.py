from pydantic import BaseModel, ConfigDict


class TextFragment(BaseModel):
    """A fragment of text produced by a text splitter, before it becomes a DocumentChunk."""

    model_config = ConfigDict(frozen=True)

    content: str
    start_offset: int  # inclusive
    end_offset: int  # exclusive
