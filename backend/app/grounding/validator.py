import re

from app.retrieval.types import GroundedAnswer, SourcePassage

INSUFFICIENT_EVIDENCE = "The corpus does not contain enough evidence to answer this question."
POLICY_REFUSAL = "I can research SEC filings, but I cannot provide trading recommendations or stock picks."
GREETING_RESPONSE = "Hi! I can help you research the document corpus. What would you like to know?"
THANKS_RESPONSE = "You're welcome! Ask me another question whenever you're ready."
CAPABILITIES_RESPONSE = (
    "I can answer questions about the document corpus, compare disclosures, and cite the passages "
    "that support each answer. What would you like to research?"
)

CONTROLLED_UNCITED_RESPONSES = {
    INSUFFICIENT_EVIDENCE,
    POLICY_REFUSAL,
    GREETING_RESPONSE,
    THANKS_RESPONSE,
    CAPABILITIES_RESPONSE,
}


class GroundingError(ValueError):
    pass


def validate_grounded_answer(answer: GroundedAnswer, retrieved: list[SourcePassage]) -> None:
    retrieved_ids = {passage.chunk_id for passage in retrieved}
    citation_ids = {citation.chunk_id for citation in answer.citations}
    cited_passage_ids = {passage.chunk_id for passage in answer.cited_passages}
    if not answer.citations:
        if answer.answer.strip() not in CONTROLLED_UNCITED_RESPONSES:
            raise GroundingError("An answer without citations must be an exact controlled response")
        return
    if not citation_ids <= retrieved_ids:
        raise GroundingError("The answer cited a passage that was not retrieved")
    if cited_passage_ids != citation_ids:
        raise GroundingError("Cited passage metadata does not match citations")
    retrieved_by_id = {passage.chunk_id: passage for passage in retrieved}
    if any(passage != retrieved_by_id[passage.chunk_id] for passage in answer.cited_passages):
        raise GroundingError("Cited passage metadata differs from the retrieved source")
    if not all(f"[{index}]" in answer.answer for index in range(1, len(answer.citations) + 1)):
        raise GroundingError("Every citation must have an inline marker in the answer")
    normalized = re.sub(r"([.!?])\s*(\[\d+\])", r" \2\1", answer.answer)
    claims = [part.strip() for part in re.split(r"(?<=[.!?])\s+|\n+", normalized) if part.strip()]
    if any(not re.search(r"\[\d+\]", claim) for claim in claims):
        raise GroundingError("Every answer sentence must include a citation marker")
