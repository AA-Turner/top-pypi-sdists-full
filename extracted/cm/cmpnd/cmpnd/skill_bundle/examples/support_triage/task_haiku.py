"""Hosted GEPA task for support-triage on Claude Haiku. Only the model differs
from task_gpt5mini.py, so the two runs compare.

cmpnd optimize gepa task_haiku.py support-triage \
  --include task.py --include program.py --include data \
  --reflection-model openai/gpt-5 --reflection-provider openai \
  --auto light --provider anthropic
"""

from task import build, metric, trainset, valset  # noqa: F401  (the run reads these names)

program = build("anthropic/claude-haiku-5-5")
