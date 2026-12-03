from langchain_core.messages import AIMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableConfig

from evaluation.evaluation import (
    MAX_CLARIFICATION_ATTEMPTS,
    evaluate_conditions_for_violence,
)
from utils.classes import Situation
from utils.llm.llm_config import llm
from utils.llm.llm_helper import condition_answer_concatenation, format_conversation
from utils.llm.llm_prompts import (
    clarification_response_prompt,
    conflict_response_prompt,
    general_response_prompt,
    initial_guidance_response_prompt,
    resource_response_prompt,
    violence_response_prompt,
)
from utils.llm.llm_state import ChatbotState
from data.data_loader import load_approved_response_information


def _response_update(
    content: str,
    questions: list[str],
    state: ChatbotState,
) -> dict:
    return {
        "response": content,
        "messages": (
            []
            if state.get("turn_intent") == "both"
            else [AIMessage(content=content)]
        ),
        "pending_questions": questions,
    }


def clarification_response_node(state: ChatbotState) -> dict:
    print(f"Clarification response node invoked. Needs clarification: {state.get('needs_clarification', False)}")
    initial_guidance = not state.get("initial_guidance_sent", False)
    prompt_template = (
        initial_guidance_response_prompt
        if initial_guidance
        else clarification_response_prompt
    )
    prompt = ChatPromptTemplate.from_template(prompt_template)
    response = (prompt | llm).invoke(
        {
            "messages": format_conversation(state["messages"]),
            "reason": state.get("clarification_reason", ""),
            "language": state["language"],
        }
    )
    print(f"Clarification response generated: {response.content}")
    update = _response_update(response.content, ["clarification"], state)
    update["initial_guidance_sent"] = True
    if not initial_guidance:
        update["clarification_attempts"] = (
            state.get("clarification_attempts", 0) + 1
        )
    return update


def conflict_response_node(state: ChatbotState) -> dict:
    print(f"Conflict response node invoked. Situation conflict: {state['situation'].conflict}")
    suppress_question = _suppress_clarification_question(state)
    prompt = ChatPromptTemplate.from_template(conflict_response_prompt)
    response = (prompt | llm).invoke(
        {
            "messages": format_conversation(state["messages"]),
            "language": state["language"],
            "suppress_clarification_question": suppress_question,
        }
    )
    print(f"Conflict response generated: {response.content}")
    return _response_update(response.content, [], state)


def general_response_node(state: ChatbotState) -> dict:
    prompt = ChatPromptTemplate.from_template(general_response_prompt)
    response = (prompt | llm).invoke(
        {
            "messages": format_conversation(state["messages"]),
            "language": state["language"],
            "uncertainty": state.get("clarification_reason") or "aucune",
            "assessment_uncertain": state.get("needs_clarification", False),
        }
    )
    print(f"General response generated: {response.content}")
    return _response_update(response.content, [], state)


def evaluate_conditions_and_answers_node(
    state: ChatbotState,
    config: RunnableConfig,
) -> dict:
    print(f"Evaluate conditions and answers node invoked. Situation violence types: {state['situation'].violence_types}")
    thread_id = config["configurable"]["thread_id"]
    situation: Situation = state["situation"]
    conditions = {}
    answers = {}

    for violence in situation.violence_types:
        condition = evaluate_conditions_for_violence(violence, state, thread_id)
        conditions[violence] = condition
        answers[violence] = condition_answer_concatenation(violence, condition)
    print(f"Thread ID: {thread_id}: Conditions and answers evaluated for violence types: {situation.violence_types}")
    return {"conditions": conditions, "answers": answers}


def violence_response_node(state: ChatbotState) -> dict:
    print(f"Violence response node invoked. Situation violence types: {state['situation'].violence_types}")
    prompt = ChatPromptTemplate.from_template(violence_response_prompt)
    response = (prompt | llm).invoke(
        {
            "messages": format_conversation(state["messages"]),
            "answers": "\n\n".join(state.get("answers", {}).values()),
            "unknown_topics": _unknown_topics(state["situation"]),
            "uncertainty": state.get("clarification_reason") or "aucune",
            "suppress_clarification_question": True,
            "language": state["language"],
        }
    )
    print(f"Violence response generated: {response.content}")
    return _response_update(response.content, [], state)


def resource_response_node(state: ChatbotState) -> dict:
    prompt = ChatPromptTemplate.from_template(resource_response_prompt)
    response = (prompt | llm).invoke(
        {
            "recent_context": state.get("resource_context", ""),
            "question": state["resource_question"],
            "approved_information": load_approved_response_information(),
            "language": state["language"],
        }
    )
    content = response.content.strip()
    if state.get("turn_intent") == "both" and state.get("response"):
        content = f"{state['response']}\n\n{content}"

    print(f"Resource response generated: {response.content}")
    return {
        "response": content,
        "messages": [AIMessage(content=content)],
    }


def _suppress_clarification_question(state: ChatbotState) -> bool:
    return state.get("initial_guidance_sent", False) or (
        state.get("needs_clarification", False)
        and state.get("clarification_attempts", 0) >= MAX_CLARIFICATION_ATTEMPTS
    )


def _unknown_topics(situation: Situation) -> list[str]:
    topics = []
    if situation.children_involved is None:
        topics.append("children involved")
    return topics
