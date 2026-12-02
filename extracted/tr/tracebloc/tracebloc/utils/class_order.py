"""The class order a model's head must follow (backend#5686, RFC-0243 D10).

One renderer for both places the SDK prints it: the dataset link and the
inference-only start.
"""

from typing import Any, cast


def class_order_text(class_order: object) -> str | None:
    """The class order a model's head must follow, as the platform publishes it.

    The platform answers the dataset link and the inference-only start with
    ``class_order`` (backend#5686, RFC-0243 D10): output ``i`` of the model is
    ``class_order[i]``. Returns one ``index: class`` line per class under a
    heading, or ``None`` when the answer carries no order (a task with no class
    order, or an older platform) so the caller keeps its own output.
    """
    if not isinstance(class_order, (list, tuple)) or not class_order:
        return None
    order = cast("list[Any] | tuple[Any, ...]", class_order)
    lines = [f"  {index}: {name}" for index, name in enumerate(order)]
    return "classOrder (model output index: class):\n" + "\n".join(lines)
