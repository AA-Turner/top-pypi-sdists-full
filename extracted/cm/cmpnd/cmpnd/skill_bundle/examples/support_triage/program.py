"""support-triage: route a customer support ticket to a team, with a one-line summary.

The deployable file. `cmpnd deploy program.py support-triage` uploads it, local
scripts import `program` and `lm` from it, and task.py builds fresh copies with
`make_program`.
"""

import os
from pathlib import Path
from typing import Literal

import dspy


class TriageTicket(dspy.Signature):
    """Route a customer support ticket to the team that should handle it."""

    ticket: str = dspy.InputField(desc="The customer's message, verbatim.")
    team: Literal["billing", "technical", "account", "other"] = dspy.OutputField()
    summary: str = dspy.OutputField(desc="One sentence a support agent can act on.")


def make_program():
    """The program: one model call. task.py builds fresh copies with this."""
    return dspy.Predict(TriageTicket)


# Cmpnd supplies the provider key on the platform; locally it comes from the
# environment. Never write a key here.
lm = dspy.LM(
    "openai/gpt-5-mini",
    api_key=os.environ.get("OPENAI_API_KEY"),
)
dspy.configure(lm=lm)

program = make_program()

# The saved state of the current version, when an optimization produced one.
# A saved state carries the model it was optimized on, so set this file's model
# again after loading: the model above is the one this program deploys with.
_state = Path(__file__).parent / "optimized.json"
if _state.exists():
    program.load(_state)
    program.set_lm(lm)
