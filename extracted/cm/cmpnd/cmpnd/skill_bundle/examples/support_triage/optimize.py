"""Local GEPA for support-triage, recorded on Cmpnd under the program's name.

Run from this folder: uv run --env-file ../.env python optimize.py
"""

import dspy
from program import lm, program
from task import metric, trainset, valset

import cmpnd

triage = cmpnd.Program("support-triage", module=program, lm=lm)

gepa = dspy.GEPA(
    metric=metric,
    auto="light",
    reflection_lm=dspy.LM("openai/gpt-5"),
    num_threads=8,
    track_stats=True,
)

with cmpnd.Client(project_tags=["support-triage-opt"]) as sdk:
    optimized = sdk.optimize_program(triage, gepa, trainset=trainset, valset=valset)

# Save as a candidate. program.py loads only optimized.json, so nothing changes
# until the user approves and the candidate is copied over it.
optimized.module.save("candidate.json")
print("saved candidate.json")
print("find the run: cmpnd optimizations list --limit 10, the row with this program's program_id")
