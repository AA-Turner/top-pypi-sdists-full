"""A custom GEPA proposer: instructions that generalize instead of memorizing.

Hand this to ``client.optimize_deployment(..., proposer=...)`` and it replaces the
platform's own instruction proposer — the step that reads a component's failures and
writes its next instruction. Everything else about the run is unchanged.

    import generalizing_proposer

    client = cmpnd.Client()
    openai = client.get_provider("openai")  # a provider your organization added
    deployment = client.deploy_program(cmpnd.Program("my-program", module=program, lm=lm), provider=openai)
    client.optimize_deployment(
        deployment,
        optimizer="gepa",
        trainset=train,
        valset=val,
        metric=my_metric,
        provider=openai,
        proposer=generalizing_proposer.propose,
        lms={"proposer-lm": dspy.LM("openai/gpt-6-luna", max_tokens=8000)},
        reflection_lm=dspy.LM("openai/gpt-6-luna"),
        max_metric_calls=200,
    )

WHY REPLACE THE PROPOSER AT ALL

The stock proposer asks the reflection model to fold "niche and domain specific factual
information" from the execution traces into the new instruction. That helps on some
tasks and overfits on others: entities, numbers and answers from the training examples
get copied into the prompt, and the prompt then does worse on inputs it has never seen.

This one asks for something different, in three steps. Infer the task from the examples,
because the model reading the instruction will never see them. Diagnose each failure and
name the general rule that would have prevented it. Then write the replacement from those
rules — and only from those rules.

The approach is `skilled-proposer` (https://github.com/cmpnd-ai/skilled-proposer, MIT),
written for a proposer that runs on your machine. What is taken here is the shape of the
procedure and the anti-overfitting principle, not its code: the prompt text below is this
file's own, and none of that package's plumbing — its skill loader, its compression pass,
its Flex code proposer — is reproduced. Reach for the package itself when you are running
GEPA locally; this file is what the same idea looks like inside a sandbox.

WHAT A SANDBOXED PROPOSER CAN AND CANNOT DO

Your proposer is your code, so the platform runs it where it runs the rest of your code:
in a fresh sandbox per proposal, built from this file's recovered source. Three
consequences shape everything below.

*There is no filesystem.* Reference material has to be a module-level string — see
``SKILL`` — because a path would resolve to nothing. Module-level constants and local
helper functions travel with the proposer; anything you would have opened does not.

*There is no ambient model.* ``lms`` hands over the LMs the run declared, by name, and
``lms["proposer-lm"]`` is the one this file asks for. Declare it in ``optimize(lms=...)``
or the proposal is refused naming what the run does hold. A proposer that rewrites text
without consulting a model needs no ``lms`` parameter at all.

*There is no state.* Each proposal is a fresh instance, so nothing accumulates across
iterations. A proposer that wants history has to be handed it as data.

TRY IT WITHOUT SPENDING A RUN

``python examples/generalizing_proposer.py`` proposes once against the sample reflective
dataset at the bottom of this file, using whatever LM ``dspy`` is configured with, and
prints what it wrote. That is the cheapest way to see whether your meta-prompt says what
you meant before an optimization pays for it.
"""

from __future__ import annotations

import dspy

# The reference material the proposal model gets to apply — inlined, because a sandboxed
# proposer has no filesystem to read a guide from. Keep it short: it is re-sent on every
# proposal of every iteration, so it competes with the failures for the model's attention
# as much as for its context window.
SKILL = """\
Writing instructions that generalize:

- State the task, then the rules. A model reading the instruction has no access to the
  examples it was tuned on.
- Prefer a rule over an example. "Answer with a single lowercase word" survives inputs
  you have never seen; "for spiders, answer eight" does not.
- Name the failure mode, not the fix. "Do not restate the question" is a rule; "answer
  'paris'" is a memorized answer wearing a rule's clothes.
- Keep the imperative voice and the second person. Instructions are read as commands.
- Say what to do when the input is unlike anything described, rather than leaving it to
  be guessed.
"""

# Guidance applied to every proposal, and the place to put anything specific to your task
# — a house style, an output format, a constraint the metric checks for.
GUIDANCE = "Write in the imperative. No preamble, no explanation, no markdown fences."

# Instructions grow if nothing stops them: each iteration has more failures to account
# for, and the easiest way to account for one is another sentence. A budget is what keeps
# the twentieth iteration's instruction readable — and short instructions are cheaper on
# every rollout that follows, which is most of what a run spends.
MAX_WORDS = 200

# How many of a component's records to reflect on. GEPA has already reduced each rollout
# to its worst invocation, so this is a bound on the PROMPT rather than on the evidence:
# past a handful, more failures mostly crowd out the skill above.
MAX_RECORDS = 6


class RewriteInstruction(dspy.Signature):
    """Rewrite one component's instruction so that it generalizes.

    Work in three steps, and do not skip the first two:

    1. Infer the task. Read the inputs and outputs and say to yourself what this
       component is for. Whoever follows the instruction you write will not see these
       examples, so anything they need must be in the instruction itself.

    2. Diagnose the failures. For each one, ask why it happened and what general rule
       would have prevented it. A rule is something that applies to inputs you have not
       seen; a fact copied out of an example is not.

    3. Write the replacement from those rules. Include no entity, number, answer or
       phrasing that appears only in the examples above — an instruction that recites
       its training data scores well on it and worse on everything else.
    """

    skill: str = dspy.InputField(desc="Reference material on writing instructions. Apply it.")
    current_instruction: str = dspy.InputField(desc="The instruction being replaced.")
    failures: str = dspy.InputField(desc="What this component was given, what it produced, and how it was judged.")
    guidance: str = dspy.InputField(desc="Additional constraints on the instruction you write.")
    word_budget: int = dspy.InputField(desc="The most words the new instruction may be.")
    new_instruction: str = dspy.OutputField(desc="The replacement instruction, and nothing else.")


def propose(
    candidate: dict[str, str],
    reflective_dataset: dict[str, list[dict[str, object]]],
    components: list[str],
    lms: dict[str, object] | None = None,
) -> dict[str, str]:
    """Write the next instruction for each component under reflection.

    ``candidate`` maps component name to the instruction it currently holds,
    ``reflective_dataset`` maps each component to the records worth reflecting on, and
    ``components`` is what this turn may rewrite — a proposal naming anything else is
    refused, naming it.

    Return only what you rewrote. A component left out means "no proposal for this one",
    which is an honest answer for a turn that had nothing to say and costs the run
    nothing: GEPA skips it and spends no rollouts evaluating an unchanged candidate.
    """
    # `None` only for a caller running this in-process (see the module docstring): dspy
    # resolves `lm=None` to whatever the process configured, and inside the sandbox the
    # run's own binding is what arrives.
    lm = lms["proposer-lm"] if lms else None
    rewrite = dspy.Predict(RewriteInstruction)

    proposed: dict[str, str] = {}
    for component in components:
        records = reflective_dataset.get(component) or []
        if not records:
            # Nothing to reflect on, so there is nothing to learn from — and an
            # instruction rewritten from no evidence is a coin flip the run pays a
            # minibatch to evaluate.
            continue
        answer = rewrite(
            skill=SKILL,
            current_instruction=candidate[component],
            failures=_render(records),
            guidance=GUIDANCE,
            word_budget=MAX_WORDS,
            lm=lm,
        )
        instruction = _trim(str(answer.new_instruction), MAX_WORDS)
        if instruction and instruction != candidate[component]:
            proposed[component] = instruction
    return proposed


def _render(records: list[dict[str, object]]) -> str:
    """The records as text a model can read.

    GEPA's own shape: each record carries ``Inputs``, ``Generated Outputs`` and
    ``Feedback`` — the last being whatever your metric returned as feedback, which is the
    only place the proposal model learns what "wrong" meant.
    """
    blocks = []
    for index, record in enumerate(records[:MAX_RECORDS], start=1):
        blocks.append(
            f"--- failure {index} ---\n"
            f"Given: {record.get('Inputs')}\n"
            f"It produced: {record.get('Generated Outputs')}\n"
            f"Judged: {record.get('Feedback')}"
        )
    return "\n".join(blocks)


def _trim(text: str, budget: int) -> str:
    """The instruction, within the budget, as a plain paragraph.

    Truncation is the last resort and not the mechanism: the signature states the budget,
    so a model that respects it never reaches this. What this stops is the run silently
    accepting a thousand-word instruction that every later rollout then pays for.
    """
    stripped = text.strip().strip("`").strip()
    words = stripped.split()
    if len(words) <= budget:
        return stripped
    return " ".join(words[:budget]).rstrip(",;:") + "."


# --- a dry run, so a proposer can be read before it is paid for ---------------

# One component with two failures, in the shape GEPA hands over. Enough to see whether the
# meta-prompt above produces a rule or recites an answer — which is the whole question.
SAMPLE_DATASET: dict[str, list[dict[str, object]]] = {
    "answer": [
        {
            "Inputs": {"question": "What is the capital of France?"},
            "Generated Outputs": {"answer": "The capital of France is Paris."},
            "Feedback": "answered 'the capital of france is paris' but the expected answer is 'paris'; "
            "answer in one lowercase word",
        },
        {
            "Inputs": {"question": "How many legs does a spider have?"},
            "Generated Outputs": {"answer": "Spiders have eight legs."},
            "Feedback": "answered 'spiders have eight legs' but the expected answer is 'eight'; "
            "answer in one lowercase word",
        },
    ]
}


def main() -> int:
    import os

    model = os.environ.get("PROPOSER_LM") or "openai/gpt-4o-mini"
    dspy.configure(lm=dspy.LM(model))
    proposed = propose(
        candidate={"answer": "Answer the question."},
        reflective_dataset=SAMPLE_DATASET,
        components=["answer"],
    )
    if not proposed:
        print("the proposer had nothing to say about this dataset")
        return 1
    for component, instruction in proposed.items():
        print(f"{component}:\n{instruction}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
