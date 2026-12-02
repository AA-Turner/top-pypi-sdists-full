"""Hosted GEPA task for support-triage on gpt-5-mini.

cmpnd optimize gepa task_gpt5mini.py support-triage \
  --include task.py --include program.py --include data \
  --reflection-model openai/gpt-5 --auto light --provider openai
"""

from task import build, metric, trainset, valset  # noqa: F401  (the run reads these names)

program = build("openai/gpt-5-mini")
