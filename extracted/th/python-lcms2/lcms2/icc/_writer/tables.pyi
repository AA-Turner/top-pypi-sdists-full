from .context import Context

__all__ = ["clip_reason", "fallback_reasons", "write_tables"]

def clip_reason(ctx: Context) -> str: ...
def fallback_reasons(ctx: Context, forced: bool) -> list: ...
def write_tables(
    ctx: Context,
    tags: dict,
    notes: list,
    force_clut: bool,
    strict: bool,
    dense: bool | None = None,
) -> str: ...
