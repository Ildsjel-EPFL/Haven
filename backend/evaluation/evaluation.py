import pandas as pd
from typing import Dict

from langchain_core.messages import HumanMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableConfig
from pydantic import BaseModel, Field

from utils.llm.llm_config import llm
from utils.llm.llm_state import ChatbotState
from utils.llm.llm_prompts import (
    situation_evaluation_prompt,
    turn_intent_prompt,
    condition_evaluation_prompt,
    psychological_condition_evaluation_prompt,
)
from utils.classes import Condition, Situation, ActionApplicability, TurnIntentClassification
from data.data_loader import load_psychological_conditions_criteria
from utils.llm.llm_helper import (
    violence_criteria_concatenation,
    condition_criteria_concatenation,
    format_conversation,
)

PSY_ACTION_FIELDS = {
    "Police": "police",
    "Préparer un sac": "pack_your_things",
    "Quitter le domicile": "leave_home",
    "Rassembler les documents": "gather_docs",
    "Préserver les preuves": "preserve_evidence",
    "Constat médical": "medical_report",
    "Consultation et groupe de parole": "counselling_support_group",
    "Personne de confiance": "trusted_person",
    "Voisin": "neighbour",
    "142": "lavi",
    "Soutien fin-jus-psy": "fin_legal_psy_support",
    "Protéger avoirs": "assets_protection",
    "Humiliations et dévalorisations": "humiliation_recognition",
    "Doute": "doubt_recognition",
    "Responsable des comportements": "responsibility_recognition",
    "Isolement": "isolation_support",
    "Contrôle quotidien": "daily_control_recognition",
    "Vie privée": "digital_privacy_protection",
    "Intimidation": "intimidation_threats_handling",
    "Menace enfant": "children_threats_handling",
    "Harcèlement": "harassment_handling",
    "Menace suicide": "self_harm_threats_handling",
    "Menace info perso": "private_informations_revelation_threats_handling",
    "Empêchement de travailler": "prevent_work",
}

MAX_CLARIFICATION_ATTEMPTS = 2

def classify_turn_intent_node(state: ChatbotState) -> Dict[str, any]:
    """
    Classifies the intent of the latest user message in the conversation.
    
    Returns a dictionary with the intent and, if applicable, the resource question.
    
    :param state: The current state of the chatbot.
    :type state: ChatbotState
    :return: A dictionary with the intent and, if applicable, the resource question.
    :rtype: Dict[str, any]
    """
    messages = state["messages"]
    latest_user_index = next((index for index in range(len(messages) - 1, -1, -1) if isinstance(messages[index], HumanMessage)), None)
    if latest_user_index is None:
        raise ValueError("Cannot classify a conversation without a user message.")

    latest_user_message = messages[latest_user_index].content
    recent_context = format_conversation(messages[max(0, latest_user_index - 6):latest_user_index])
    prompt = ChatPromptTemplate.from_template(turn_intent_prompt)
    classifier = llm.with_structured_output(TurnIntentClassification)
    intent = (prompt | classifier).invoke({
            "recent_context": recent_context,
            "latest_user_message": latest_user_message})
    update = {"turn_intent": intent.intent}
    if intent.intent in ("resource_question", "both"):
        update["resource_question"] = (intent.resource_question or latest_user_message)
        update["resource_context"] = recent_context
    return update


def classify_situation_node(state: ChatbotState, config: RunnableConfig) -> Dict[str, any]:
    """
    Classifies the complete conversation, including answers to follow-up questions.

    Returns a dictionary with the classified situation, whether clarification is needed,
    the reason for clarification, and the number of clarification attempts.

    :param state: The current state of the chatbot.
    :type state: ChatbotState
    :param config: The configuration for the runnable.
    :type config: RunnableConfig
    :return: A dictionary with the classified situation, whether clarification is needed,
             the reason for clarification, and the number of clarification attempts.
    :rtype: Dict[str, any]
    """
    # print(f"Classify situation node invoked. Current state: {state}")
    prompt = ChatPromptTemplate.from_template(situation_evaluation_prompt)
    evaluator_llm = llm.with_structured_output(Situation)
    situation = (prompt | evaluator_llm).invoke(
        {
            "messages": format_conversation(state["messages"]),
            "previous_evaluation": state.get("situation"),
            "pending_questions": state.get("pending_questions", []),
            "violence_criteria": violence_criteria_concatenation(),
        }
    )
    thread_id = config["configurable"]["thread_id"]
    clarification_attempts = state.get("clarification_attempts", 0)
    # print(f"Thread ID: {thread_id}: Situation classified: {situation}")
    return {
        "situation": situation,
        "needs_clarification": situation.needs_clarification,
        "clarification_reason": situation.clarification_reason,
        "clarification_attempts": clarification_attempts,
    }

def evaluate_conditions_for_violence(
    violence: str,
    state: ChatbotState,
    thread_id: str,
) -> Condition:
    """
    Evaluates all applicable actions for one violence type.
    """
    if violence == "PSY":
        return evaluate_psychological_conditions(state, thread_id)

    prompt = ChatPromptTemplate.from_template(condition_evaluation_prompt)
    evaluator_llm = llm.with_structured_output(Condition)
    # print(f"Thread ID: {thread_id}: Evaluating conditions for violence type: {violence}")
    
    # start = perf_counter()
    criteria = condition_criteria_concatenation(violence)
    # print("criteria:", perf_counter() - start)
    
    # start = perf_counter()
    response = (prompt | evaluator_llm).invoke({
        "messages": format_conversation(state["messages"]),
        "criteria": criteria,
    })
    # print("LLM:", perf_counter() - start)
    # criteria = condition_criteria_concatenation(violence)
    # print("Messages: ", state["messages"])
    # response = (prompt | evaluator_llm).invoke(
    #     {"messages": state["messages"],
    #                 "criteria": criteria,
    #             }
    #         )
    # print(f"Thread ID: {thread_id}: Conditions evaluated for violence type '{violence}': {response}")
    return response


def evaluate_psychological_conditions(state: ChatbotState, thread_id: str) -> Condition:
    """
    Evaluates all applicable psychological actions for the situation.
    
    :param state: The current state of the chatbot.
    :type state: ChatbotState
    :param thread_id: The unique identifier for the current conversation thread.
    :type thread_id: str
    :return: The evaluated condition.
    :rtype: Condition
    """
    criteria = load_psychological_conditions_criteria()
    if "PSY" not in criteria.index:
        raise ValueError("Psychological action criteria do not contain a PSY row.")

    action_criteria = criteria.loc["PSY"]
    if not isinstance(action_criteria, pd.Series):
        raise ValueError("Psychological action criteria must contain exactly one PSY row.")
    
    if len(criteria.columns) != len(PSY_ACTION_FIELDS) or set(criteria.columns) != set(PSY_ACTION_FIELDS):
        raise ValueError("Psychological action columns do not match the Condition field mapping.")
    
    mapped_fields = tuple(PSY_ACTION_FIELDS.values())
    
    if len(set(mapped_fields)) != len(mapped_fields) or set(mapped_fields) != set(Condition.model_fields):
        raise ValueError("Psychological action mapping does not cover Condition fields.")

    prompt = ChatPromptTemplate.from_template(psychological_condition_evaluation_prompt)
    evaluator_llm = llm.with_structured_output(ActionApplicability)
    pipeline = prompt | evaluator_llm
    values = {field: False for field in PSY_ACTION_FIELDS.values()}
    messages = format_conversation(state["messages"])

    # print(f"Thread ID: {thread_id}: Evaluating PSY actions individually.")
    for action, criterion in action_criteria.items():
        if pd.isna(criterion):
            continue
        if not isinstance(criterion, str):
            raise TypeError(f"PSY criterion for action '{action}' must be text.")

        criterion = criterion.strip()
        if not criterion or criterion == "Ne peut pas arriver dans ce cas.":
            continue

        # started = perf_counter()
        result = pipeline.invoke(
            {
                "messages": messages,
                "action": action,
                "criterion": criterion,
            }
        )
        # elapsed = perf_counter() - started
        values[PSY_ACTION_FIELDS[action]] = result.applies
        # print(
        #     f"Thread ID: {thread_id}: PSY action '{action}' evaluated "
        #     f"in {elapsed:.2f}s: {result.applies}"
        # )

    return Condition(**values)

def evaluate_conditions_node(state: ChatbotState, config: RunnableConfig) -> Dict[str, any]:
    """
    Evaluates all applicable actions for the situation, based on the violence types present.

    :param state: The current state of the chatbot.
    :type state: ChatbotState
    :param config: The configuration for the runnable.
    :type config: RunnableConfig
    :return: A dictionary with the evaluated conditions for each violence type.
    :rtype: Dict[str, any]
    """
    print(f"Evaluate conditions node invoked. Situation violence types: {state['situation'].violence_types}")
    thread_id = config["configurable"]["thread_id"]
    conditions = {}
    for violence in state["situation"].violence_types:
        conditions[violence] = evaluate_conditions_for_violence(
            violence,
            state,
            thread_id,
        )
    print(f"Thread ID: {thread_id}: Conditions evaluated for violence types: {list(conditions.keys())}")
    return {"conditions": conditions}
