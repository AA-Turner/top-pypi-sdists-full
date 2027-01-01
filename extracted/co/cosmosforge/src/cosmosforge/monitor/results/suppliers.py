"""Identify supplier batches without changing account ownership."""

# The dated SCI-Kimi imports are supplier batches. Replay and internal
# science folders keep their original classification.
SUPPLIER_OWNER = "jiangdazhi"
SUPPLIER_PREFIXES = ("sci-kimi-2026-", "data-company-", "tb-company-")


def is_supplier(row):
    return row["owner"] == SUPPLIER_OWNER and row["folder"].startswith(SUPPLIER_PREFIXES)
