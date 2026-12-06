from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer

from evaluation.evaluation import (
    MAX_CLARIFICATION_ATTEMPTS,
    classify_situation_node,
    classify_turn_intent_node,
)
from response.response import (
    clarification_response_node,
    conflict_response_node,
    evaluate_conditions_and_answers_node,
    general_response_node,
    resource_response_node,
    violence_response_node,
)
from utils.llm.llm_state import ChatbotState
from utils.classes import Condition, Situation


def route_after_intent(state: ChatbotState) -> str:
    """
    Determines the next node in the workflow based on the intent of the latest user message.
    
    Args:
        state (ChatbotState): The current state of the chatbot.

    Returns:
        str: The name of the next node in the workflow.
    """
    if state.get("turn_intent") == "resource_question":
        return "resource"
    return "classify_situation"


def route_after_classification(state: ChatbotState) -> str:
    """
    Determines the next node in the workflow based on the classified situation.

    Args:
        state (ChatbotState): The current state of the chatbot.
    Returns:
        str: The name of the next node in the workflow.
    """
    situation = state["situation"]

    if situation.violence_types:
        return "conditions"
    if situation.conflict is True:
        if situation.needs_clarification:
            attempts = state.get("clarification_attempts", 0)
            if attempts < MAX_CLARIFICATION_ATTEMPTS:
                return "clarification"
        return "conflict"
    return "general"


def route_after_situation_response(state: ChatbotState) -> str:
    """
    Determines the next node in the workflow after responding to the situation.
    
    Args:
        state (ChatbotState): The current state of the chatbot.

    Returns:
        str: The name of the next node in the workflow.
    """
    if state.get("turn_intent") == "both":
        return "resource"
    return "end"


def build_graph() -> CompiledStateGraph:
    """
    Builds and compiles the state graph for the chatbot workflow.

    Returns:
        CompiledStateGraph: The compiled state graph representing the chatbot workflow.
    """
    workflow = StateGraph(ChatbotState)

    workflow.add_node("classify_turn_intent", classify_turn_intent_node)
    workflow.add_node("classify_situation", classify_situation_node)
    workflow.add_node("evaluate_conditions", evaluate_conditions_and_answers_node)
    workflow.add_node("violence_response", violence_response_node)
    workflow.add_node("conflict_response", conflict_response_node)
    workflow.add_node("clarification_response", clarification_response_node)
    workflow.add_node("general_response", general_response_node)
    workflow.add_node("resource_response", resource_response_node)

    workflow.add_edge(START, "classify_turn_intent")
    workflow.add_conditional_edges(
        "classify_turn_intent",
        route_after_intent,
        {
            "resource": "resource_response",
            "classify_situation": "classify_situation",
        },
    )
    workflow.add_conditional_edges(
        "classify_situation",
        route_after_classification,
        {
            "clarification": "clarification_response",
            "conflict": "conflict_response",
            "conditions": "evaluate_conditions",
            "general": "general_response",
        },
    )
    workflow.add_edge("evaluate_conditions", "violence_response")
    for response_node in (
        "violence_response",
        "conflict_response",
        "clarification_response",
        "general_response",
    ):
        workflow.add_conditional_edges(
            response_node,
            route_after_situation_response,
            {"resource": "resource_response", "end": END},
        )
    workflow.add_edge("resource_response", END)

    allowed_types = (
        Condition,
        Situation,
        f"{Condition.__module__}.{Condition.__qualname__}",
        f"{Situation.__module__}.{Situation.__qualname__}",
    )
    serde = JsonPlusSerializer(allowed_msgpack_modules=allowed_types)

    # A checkpointer is required for the `interrupt` feature to save state
    memory = MemorySaver(serde=serde)

    return workflow.compile(checkpointer=memory)


graph: CompiledStateGraph = build_graph()
