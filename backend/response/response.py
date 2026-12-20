import logging
import os
import re
from langchain_core.messages import AIMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableConfig
from typing import Dict, List

from evaluation.evaluation import (
    MAX_CLARIFICATION_ATTEMPTS,
    evaluate_conditions_for_violence,
)
from utils.classes import Situation
from utils.llm.llm_config import llm
from utils.llm.llm_helper import condition_answer_concatenation, format_conversation
from utils.llm.llm_prompts import (
    clarification_response_prompt,
    combined_response_prompt,
    combined_response_revision_prompt,
    conflict_response_prompt,
    general_response_prompt,
    initial_guidance_response_prompt,
    resource_response_prompt,
    violence_response_prompt,
    police_no_residential_permit_response_prompt_addon
)
from utils.llm.llm_state import ChatbotState
from data.data_loader import load_approved_response_information

MAX_RESPONSE_SENTENCES = 4
MAX_RESPONSE_WORDS = 200
logger = logging.getLogger(__name__)


def _response_within_limits(content: str) -> bool:
    if not content.strip():
        return False

    words = re.findall(r"\b[\w]+(?:[’'-][\w]+)*\b", content, flags=re.UNICODE)
    sentence_parts = re.split(
        r"[.!?…؟。！？]+(?:[\"'’”»)\]]*)?(?=\s|$)",
        content.strip(),
    )
    sentences = sum(bool(part.strip()) for part in sentence_parts)
    return (
        len(words) <= MAX_RESPONSE_WORDS
        and sentences <= MAX_RESPONSE_SENTENCES
    )


def _response_update(content: str, questions: List[str], state: ChatbotState) -> Dict[str, object]:
    """
    Updates the chatbot state with the generated response and related information.

    Args:
        content (str): The generated response content.
        questions (List[str]): The list of pending questions.
        state (ChatbotState): The current state of the chatbot.
    
    Returns:
        Dict[str, object]: A dictionary containing the updated response and related information.
    """
    return {
        "response": content,
        "messages": (
            []
            if state.get("turn_intent") == "both"
            else [AIMessage(content=content)]
        ),
        "pending_questions": questions,
    }


def _unknown_topics(situation: Situation) -> List[str]:
    """
    Identifies unknown topics based on the current situation.

    Args:
        situation (Situation): The current situation.

    Returns:
        List[str]: A list of unknown topics.
    """
    topics = []
    if situation.children_involved is None:
        topics.append("children involved")
    return topics

def _suppress_clarification_question(state: ChatbotState) -> bool:
    """
    Determines whether to suppress the clarification question based on the current state of the chatbot.

    Args:
        state (ChatbotState): The current state of the chatbot.
    
    Returns:
        bool: True if the clarification question should be suppressed, False otherwise.
    """
    return state.get("initial_guidance_sent", False) or (
        state.get("needs_clarification", False)
        and state.get("clarification_attempts", 0) >= MAX_CLARIFICATION_ATTEMPTS
    )

def clarification_response_node(state: ChatbotState) -> Dict[str, object]:
    """
    Generates a response for the clarification node based on the current state of the chatbot.

    Args:
        state (ChatbotState): The current state of the chatbot.

    Returns:
        Dict[str, object]: A dictionary containing the generated response and related information.
    """
    initial_guidance = not state.get("initial_guidance_sent", False)
    prompt_template = initial_guidance_response_prompt if initial_guidance else clarification_response_prompt

    prompt = ChatPromptTemplate.from_template(prompt_template)
    response = (prompt | llm).invoke(
        {
            "messages": format_conversation(state["messages"]),
            "reason": state.get("clarification_reason", ""),
            "language": state["language"],
        }
    )
    update = _response_update(response.content, ["clarification"], state)
    update["initial_guidance_sent"] = True
    if not initial_guidance:
        update["clarification_attempts"] = (
            state.get("clarification_attempts", 0) + 1
        )
    return update



def conflict_response_node(state: ChatbotState) -> Dict[str, object]:
    """
    Generates a response for the conflict node based on the current state of the chatbot.

    Args:
        state (ChatbotState): The current state of the chatbot.

    Returns:
        Dict[str, object]: A dictionary containing the generated response and related information.
    """
    suppress_question = _suppress_clarification_question(state)
    prompt = ChatPromptTemplate.from_template(conflict_response_prompt)
    response = (prompt | llm).invoke(
        {
            "messages": format_conversation(state["messages"]),
            "language": state["language"],
            "suppress_clarification_question": suppress_question,
        }
    )
    return _response_update(response.content, [], state)

def general_response_node(state: ChatbotState) -> Dict[str, object]:
    """
    Generates a response for the general node based on the current state of the chatbot.

    Args:
        state (ChatbotState): The current state of the chatbot.

    Returns:
        Dict[str, object]: A dictionary containing the generated response and related information.
    """
    prompt = ChatPromptTemplate.from_template(general_response_prompt)
    response = (prompt | llm).invoke(
        {
            "messages": format_conversation(state["messages"]),
            "language": state["language"],
            "uncertainty": state.get("clarification_reason") or "aucune",
            "assessment_uncertain": state.get("needs_clarification", False),
        }
    )
    return _response_update(response.content, [], state)



def evaluate_conditions_and_answers_node(state: ChatbotState, config: RunnableConfig) -> Dict[str, object]:
    """
    Evaluates the conditions and answers for each violence type in the current situation.

    Args:
        state (ChatbotState): The current state of the chatbot.
        config (RunnableConfig): The configuration for the runnable.

    Returns:
        Dict[str, object]: A dictionary containing the evaluated conditions and answers.
    """
    thread_id = config["configurable"]["thread_id"]
    situation: Situation = state["situation"]
    conditions = {}
    answers = {}

    for violence in situation.violence_types:
        condition = evaluate_conditions_for_violence(violence, state, thread_id)
        conditions[violence] = condition
        answers[violence] = condition_answer_concatenation(violence, condition)
    return {"conditions": conditions, "answers": answers}

def violence_response_node(state: ChatbotState) -> Dict[str, object]:
    """
    Generates a response for the violence node based on the current state of the chatbot.
    
    Args:
        state (ChatbotState): The current state of the chatbot.

    Returns:
        Dict[str, object]: A dictionary containing the generated response and related information.
    """
    answers = "\n\n".join(state.get("answers", {}).values())
    situation = state["situation"]

    # Check if any of the conditions require police involvement
    police_required = any(condition.police is True for condition in state.get("conditions", {}).values())
    # If the situation involves a residential permit and police involvement is required, append the additional prompt
    if situation.residential_permit is True and police_required:
        answers = "\n\n".join(part for part in (answers, police_no_residential_permit_response_prompt_addon) if part)
    
    prompt = ChatPromptTemplate.from_template(violence_response_prompt)
    response = (prompt | llm).invoke(
        {
            "messages": format_conversation(state["messages"]),
            "answers": answers,
            "unknown_topics": _unknown_topics(state["situation"]),
            "uncertainty": state.get("clarification_reason") or "aucune",
            "suppress_clarification_question": True,
            "language": state["language"],
        }
    )
    return _response_update(response.content, [], state)

def resource_response_node(state: ChatbotState) -> Dict[str, object]:
    """
    Generates a response for the resource node based on the current state of the chatbot.
    
    Args:
        state (ChatbotState): The current state of the chatbot.

    Returns:
        Dict[str, AIMessage]: A dictionary containing the generated response and related information.
    """
    if state.get("turn_intent") == "both":
        inputs = {
            "messages": format_conversation(state["messages"]),
            "situation_response": state.get("response", ""),
            "safety_information": "\n\n".join(state.get("answers", {}).values()),
            "question": state["resource_question"],
            "approved_information": load_approved_response_information(),
            "language": state["language"],
        }
        prompt = ChatPromptTemplate.from_template(combined_response_prompt)
        content = (prompt | llm).invoke(inputs).content.strip()

        if not _response_within_limits(content):
            revision_prompt = ChatPromptTemplate.from_template(
                combined_response_revision_prompt
            )
            revision_inputs = {
                **inputs,
                "draft_response": content,
            }
            content = (revision_prompt | llm).invoke(revision_inputs).content.strip()

        if not _response_within_limits(content):
            error_message = (
                "The combined response exceeds the limit of "
                f"{MAX_RESPONSE_SENTENCES} sentences and {MAX_RESPONSE_WORDS} words "
                "after one revision attempt."
            )
            if os.getenv("HAVEN_ENV", "").strip().casefold() == "test":
                raise RuntimeError(error_message)
            logger.warning(
                "%s Returning the generated response despite exceeding the limits.",
                error_message,
            )
    else:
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

    return {
        "response": content,
        "messages": [AIMessage(content=content)],
    }