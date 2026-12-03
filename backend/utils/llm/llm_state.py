from typing import Annotated, Literal, NotRequired, Sequence, TypedDict
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages

from utils.classes import Condition, Situation

class ChatbotState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    language: str

    situation: NotRequired[Situation]
    needs_clarification: NotRequired[bool]
    clarification_reason: NotRequired[str | None]
    clarification_attempts: NotRequired[int]
    initial_guidance_sent: NotRequired[bool]
    pending_questions: NotRequired[list[str]]
    turn_intent: NotRequired[
        Literal["situation_update", "resource_question", "both", "other"]
    ]
    resource_question: NotRequired[str]
    resource_context: NotRequired[str]

    conditions: NotRequired[dict[str, Condition]]
    answers: NotRequired[dict[str, str]]
    response: NotRequired[str]