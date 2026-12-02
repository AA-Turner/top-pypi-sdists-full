"""
Example: Using Goal on evaluators.

Demonstrates how to attach pass/fail goals to evaluators using the
Goal helper class. Goals are stored alongside the run and can be
used to gate CI pipelines or highlight regressions in AI Studio.
"""

import asyncio
from typing import TypedDict

from mistralai.client.models.chatcompletionrequest import ChatCompletionRequestMessage
from mistralai.client.models.usermessage import UserMessage

from examples.utils import initialize_mistral_client
from mistralai.evaluations import Evaluation, Evaluator, Goal, Project, ScorerContext, System, TaskContext


class MathItem(TypedDict):
    question: str
    expected: float


dataset: list[MathItem] = [
    {"question": "What is 2 + 2?", "expected": 4},
    {"question": "What is 10 / 3?", "expected": 3.33},
    {"question": "What is 7 * 8?", "expected": 56},
]


client = initialize_mistral_client()


async def task(ctx: TaskContext) -> str:
    messages: list[ChatCompletionRequestMessage] = [
        UserMessage(content=ctx.input_record["question"] + " Reply with ONLY the number."),
    ]
    response = await client.chat.complete_async(
        model=str(ctx.system.params["model"]),
        messages=messages,
    )
    message = response.choices[0].message
    if message is None:
        msg = "Model returned an empty response"
        raise ValueError(msg)
    return str(message.content)


def accuracy_scorer(ctx: ScorerContext) -> int:
    try:
        return 1 if abs(float(ctx.output) - ctx.input_record["expected"]) < 0.1 else 0
    except ValueError:
        return 0


def confidence_scorer(ctx: ScorerContext) -> float:
    try:
        float(ctx.output)
        return 1.0
    except ValueError:
        return 0.0


async def main() -> None:
    run = await client.evaluation.run(
        project=Project(name="SDK Examples"),
        evaluation=Evaluation(name="Goals Demo"),
        system=System(name="mistral-small", params={"model": "mistral-small-latest"}),
        tags=["model:mistral-small"],
        task=task,
        evaluators=[
            # accuracy must be >= 0.8 (gte infers direction="maximize")
            Evaluator(name="accuracy", scorer=accuracy_scorer, goal=Goal.gte(0.8)),
            # confidence must be >= 0.9
            Evaluator(name="confidence", scorer=confidence_scorer, goal=Goal.gte(0.9)),
        ],
        dataset=dataset,
        local=False,
    )

    run.show(level="generations")


if __name__ == "__main__":
    asyncio.run(main())
