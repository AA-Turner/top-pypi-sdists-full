"""
Example: Evaluate fact extraction from text.

In this example, we use Mistral models to extract facts from biographical texts
and evaluate both the recall (completeness) and conciseness of the extraction.

Expected output: See examples/fact_extraction/expected_output.txt
"""

import asyncio
from typing import TypedDict

from pydantic import BaseModel

from examples.utils import initialize_mistral_client
from mistralai.evaluations import Evaluation, Evaluator, Project, Score, ScorerContext, System, TaskContext


class FactItem(TypedDict):
    text: str
    facts: list[str]


# Our dataset contains biographical texts and the expected facts to extract.
# The "facts" list contains ground truth facts that should be identified from the text.
dataset: list[FactItem] = [
    {
        "text": (
            "Kimberly 'Kim' Wong is widely regarded as one of the most talented wildlife "
            "photographers of her generation. Her evocative and deeply personal style has "
            "resonated with audiences around the world, earning her a passionate following "
            "among nature enthusiasts. Over the course of her career, she has documented "
            "over 300 species across multiple continents."
        ),
        "facts": ["wildlife photographer", "documented 300 species"],
    },
    {
        "text": (
            "Avery Johnson has always been fascinated by the stories hidden in old paper "
            "and fading ink. His quiet dedication to preserving the past is evident in "
            "everything he does, from the careful way he handles fragile manuscripts to "
            "the enthusiasm he brings to public talks about archival work. Last year, he "
            "digitized over 12,000 documents while working at the Boston Public Library."
        ),
        "facts": ["12,000 documents", "works at Boston Public Library"],
    },
    {
        "text": (
            "Taylor Brown's empathy and tireless advocacy have made her a beloved figure "
            "in her community. Friends and colleagues describe her as someone who never "
            "stops looking for ways to help others, especially young people facing difficult "
            "circumstances. Her nonprofit has placed over 400 young people in transitional "
            "housing since 2019."
        ),
        "facts": ["has a nonprofit since 2019", "400 people housed"],
    },
]


client = initialize_mistral_client()


# Define response schemas for structured outputs
class FactList(BaseModel):
    facts: list[str]


class RecallJudgment(BaseModel):
    score: float
    comment: str


async def task(ctx: TaskContext) -> FactList:
    # Extract facts from the text using client.chat.parse.
    # The Pydantic model is returned directly — no need for .model_dump() or -> JsonValue.
    # The SDK serializes it at the upload boundary.
    completion = await client.chat.parse_async(
        model=str(ctx.system.params["model"]),
        messages=[
            {
                "role": "user",
                "content": (
                    "Extract one very short (few words max) facts from the following text."
                    f" Text: {ctx.input_record['text']}"
                ),
            }
        ],
        response_format=FactList,
    )
    choices = completion.choices
    if not choices:
        msg = "Expected chat completion to include at least one choice"
        raise ValueError(msg)

    message = choices[0].message
    if message is None or message.parsed is None:
        msg = "Expected chat completion choice to include a parsed message"
        raise ValueError(msg)

    return message.parsed


async def recall_scorer(ctx: ScorerContext) -> Score:
    # Use an LLM judge to evaluate recall, returning a score and a comment
    groundtruth_facts = "\n".join(f"- {fact}" for fact in ctx.input_record["facts"])
    predicted_facts = "\n".join(f"- {fact}" for fact in ctx.output.facts)

    completion = await client.chat.parse_async(
        model="mistral-small-latest",
        messages=[
            {
                "role": "user",
                "content": (
                    f"You are evaluating a fact extraction system.\n\n"
                    f"Ground truth facts:\n{groundtruth_facts}\n\n"
                    f"Predicted facts:\n{predicted_facts}\n\n"
                    f"Compute a recall score between 0.0 and 1.0: the fraction of ground truth "
                    f"facts that are present in the predicted facts. A fact is considered present "
                    f"if its meaning is captured, even if worded differently.\n"
                    f"Also provide a short comment listing which ground truth facts are missing."
                ),
            }
        ],
        response_format=RecallJudgment,
    )
    choices = completion.choices
    if not choices:
        msg = "Expected chat completion to include at least one choice"
        raise ValueError(msg)

    message = choices[0].message
    if message is None or message.parsed is None:
        msg = "Expected chat completion choice to include a parsed message"
        raise ValueError(msg)

    judgment = message.parsed
    return Score(value=judgment.score, rationale=judgment.comment)


def conciseness_scorer(ctx: ScorerContext) -> float:
    # Penalize based on character count
    groundtruth_facts = ctx.input_record["facts"]
    predicted_facts = ctx.output.facts

    num_groundtruth_chars = sum(len(fact) for fact in groundtruth_facts)
    num_predicted_chars = sum(len(fact) for fact in predicted_facts)

    if num_predicted_chars == 0:
        return 0.0

    conciseness = min(1.0, num_groundtruth_chars / num_predicted_chars)
    return conciseness


async def main() -> None:
    run = await client.evaluation.run(
        project=Project(name="SDK Examples"),
        evaluation=Evaluation(name="Fact Extraction"),
        system=System(name="mistral-small", params={"model": "mistral-small-latest"}),
        tags=["model:mistral-small"],
        task=task,
        evaluators=[
            Evaluator(name="conciseness", scorer=conciseness_scorer),
            Evaluator(
                name="recall",
                scorer=recall_scorer,
                num_scores=3,
            ),
        ],
        dataset=dataset,
        num_generations=1,
    )

    run.show(level="scores")
    # Expected output: See examples/fact_extraction/expected_output.txt


if __name__ == "__main__":
    asyncio.run(main())
