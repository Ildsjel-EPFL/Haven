# Plan: Split PSY condition evaluation

## Goal

For psychological violence (`PSY`) only, load action criteria from `backend/data/Transformative Project - Conditions Actions(1).tsv` and evaluate each applicable action column in its own LLM request. Keep the existing evaluation path and data source for `PHY`, `SEX`, and `ECO`.

## Implementation

1. **Inspect the current worktree before editing.** Preserve any existing user changes. At last inspection, `data_loader.py` loaded the `(1).tsv` for every violence type; scope that source selection to `PSY` rather than leaving it as the global source.

2. **Load the two criteria sources separately.**
   - Keep the existing loader for the original `Conditions Actions.tsv`.
   - Add a loader for `Conditions Actions(1).tsv`, used only for `PSY`.
   - Keep the tab separator, UTF-8 BOM handling, and violence-code index.
   - Confirm that the alternate file has the expected action columns.

3. **Add a PSY-only per-action evaluator** in `evaluation.py`.
   - For each action column in the `PSY` row, skip blank cells and cells whose trimmed value is `Ne peut pas arriver dans ce cas.`; record those conditions as `False` without calling the LLM.
   - For every other cell, send the conversation, action name, and **only that cell’s criterion** to the LLM.
   - Use a small structured-output schema containing a single boolean, such as `applies`.
   - Make requests sequential initially to avoid overloading the inference service. Log the action and elapsed time. Let request and parsing errors surface; don’t silently substitute results.

4. **Aggregate results into the existing `Condition` model** from `classes.py`.
   - Map each TSV action column to the correct `Condition` field.
   - Validate that the number and order of action columns match the fields used by `Condition.mask`; prefer an explicit mapping if order is not guaranteed.
   - Return a complete `Condition` so `response.py` and answer concatenation continue to work unchanged.

5. **Leave non-PSY behavior unchanged.** `PHY`, `SEX`, and `ECO` should continue using the existing criteria source and evaluation call.

## Tests

Add focused tests in `test_conversation_flow.py` using mocked LLM responses:

- `PSY` selects the `(1).tsv`; other violence types select the existing source.
- Each non-sentinel PSY action is evaluated with only its own criterion.
- Blank and sentinel cells are skipped and yield `False`.
- The returned `Condition` has the expected field values and mask order.
- Non-PSY evaluation still follows the existing single-call path.

## Validation / acceptance criteria

- Run backend tests from the `backend` directory, for example `python -m unittest discover -s tests`.
- Manually test a synthetic PSY conversation using `test.ipynb`: confirm each request contains one action criterion and note its size and duration.
- Confirm the other violence types still use the original source and path.