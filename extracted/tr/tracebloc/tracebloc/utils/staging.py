"""Where a model's staging directory (``tmpmodel_<name>``) lives."""

import os

#: Longest model name carried into the directory name.
MAX_STAGING_NAME_LENGTH = 64


def model_staging_dir(model_path: str, model_name: str) -> str:
    """Path of the ``tmpmodel_<name>`` directory beside ``model_path``.

    Validation and linking share it, so both must derive it here.
    """
    return os.path.join(
        os.path.dirname(model_path),
        f"tmpmodel_{model_name[:MAX_STAGING_NAME_LENGTH]}",
    )
