import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from langchain_core.messages import AIMessage, HumanMessage
import pandas as pd

from data import data_loader
from evaluation import evaluation as evaluation_nodes
from evaluation.evaluation import TurnIntentClassification
from response import response as response_nodes
from utils.classes import Condition, Situation
from utils.graph import build_graph, route_after_classification
from utils.llm.llm_prompts import (
    combined_response_prompt,
    combined_response_revision_prompt,
    clarification_response_prompt,
    initial_guidance_response_prompt,
    resource_response_prompt,
    violence_response_prompt,
)


class FakePrompt:
    def __init__(self, template: str, captured: list[tuple[str, dict]]):
        self.template = template
        self.captured = captured

    def __or__(self, _model):
        return self

    def invoke(self, inputs: dict) -> AIMessage:
        self.captured.append((self.template, inputs))
        content = "A cautious suggestion. What happened next?"
        if inputs.get("suppress_clarification_question"):
            content = "Here are options; some details remain uncertain."
        return AIMessage(content=content)


def prompt_factory(captured: list[tuple[str, dict]]):
    def create(template: str) -> FakePrompt:
        return FakePrompt(template, captured)

    return create


class ConversationFlowTests(unittest.TestCase):
    def test_action_criteria_loaders_keep_the_sources_separate(self):
        with patch.object(data_loader.pd, "read_csv", return_value=pd.DataFrame()) as read_csv:
            data_loader.load_conditions_criteria()
            data_loader.load_psychological_conditions_criteria()

        self.assertEqual(read_csv.call_count, 2)
        for call in read_csv.call_args_list:
            self.assertTrue(call.args[0].endswith("Conditions Actions.tsv"))
            self.assertEqual(call.kwargs["sep"], "\t")
            self.assertEqual(call.kwargs["encoding"], "utf-8-sig")
            self.assertEqual(call.kwargs["index_col"], 0)

    def test_approved_response_loader_includes_all_nonempty_topics(self):
        answers = pd.DataFrame(
            {
                "police": ["Use the approved police contact.", None],
                "evidence": ["Keep relevant records.", "Use the PSY evidence guidance."],
            },
            index=["PHY", "PSY"],
        )
        with (
            patch.object(data_loader, "load_answers", return_value=answers),
            patch.object(
                data_loader,
                "condition_titles",
                ["Police contact", "Preserving evidence"],
            ),
        ):
            information = data_loader.load_approved_response_information()

        self.assertIn("Topic: Police contact", information)
        self.assertIn("Use the approved police contact.", information)
        self.assertIn("Topic: Preserving evidence", information)
        self.assertIn("Keep relevant records.", information)
        self.assertIn("Situation category: PSY", information)
        self.assertIn("Use the PSY evidence guidance.", information)
        self.assertNotIn("Topic: Unknown", information)

    def test_psychological_actions_use_only_their_own_criteria(self):
        action_names = list(evaluation_nodes.PSY_ACTION_FIELDS)
        criteria = {
            action: f"  only criterion for {action}  "
            for action in action_names
        }
        criteria["Police"] = "   "
        criteria["Préparer un sac"] = "  Ne peut pas arriver dans ce cas.  "
        criteria["Empêchement de travailler"] = None
        criteria_frame = pd.DataFrame([criteria], index=["PSY"])
        captured = []

        class FakePipeline:
            def invoke(self, inputs):
                captured.append(inputs)
                return SimpleNamespace(applies=True)

        class FakePrompt:
            def __or__(self, _model):
                return FakePipeline()

        class FakeEvaluator:
            def with_structured_output(self, schema):
                self.schema = schema
                return object()

        evaluator = FakeEvaluator()
        state = {"messages": [HumanMessage(content="A synthetic situation.")]}
        with (
            patch.object(
                evaluation_nodes.ChatPromptTemplate,
                "from_template",
                return_value=FakePrompt(),
            ),
            patch.object(evaluation_nodes, "llm", evaluator),
            patch.object(
                evaluation_nodes,
                "load_psychological_conditions_criteria",
                return_value=criteria_frame,
            ),
            patch.object(
                evaluation_nodes,
                "condition_criteria_concatenation",
                side_effect=AssertionError("The non-PSY criteria source was used."),
            ),
        ):
            condition = evaluation_nodes.evaluate_conditions_for_violence(
                "PSY", state, "test"
            )

        expected_actions = [
            action
            for action in action_names
            if action not in (
                "Police",
                "Préparer un sac",
                "Empêchement de travailler",
            )
        ]
        self.assertEqual(evaluator.schema, evaluation_nodes.ActionApplicability)
        self.assertEqual(len(captured), len(expected_actions))
        for inputs, action in zip(captured, expected_actions):
            self.assertEqual(set(inputs), {"messages", "action", "criterion"})
            self.assertEqual(inputs["action"], action)
            self.assertEqual(inputs["criterion"], f"only criterion for {action}")

        self.assertFalse(condition.police)
        self.assertFalse(condition.pack_your_things)
        self.assertTrue(condition.leave_home)
        self.assertTrue(condition.trusted_person)
        self.assertTrue(condition.neighbour)
        self.assertFalse(condition.prevent_work)
        self.assertEqual(
            condition.mask,
            [False, False] + [True] * 21 + [False],
        )

    def test_non_psychological_evaluation_keeps_the_single_call_path(self):
        captured = []
        expected_condition = Condition(police=True)

        class FakePipeline:
            def invoke(self, inputs):
                captured.append(inputs)
                return expected_condition

        class FakePrompt:
            def __or__(self, _model):
                return FakePipeline()

        class FakeEvaluator:
            def with_structured_output(self, schema):
                self.schema = schema
                return object()

        evaluator = FakeEvaluator()
        with (
            patch.object(
                evaluation_nodes.ChatPromptTemplate,
                "from_template",
                return_value=FakePrompt(),
            ),
            patch.object(evaluation_nodes, "llm", evaluator),
            patch.object(
                evaluation_nodes,
                "condition_criteria_concatenation",
                return_value="all PHY criteria",
            ),
            patch.object(
                evaluation_nodes,
                "load_psychological_conditions_criteria",
                side_effect=AssertionError("The PSY criteria source was used."),
            ),
        ):
            result = evaluation_nodes.evaluate_conditions_for_violence(
                "PHY",
                {"messages": [HumanMessage(content="A synthetic situation.")]},
                "test",
            )

        self.assertIs(result, expected_condition)
        self.assertEqual(evaluator.schema, Condition)
        self.assertEqual(len(captured), 1)
        self.assertEqual(captured[0]["criteria"], "all PHY criteria")

    def test_classification_preserves_the_followup_count_and_uncertainty(self):
        situation = Situation(
            physical_violence=True,
            children_involved=None,
            needs_clarification=True,
            clarification_reason="The presence of children is unknown.",
        )

        class FakePipeline:
            def invoke(self, _inputs):
                return situation

        class FakePrompt:
            def __or__(self, _model):
                return FakePipeline()

        class FakeEvaluator:
            def with_structured_output(self, _schema):
                return object()

        state = {
            "messages": [HumanMessage(content="I need help.")],
            "clarification_attempts": 2,
        }
        with (
            patch.object(
                evaluation_nodes.ChatPromptTemplate,
                "from_template",
                return_value=FakePrompt(),
            ),
            patch.object(evaluation_nodes, "llm", FakeEvaluator()),
            patch.object(
                evaluation_nodes,
                "violence_criteria_concatenation",
                return_value="",
            ),
        ):
            update = evaluation_nodes.classify_situation_node(
                state,
                {"configurable": {"thread_id": "test"}},
            )

        self.assertEqual(update["clarification_attempts"], 2)
        self.assertTrue(update["situation"].needs_clarification)
        self.assertIsNone(update["situation"].children_involved)

    def test_turn_intent_uses_latest_user_message_and_recent_context(self):
        captured = []
        state = {
            "messages": [
                HumanMessage(content="My partner controls my phone."),
                AIMessage(content="You could contact the LAVI service."),
                HumanMessage(content="How do I do that?"),
            ],
            "language": "English",
        }

        class FakePipeline:
            def invoke(self, inputs):
                captured.append(inputs)
                return TurnIntentClassification(
                    intent="resource_question",
                    resource_question="How can I contact the LAVI service?",
                )

        class FakeIntentPrompt:
            def __or__(self, _model):
                return FakePipeline()

        class FakeEvaluator:
            def with_structured_output(self, schema):
                self.schema = schema
                return object()

        evaluator = FakeEvaluator()
        with (
            patch.object(
                evaluation_nodes.ChatPromptTemplate,
                "from_template",
                return_value=FakeIntentPrompt(),
            ),
            patch.object(evaluation_nodes, "llm", evaluator),
        ):
            update = evaluation_nodes.classify_turn_intent_node(state)

        self.assertEqual(evaluator.schema, TurnIntentClassification)
        self.assertEqual(update["turn_intent"], "resource_question")
        self.assertEqual(
            update["resource_question"],
            "How can I contact the LAVI service?",
        )
        self.assertEqual(captured[0]["latest_user_message"], "How do I do that?")
        self.assertIn("You could contact the LAVI service.", captured[0]["recent_context"])
        self.assertNotIn("How do I do that?", captured[0]["recent_context"])

    def test_initial_clarification_includes_guidance_without_counting_a_round(self):
        captured = []
        state = {
            "messages": [HumanMessage(content="I am unsure what is happening.")],
            "language": "English",
            "clarification_reason": "The situation is unclear.",
            "clarification_attempts": 0,
        }

        with patch.object(
            response_nodes.ChatPromptTemplate,
            "from_template",
            side_effect=prompt_factory(captured),
        ):
            update = response_nodes.clarification_response_node(state)

        self.assertEqual(captured[0][0], initial_guidance_response_prompt)
        self.assertIn("Donne d'abord", captured[0][0])
        self.assertIn("Pose ensuite exactement une question", captured[0][0])
        self.assertEqual(update["response"], "A cautious suggestion. What happened next?")
        self.assertTrue(update["initial_guidance_sent"])
        self.assertEqual(update.get("clarification_attempts", 0), 0)

    def test_followups_count_when_sent_and_stop_after_two_rounds(self):
        captured = []
        state = {
            "messages": [HumanMessage(content="I am unsure what is happening.")],
            "language": "English",
            "initial_guidance_sent": True,
            "clarification_reason": "One detail remains unclear.",
            "clarification_attempts": 0,
        }

        with patch.object(
            response_nodes.ChatPromptTemplate,
            "from_template",
            side_effect=prompt_factory(captured),
        ):
            for expected_attempts in (1, 2):
                update = response_nodes.clarification_response_node(state)
                self.assertEqual(captured[-1][0], clarification_response_prompt)
                self.assertIn("Ne répète pas les questions", captured[-1][0])
                self.assertEqual(update["clarification_attempts"], expected_attempts)
                state.update(update)

        situation = Situation(
            physical_violence=True,
            children_involved=None,
            needs_clarification=True,
            clarification_reason="The presence of children is unknown.",
        )
        self.assertEqual(
            route_after_classification(
                {
                    "situation": situation,
                    "clarification_attempts": 1,
                    "initial_guidance_sent": True,
                }
            ),
            "conditions",
        )
        self.assertEqual(
            route_after_classification(
                {
                    "situation": situation,
                    "clarification_attempts": 2,
                    "initial_guidance_sent": True,
                }
            ),
            "conditions",
        )
        self.assertIsNone(situation.children_involved)
        self.assertTrue(situation.needs_clarification)

    def test_resolved_clarification_routes_to_advice_without_more_questions(self):
        situation = Situation(
            physical_violence=True,
            children_involved=None,
            needs_clarification=False,
        )

        self.assertEqual(
            route_after_classification(
                {
                    "situation": situation,
                    "clarification_attempts": 0,
                    "initial_guidance_sent": True,
                }
            ),
            "conditions",
        )
        captured = []
        with patch.object(
            response_nodes.ChatPromptTemplate,
            "from_template",
            side_effect=prompt_factory(captured),
        ):
            update = response_nodes.violence_response_node(
                {
                    "messages": [HumanMessage(content="That detail is clear now.")],
                    "language": "English",
                    "situation": situation,
                    "initial_guidance_sent": True,
                    "clarification_attempts": 1,
                    "answers": {},
                }
            )

        self.assertTrue(captured[0][1]["suppress_clarification_question"])
        self.assertEqual(update["pending_questions"], [])

    def test_violence_takes_precedence_over_clarification_and_conflict_only_clarifies(self):
        violence = Situation(
            physical_violence=True,
            conflict=True,
            needs_clarification=True,
            clarification_reason="Children are unknown.",
        )
        self.assertEqual(
            route_after_classification(
                {
                    "situation": violence,
                    "clarification_attempts": 0,
                }
            ),
            "conditions",
        )

        conflict = Situation(
            conflict=True,
            needs_clarification=True,
            clarification_reason="It is unclear whether violence occurred.",
        )
        self.assertEqual(
            route_after_classification(
                {
                    "situation": conflict,
                    "clarification_attempts": 0,
                }
            ),
            "clarification",
        )

        conflict_resolved = Situation(conflict=True, needs_clarification=False)
        self.assertEqual(
            route_after_classification(
                {
                    "situation": conflict_resolved,
                    "clarification_attempts": 2,
                }
            ),
            "conflict",
        )

    def test_violence_response_uses_advice_without_diagnostic_questions(self):
        captured = []
        situation = Situation(
            psychological_violence=True,
            needs_clarification=True,
            clarification_reason="A detail is unknown.",
        )
        with patch.object(
            response_nodes.ChatPromptTemplate,
            "from_template",
            side_effect=prompt_factory(captured),
        ):
            update = response_nodes.violence_response_node(
                {
                    "messages": [HumanMessage(content="I am being controlled.")],
                    "language": "English",
                    "situation": situation,
                    "answers": {
                        "PSY": "## Protect your digital privacy:\nKeep your accounts secure.",
                    },
                    "needs_clarification": True,
                    "clarification_reason": situation.clarification_reason,
                }
            )

        self.assertIn("Ne donne que les conseils applicables", captured[0][0])
        self.assertIn("Ne pose aucune question diagnostique", captured[0][0])
        self.assertIn("Termine en demandant", captured[0][0])
        self.assertIn("Ajoute une question pour savoir", captured[0][0])
        self.assertIn("Protect your digital privacy", captured[0][1]["answers"])
        self.assertTrue(captured[0][1]["suppress_clarification_question"])
        self.assertEqual(update["pending_questions"], [])

    def test_session_question_counts_are_isolated_and_advice_follows_limit(self):
        captured = []

        def classify(_state, config):
            del config
            situation = Situation(
                conflict=True,
                needs_clarification=True,
                clarification_reason="It is unclear whether violence occurred.",
            )
            return {
                "situation": situation,
                "needs_clarification": True,
                "clarification_reason": situation.clarification_reason,
            }

        def evaluate_conditions(_state, config):
            del config
            return {"conditions": {}, "answers": {}}

        with (
            patch(
                "utils.graph.classify_turn_intent_node",
                return_value={"turn_intent": "situation_update"},
            ),
            patch("utils.graph.classify_situation_node", new=classify),
            patch(
                "utils.graph.evaluate_conditions_and_answers_node",
                new=evaluate_conditions,
            ),
            patch.object(
                response_nodes.ChatPromptTemplate,
                "from_template",
                side_effect=prompt_factory(captured),
            ),
        ):
            graph = build_graph()
            for session_id in ("session-a", "session-b"):
                graph.invoke(
                    {
                        "messages": [HumanMessage(content="I need help.")],
                        "language": "English",
                    },
                    config={"configurable": {"thread_id": session_id}},
                )

            for _ in range(2):
                graph.invoke(
                    {
                        "messages": [HumanMessage(content="Here is more detail.")],
                        "language": "English",
                    },
                    config={"configurable": {"thread_id": "session-a"}},
                )

            graph.invoke(
                {
                    "messages": [HumanMessage(content="I have answered twice.")],
                    "language": "English",
                },
                config={"configurable": {"thread_id": "session-a"}},
            )

            session_a = graph.get_state(
                {"configurable": {"thread_id": "session-a"}}
            ).values
            session_b = graph.get_state(
                {"configurable": {"thread_id": "session-b"}}
            ).values

        self.assertEqual(session_a["clarification_attempts"], 2)
        self.assertEqual(session_b.get("clarification_attempts", 0), 0)
        self.assertTrue(session_a["situation"].needs_clarification)
        self.assertTrue(session_a["situation"].conflict)

    def test_resource_only_followup_skips_situation_and_advice_pipeline(self):
        captured = []

        class ResourcePrompt(FakePrompt):
            def invoke(self, inputs):
                self.captured.append((self.template, inputs))
                return AIMessage(content="The approved contact is 142.")

        def create_prompt(template):
            return ResourcePrompt(template, captured)

        with (
            patch(
                "utils.graph.classify_turn_intent_node",
                return_value={
                    "turn_intent": "resource_question",
                    "resource_question": "How do I contact a LAVI center?",
                    "resource_context": "The assistant mentioned LAVI.",
                },
            ),
            patch(
                "utils.graph.classify_situation_node",
                side_effect=AssertionError("Situation evaluation should be skipped."),
            ) as classify_situation,
            patch(
                "utils.graph.evaluate_conditions_and_answers_node",
                side_effect=AssertionError("Advice evaluation should be skipped."),
            ) as evaluate_conditions,
            patch.object(
                response_nodes,
                "load_approved_response_information",
                return_value="The approved data says to call 142.",
            ),
            patch.object(
                response_nodes.ChatPromptTemplate,
                "from_template",
                side_effect=create_prompt,
            ),
        ):
            graph = build_graph()
            result = graph.invoke(
                {
                    "messages": [
                        HumanMessage(content="My partner controls my phone."),
                        AIMessage(content="Earlier safety advice: prepare a bag."),
                        HumanMessage(content="How do I contact a LAVI center?"),
                    ],
                    "language": "English",
                    "pending_questions": ["clarification"],
                },
                config={"configurable": {"thread_id": "resource-only"}},
            )

        classify_situation.assert_not_called()
        evaluate_conditions.assert_not_called()
        self.assertEqual(captured[0][0], resource_response_prompt)
        self.assertEqual(
            captured[0][1]["approved_information"],
            "The approved data says to call 142.",
        )
        self.assertEqual(result["response"], "The approved contact is 142.")
        self.assertNotIn("prepare a bag", result["response"])
        self.assertEqual(result["pending_questions"], ["clarification"])
        self.assertEqual(len(result["messages"]), 4)

    def test_first_turn_question_uses_non_lavi_information_from_the_database(self):
        captured = []

        class FocusedPrompt(FakePrompt):
            def invoke(self, inputs):
                self.captured.append((self.template, inputs))
                return AIMessage(
                    content="Keep relevant records in a safe place."
                )

        def create_prompt(template):
            return FocusedPrompt(template, captured)

        with (
            patch(
                "utils.graph.classify_turn_intent_node",
                return_value={
                    "turn_intent": "resource_question",
                    "resource_question": "How can I preserve evidence?",
                    "resource_context": "",
                },
            ),
            patch(
                "utils.graph.classify_situation_node",
                side_effect=AssertionError("An information question needs no assessment."),
            ) as classify_situation,
            patch(
                "utils.graph.evaluate_conditions_and_answers_node",
                side_effect=AssertionError("An information question needs no advice evaluation."),
            ) as evaluate_conditions,
            patch.object(
                response_nodes,
                "load_approved_response_information",
                return_value="Topic: Preserving evidence\nKeep relevant records safely.",
            ),
            patch.object(
                response_nodes.ChatPromptTemplate,
                "from_template",
                side_effect=create_prompt,
            ),
        ):
            graph = build_graph()
            result = graph.invoke(
                {
                    "messages": [
                        HumanMessage(content="How can I preserve evidence?")
                    ],
                    "language": "English",
                },
                config={"configurable": {"thread_id": "first-turn-question"}},
            )

        classify_situation.assert_not_called()
        evaluate_conditions.assert_not_called()
        self.assertIn(
            "Topic: Preserving evidence",
            captured[0][1]["approved_information"],
        )
        self.assertIn("regardless of topic", captured[0][0])
        self.assertEqual(
            result["response"],
            "Keep relevant records in a safe place.",
        )

    def test_situation_update_still_runs_evaluation_and_advice_flow(self):
        captured = []
        situation = Situation(physical_violence=True)
        with (
            patch(
                "utils.graph.classify_turn_intent_node",
                return_value={"turn_intent": "situation_update"},
            ),
            patch(
                "utils.graph.classify_situation_node",
                return_value={"situation": situation},
            ) as classify_situation,
            patch(
                "utils.graph.evaluate_conditions_and_answers_node",
                return_value={"answers": {"PHY": "Approved safety advice."}},
            ) as evaluate_conditions,
            patch.object(
                response_nodes.ChatPromptTemplate,
                "from_template",
                side_effect=prompt_factory(captured),
            ),
            patch.object(
                response_nodes,
                "load_approved_response_information",
                side_effect=AssertionError("Resource data is not needed."),
            ),
        ):
            graph = build_graph()
            result = graph.invoke(
                {
                    "messages": [HumanMessage(content="My partner hit me today.")],
                    "language": "English",
                },
                config={"configurable": {"thread_id": "situation-update"}},
            )

        classify_situation.assert_called_once()
        evaluate_conditions.assert_called_once()
        self.assertIn(violence_response_prompt, [template for template, _ in captured])
        self.assertEqual(result["response"], "Here are options; some details remain uncertain.")

    def test_both_intent_preserves_safety_response_and_answers_resource_question(self):
        captured = []
        situation = Situation(physical_violence=True)

        class ContentPrompt(FakePrompt):
            def invoke(self, inputs):
                self.captured.append((self.template, inputs))
                if self.template == violence_response_prompt:
                    content = "Safety response for the new disclosure."
                else:
                    content = (
                        "Safety response for the new disclosure. "
                        "Verified contact information: call 142."
                    )
                return AIMessage(content=content)

        def create_prompt(template):
            return ContentPrompt(template, captured)

        with (
            patch(
                "utils.graph.classify_turn_intent_node",
                return_value={
                    "turn_intent": "both",
                    "resource_question": "How do I contact LAVI?",
                    "resource_context": "",
                },
            ),
            patch(
                "utils.graph.classify_situation_node",
                return_value={"situation": situation},
            ),
            patch(
                "utils.graph.evaluate_conditions_and_answers_node",
                return_value={"answers": {"PHY": "Approved safety advice."}},
            ) as evaluate_conditions,
            patch.object(
                response_nodes.ChatPromptTemplate,
                "from_template",
                side_effect=create_prompt,
            ),
            patch.object(
                response_nodes,
                "load_approved_response_information",
                return_value="Verified contact information: 142.",
            ),
        ):
            graph = build_graph()
            result = graph.invoke(
                {
                    "messages": [
                        HumanMessage(
                            content="My partner hit me today. How do I contact LAVI?"
                        )
                    ],
                    "language": "English",
                },
                config={"configurable": {"thread_id": "both-intents"}},
            )

        evaluate_conditions.assert_called_once()
        self.assertIn("Safety response for the new disclosure.", result["response"])
        self.assertIn("Verified contact information: call 142.", result["response"])
        combined_calls = [
            inputs
            for template, inputs in captured
            if template == combined_response_prompt
        ]
        self.assertEqual(len(combined_calls), 1)
        self.assertEqual(
            combined_calls[0]["situation_response"],
            "Safety response for the new disclosure.",
        )
        self.assertEqual(
            combined_calls[0]["safety_information"],
            "Approved safety advice.",
        )
        assistant_messages = [
            message for message in result["messages"] if isinstance(message, AIMessage)
        ]
        self.assertEqual(len(assistant_messages), 1)
        self.assertEqual(assistant_messages[0].content, result["response"])

    def test_combined_response_is_revised_when_it_exceeds_the_limits(self):
        captured = []
        outputs = [
            AIMessage(content=("word " * 201) + "."),
            AIMessage(content="Safety guidance. Call 142 for support."),
        ]

        class LengthPrompt(FakePrompt):
            def invoke(self, inputs):
                self.captured.append((self.template, inputs))
                return outputs.pop(0)

        state = {
            "messages": [
                HumanMessage(content="My partner hit me. How do I contact LAVI?")
            ],
            "language": "English",
            "turn_intent": "both",
            "resource_question": "How do I contact LAVI?",
            "response": "Safety guidance.",
            "answers": {"PHY": "Approved safety advice."},
        }

        with (
            patch.object(
                response_nodes,
                "load_approved_response_information",
                return_value="Call 142 for support.",
            ),
            patch.object(
                response_nodes.ChatPromptTemplate,
                "from_template",
                side_effect=lambda template: LengthPrompt(template, captured),
            ),
        ):
            result = response_nodes.resource_response_node(state)

        self.assertEqual(
            [template for template, _ in captured],
            [combined_response_prompt, combined_response_revision_prompt],
        )
        self.assertIn("Call 142 for support.", result["response"])
        self.assertEqual(
            captured[1][1]["draft_response"],
            ("word " * 201) + ".",
        )

    def test_combined_response_limit_checker_enforces_both_thresholds(self):
        self.assertFalse(response_nodes._response_within_limits(""))
        self.assertTrue(
            response_nodes._response_within_limits("word " * 200)
        )
        self.assertFalse(
            response_nodes._response_within_limits("word " * 201)
        )
        self.assertTrue(
            response_nodes._response_within_limits("One. Two. Three. Four.")
        )
        self.assertFalse(
            response_nodes._response_within_limits("One. Two. Three. Four. Five.")
        )

    def test_combined_response_fails_explicitly_if_revision_stays_over_limit(self):
        captured = []
        oversized_response = ("word " * 201) + "."

        class OversizedPrompt(FakePrompt):
            def invoke(self, inputs):
                self.captured.append((self.template, inputs))
                return AIMessage(content=oversized_response)

        state = {
            "messages": [HumanMessage(content="A situation and a question.")],
            "language": "English",
            "turn_intent": "both",
            "resource_question": "Where can I get help?",
        }

        with (
            patch.dict(os.environ, {"HAVEN_ENV": "test"}),
            patch.object(
                response_nodes,
                "load_approved_response_information",
                return_value="Approved information.",
            ),
            patch.object(
                response_nodes.ChatPromptTemplate,
                "from_template",
                side_effect=lambda template: OversizedPrompt(template, captured),
            ),
        ):
            with self.assertRaisesRegex(RuntimeError, "exceeds the limit"):
                response_nodes.resource_response_node(state)

        self.assertEqual(len(captured), 2)

    def test_combined_response_returns_over_limit_in_production(self):
        captured = []
        oversized_response = ("word " * 201) + "."

        class OversizedPrompt(FakePrompt):
            def invoke(self, inputs):
                self.captured.append((self.template, inputs))
                return AIMessage(content=oversized_response)

        state = {
            "messages": [HumanMessage(content="A situation and a question.")],
            "language": "English",
            "turn_intent": "both",
            "resource_question": "Where can I get help?",
        }

        with (
            patch.dict(os.environ, {"HAVEN_ENV": "production"}),
            patch.object(
                response_nodes,
                "load_approved_response_information",
                return_value="Approved information.",
            ),
            patch.object(
                response_nodes.ChatPromptTemplate,
                "from_template",
                side_effect=lambda template: OversizedPrompt(template, captured),
            ),
        ):
            with self.assertLogs(response_nodes.logger, level="WARNING") as logs:
                result = response_nodes.resource_response_node(state)

        self.assertEqual(result["response"], oversized_response)
        self.assertIn("exceeds the limit", logs.output[0])

    def test_empty_resource_data_is_passed_as_unknown_not_filled_in(self):
        captured = []
        state = {
            "messages": [HumanMessage(content="Where is the nearest LAVI center?")],
            "language": "English",
            "turn_intent": "resource_question",
            "resource_question": "Where is the nearest LAVI center?",
        }
        with (
            patch.object(
                response_nodes,
                "load_approved_response_information",
                return_value="",
            ),
            patch.object(
                response_nodes.ChatPromptTemplate,
                "from_template",
                side_effect=prompt_factory(captured),
            ),
        ):
            response_nodes.resource_response_node(state)

        self.assertEqual(captured[0][1]["approved_information"], "")
        self.assertIn("database does not support an", captured[0][0])
        self.assertIn(
            "must be supported by that data",
            captured[0][0],
        )
        self.assertIn(
            "generic question asking whether the user has other questions",
            captured[0][0],
        )


if __name__ == "__main__":
    unittest.main()
