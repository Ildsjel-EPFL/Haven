Implement follow-up information handling in the Haven backend.

Before editing, inspect the current worktree and read the relevant flow, prompts, state definition, data loader, and conversation-flow tests. Preserve unrelated or pre-existing changes.

Goal:
When a user asks an information-only follow-up (for example, how to contact a LAVI center), answer that question directly instead of regenerating the full violence-advice response. Continue evaluating new situation details as before, and handle messages that contain both a question and new details.

Implementation:
1. Add structured intent detection for the latest user turn. Include enough recent conversation context to interpret references such as “How do I do that?”, but distinguish:
   - situation update
   - resource/information question
   - both
   - other/unclear
   Do not classify the full conversation as though it were the latest turn.
2. Route resource-only questions to a dedicated response path; do not rerun the violence condition/advice pipeline for those turns.
3. Ground answers in approved, maintained project data. First inspect existing response/data files for LAVI contact information. Add or extend structured resource data only if needed. Do not invent phone numbers, locations, eligibility, or service details. If the answer depends on unavailable location or data, ask a concise clarifying question or state what is unknown.
4. For “both” turns, preserve the normal situation-evaluation and safety flow while also answering the information request. Do not let intent routing discard a safety-relevant disclosure.
5. Keep resource answers focused on the latest question. Avoid repeating prior advice unless requested or needed for immediate safety. Remove contradictory instructions from the violence-response prompt where directly related.
6. Preserve conversation history, session/checkpointer behavior, language handling, and existing pending-question semantics. Follow existing project patterns; keep the change narrowly scoped.

Likely integration points:
- backend/utils/graph.py: graph routing
- backend/response/response.py: response nodes
- backend/utils/llm/llm_state.py: typed state
- backend/utils/llm/llm_prompts.py: response instructions
- backend/data/data_loader.py and backend/data/: approved resource data
- backend/tests/test_conversation_flow.py: focused regression tests

Tests:
- A resource-only LAVI question gets a direct, grounded answer and does not repeat the prior violence advice.
- A new situation disclosure still follows the existing evaluation/advice route.
- A message containing both a resource question and new situation details handles both.
- Missing resource/location data does not produce invented details.
Use mocks for model calls and resource data where appropriate; tests should not depend on a live LLM.

Run the focused backend tests:
  cd backend
  uv run python -m unittest tests/test_conversation_flow.py

Report the files changed, behavior added, and test results. Do not commit.