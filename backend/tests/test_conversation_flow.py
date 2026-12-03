import unittest
from types import SimpleNamespace
from unittest.mock import patch

from langchain_core.messages import AIMessage, HumanMessage
import pandas as pd

from data import data_loader
from evaluation import evaluation as evaluation_nodes
from response import response as response_nodes
from utils.classes import Condition, Situation
from utils.graph import build_graph, route_after_classification
from utils.llm.llm_prompts import (
    clarification_response_prompt,
    initial_guidance_response_prompt,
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
        self.assertTrue(read_csv.call_args_list[0].args[0].endswith("Conditions Actions.tsv"))
        self.assertTrue(
            read_csv.call_args_list[1].args[0].endswith("Conditions Actions(1).tsv")
        )
        for call in read_csv.call_args_list:
            self.assertEqual(call.kwargs["sep"], "\t")
            self.assertEqual(call.kwargs["encoding"], "utf-8-sig")
            self.assertEqual(call.kwargs["index_col"], 0)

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
            "clarification",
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

    def test_session_question_counts_are_isolated_and_advice_follows_limit(self):
        captured = []

        def classify(_state, config):
            del config
            situation = Situation(
                physical_violence=True,
                children_involved=None,
                needs_clarification=True,
                clarification_reason="The presence of children is unknown.",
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
        self.assertIsNone(session_a["situation"].children_involved)
        self.assertEqual(
            session_a["response"],
            "Here are options; some details remain uncertain.",
        )
        self.assertEqual(captured[-1][0], violence_response_prompt)
        self.assertIn("ne pose aucune question", captured[-1][0])
        final_advice_input = captured[-1][1]
        self.assertTrue(final_advice_input["suppress_clarification_question"])


if __name__ == "__main__":
    unittest.main()
