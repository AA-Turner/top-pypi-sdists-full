"""The dataset fields that key, name and place an RL task, and the readers every integration shares."""

from .task_label import (
    DATASET_NAME_FIELD,
    TASK_DESCRIPTION_FIELD,
    TASK_ID_FIELD,
    TASK_NAME_FIELD,
    get_dataset_name,
    get_task_label,
)

__all__ = [
    "DATASET_NAME_FIELD",
    "TASK_DESCRIPTION_FIELD",
    "TASK_ID_FIELD",
    "TASK_NAME_FIELD",
    "get_dataset_name",
    "get_task_label",
]
