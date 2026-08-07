import json

from pydantic_ai import Agent
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.providers.google import GoogleProvider

from app.config import settings
from app.grounding.validator import INSUFFICIENT_EVIDENCE
from app.retrieval.types import GroundedAnswer, SourcePassage

INSTRUCTIONS = f"""You are Document Copilot, an internal SEC-filing research assistant.
Use only the supplied source passages. Never use general knowledge, news, or unstated inference.
Never recommend a trade, security, or investment action. For unsupported or causal questions return
exactly '{INSUFFICIENT_EVIDENCE}' with empty citations and cited_passages.
For supported answers, put [1], [2], etc. immediately after every factual claim. Each citation chunk_id
must be from the supplied passages. Return cited_passages for exactly the chunks cited.
"""


async def generate_answer(
    question: str, passages: list[SourcePassage], history: list[tuple[str, str]]
) -> GroundedAnswer:
    model = GoogleModel(
        settings.gemini_chat_model,
        provider=GoogleProvider(api_key=settings.gemini_api_key),
    )
    agent = Agent(
        model,
        output_type=GroundedAnswer,
        instructions=INSTRUCTIONS,
    )
    context = {
        "conversation": [{"role": role, "content": content} for role, content in history],
        "question": question,
        "source_passages": [passage.model_dump(mode="json") for passage in passages],
    }
    async with agent:
        result = await agent.run(json.dumps(context))
    return result.output
