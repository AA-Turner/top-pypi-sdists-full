# File generated from our OpenAPI spec by Spotless. See CONTRIBUTING.md for details.

from __future__ import annotations

from collections.abc import Iterable
from typing import Required, TypedDict

from trajectory.types.specs.task_spec_param import TaskSpecParam


class IngestionValidateTaskPartParams(TypedDict, total=False):
  tasks: Required[Iterable[TaskSpecParam]]
