import asyncio
import json
import uuid

from app.api.chat import _answer_events
from app.retrieval.types import GroundedAnswer


def test_answer_events_stream_text_in_multiple_deltas() -> None:
    content = (
        "Revenue increased year over year while operating costs remained stable. "
        "The cited filing provides the supporting details."
    )
    answer = GroundedAnswer(answer=content, citations=[], cited_passages=[])

    async def collect_events() -> list[dict[str, object]]:
        return [
            json.loads(event)
            async for event in _answer_events(uuid.uuid4(), answer)
        ]

    events = asyncio.run(collect_events())
    deltas = [
        event["delta"] for event in events if event["type"] == "text-delta"
    ]

    assert len(deltas) > 1
    assert "".join(deltas) == content
    assert events[-1] == {"type": "done"}
