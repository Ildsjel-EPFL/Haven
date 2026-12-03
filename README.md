# Haven

Haven is a multilingual demonstration application that lets someone describe a
difficult or potentially unsafe relationship situation and receive brief,
supportive information. It is designed to help people think about possible next
steps; it is not a person, a professional service, or an emergency response
system.

> **If someone is in immediate danger, contact the local emergency service or
> a trusted person directly. Do not wait for Haven to assess the situation.**

## In plain language

Haven combines a chat window with a set of written guidance materials. A person
can explain what is happening without first knowing the right words for it. The
application uses an AI language model to interpret the conversation against
project criteria, then uses those results to choose which guidance to draw on.
It can respond in the language selected on the page.

The project is intended as a support-information prototype, not as a diagnostic
tool. It cannot confirm whether a crime or a particular form of abuse has
occurred, decide what someone should do, contact services on a person's behalf,
or replace advice from a qualified local professional.

## What a person sees

The home page includes:

- A language menu for English, French, German, Italian, Spanish, Portuguese,
  Albanian, Turkish, Arabic, Bosnian, Croatian, and Serbian in Latin or
  Cyrillic script.
- A chat panel where a person can describe a situation and read a reply.
- A sample checklist for items someone might consider gathering if they may
  need to leave. Checklist selections are temporary and reset when the
  checklist is closed.
- A camouflage page showing a pasta recipe, a quick-exit button, and a
  double-Escape shortcut intended to make it faster to leave the Haven page.

Some home-page text and controls are still prototype placeholders. The
emergency-housing and legal-guide buttons do not currently open resources; the
footer links for hotlines and clearing history are placeholders; and the
displayed 1-800 telephone number is fixed rather than selected for the person's
country. The chat's opening greeting also remains in French when another
language is selected. Do not assume these controls connect to a local support
service.
Guidance in the response materials includes examples for Vaud, Switzerland, so
people elsewhere should verify any service names or numbers before relying on
them.

## How a chat response is prepared

In everyday terms, the conversation follows these steps:

1. **The person writes a message.** They can use their own words. It is best to
   leave out names, addresses, workplaces, and other details that could
   identify anyone.
2. **Haven looks for relevant context.** The AI compares the conversation with
   project criteria. These cover conflict and physical, sexual, psychological,
   and economic violence. The assessment also has fields for whether children
   are involved, forced marriage, and residence-permit concerns. Several forms
   of violence may be identified at once.
3. **Haven keeps uncertainty visible.** If the information is unclear, the
   first reply is meant to offer cautious general support and ask one focused
   question. The conversation can include up to two further clarification
   rounds. If details remain unclear, the application should not treat an
   unknown answer as a definite yes or no.
4. **The application chooses a response path.** It uses a conflict response
   when conflict is identified without a violence category, a general response
   when neither is clear, and relevant action-and-answer material when one or
   more violence categories are identified.
5. **The AI writes the message.** It uses the conversation, assessment, and
   selected written material to produce a reply in the chosen language. The
   model generates the final wording, so the reply may still be incomplete,
   inaccurate, or poorly suited to a person's circumstances.

The written guidance includes topics such as immediate safety, contacting
police or support services, medical care, documenting events, finding a trusted
person, and practical preparation. These are possible topics in the materials,
not instructions that are right or safe for every person. Someone should use
only suggestions that are appropriate and safe for their own situation.

## Important safety and privacy limits

Haven should not be described as fully confidential or as a way to erase all
traces of a conversation. In the current prototype:

- The browser sends the message, selected language, and a random conversation
  identifier to the backend. The backend sends conversation content to a
  hosted language-model service to produce an assessment and response.
- Conversation messages are kept in the open browser page while it is running.
  The backend keeps conversation state in memory while its process is running;
  it does not use a project database for chat history.
- Backend console output includes conversation state, generated responses,
  assessment results, selected action conditions, and the conversation
  identifier. Anyone with access to those logs may therefore see sensitive
  information.
- The project code does not define or guarantee how long the hosted model
  provider or an eventual production host may retain or process information.
- Closing the chat panel only hides it. The control labelled “Delete
  conversation and close” does not currently erase backend memory or logs.
  Reloading the page clears the visible messages held in that page, but it does
  not erase earlier server logs or provider-side records.
- Quick exit redirects the current tab to YouTube; camouflage changes the
  visible page. Neither action clears browser history, network records, or
  other traces, and neither guarantees that another person cannot see the
  activity.

Because of these limits, do not enter identifying or highly sensitive details
unless the person understands and accepts how this deployment handles them.
For real-world use, an organisation should first review the model provider,
hosting, logs, retention, access controls, local safety needs, and relevant
privacy obligations. The privacy properties of a future deployment may differ
from this local development version.

## What Haven does not do

- It does not provide emergency monitoring or guarantee a timely response.
- It does not have a human professional reviewing each conversation.
- It does not diagnose, investigate, make legal findings, or determine what
  action a person must take.
- It does not currently connect its sample housing, legal, hotline, or history
  controls to a complete directory of local services.
- It does not guarantee that generated information, translations, or service
  details are correct, current, or suitable for a particular person.

Treat its messages as starting points for reflection, not as a substitute for
emergency services, a clinician, a lawyer, or a local specialist support
organisation.

## For people running the demonstration

These instructions are for Windows and assume that a project administrator has
provided access to the required language-model API key.

### 1. Install the prerequisites

Install:

- [Python 3.12 or newer](https://www.python.org/downloads/)
- [uv](https://docs.astral.sh/uv/getting-started/installation/) for the
  backend
- [Node.js](https://nodejs.org/) (the current LTS release) for the website

After installing, open **Command Prompt** and check that they are available:

```bat
python --version
uv --version
node --version
npm --version
```

### 2. Add the API key

Create a file named `.env` inside the `backend` folder:

```text
RCP_API_KEY=replace_with_the_key_provided_to_you
```

Keep this file private. Do not upload it to GitHub or share it in screenshots,
messages, or issue reports.

### 3. Install the project packages

From the project folder, run:

```bat
cd backend
uv sync
cd ..\frontend
npm install
cd ..
```

### 4. Start Haven

The easiest option is to double-click `start-dev.cmd` in the project folder.
Two command windows will open: one for the backend and one for the website.

Alternatively, open two Command Prompt windows.

In the first window:

```bat
cd backend
uv run uvicorn main:app --reload --port 8000
```

In the second window:

```bat
cd frontend
npm run dev
```

Open the address shown by the frontend window, normally:

<http://localhost:5173>

Keep both command windows open while using Haven. To stop the application,
close those windows or press `Ctrl+C` in each one.

## Using the website

1. Choose a language from the menu.
2. Open the chat and describe the situation in your own words. Avoid names,
   addresses, workplaces, and other identifying details.
3. Read the reply. It may ask a question if important information is missing.
   Consider any suggestions only if they are safe and appropriate for the
   person concerned.
4. Close the chat panel when finished. This hides the panel but does not erase
   backend memory or logs. Use the quick-exit or camouflage controls only as
   ways to change or leave the visible page, not as ways to erase activity.

### If something does not work

**The backend window shows an API-key error:** Make sure `backend\.env` exists,
contains `RCP_API_KEY=...`, and that the key is valid. Restart the backend
after changing the file.

**The website cannot send a message:** Make sure both windows are running. The
website expects the backend at `http://localhost:8000` and the chat endpoint at
`/chat`.

**The page does not open:** Check the frontend command window for the current
local address. If port 5173 is already in use, use the alternative address
printed by Vite.

## For contributors: how the pieces fit together

The application has a website and a service behind it:

- **Website (`frontend/`)**: React displays the pages, language menu, checklist,
  camouflage view, and chat. It sends each chat message to the backend's
  `/chat` endpoint.
- **Backend (`backend/`)**: FastAPI receives the message. A LangGraph workflow
  keeps the conversation context in process memory, asks the language model for
  a structured assessment, selects a response path, and returns the reply.
- **Assessment and response material**: Python models describe the assessment
  fields and possible actions. TSV files hold the violence criteria, action
  conditions, and written response material used to guide replies.
- **Language model**: The backend is configured to call the
  `swiss-ai/Apertus-large` model through the EPFL RCP inference endpoint. The
  project requires an API key to use it.

## Code and algorithm walkthrough

This section explains how the implemented code works, rather than describing
only the intended product behavior.

### Main files

| File | Responsibility |
| --- | --- |
| `frontend/src/App.tsx` | Renders the website, chat, checklist, camouflage page, and quick-exit controls; sends chat requests. |
| `frontend/src/i18n.ts` and `frontend/src/locales/` | Load the interface translations and choose French as the fallback language. |
| `backend/main.py` | Defines the FastAPI app, accepted language names, browser-origin policy, and `POST /chat`. |
| `backend/utils/classes.py` | Defines request/response data shapes and the structured `Situation` and `Condition` assessments. |
| `backend/utils/llm/llm_config.py` | Loads the API key and configures the hosted language model. |
| `backend/utils/llm/llm_state.py` | Defines the information carried from one workflow step to the next. |
| `backend/utils/llm/llm_prompts.py` | Contains the instructions for assessment, clarification, and user-facing replies. |
| `backend/utils/llm/llm_helper.py` | Formats the conversation and turns TSV rows into prompt text or selected answer text. |
| `backend/evaluation/evaluation.py` | Classifies the conversation and evaluates relevant action conditions, including separate PSY action checks. |
| `backend/response/response.py` | Implements the workflow steps that ask questions or compose user-facing replies. |
| `backend/utils/graph.py` | Connects the workflow steps and decides which path follows classification. |
| `backend/data/data_loader.py` and `backend/data/*.tsv` | Load the criteria, action-condition matrices, and answer text. |
| `backend/tests/test_conversation_flow.py` | Tests routing, clarification behavior, criteria-source selection, and PSY per-action evaluation with mocked model calls. |

### One request, from browser to reply

1. The chat component trims the text and ignores an empty message or a second
   send while the first is still in progress. It immediately adds the person's
   message to the page and sends JSON containing `message`, `language`, and
   `session_id` to `http://localhost:8000/chat`.
2. FastAPI validates the JSON using `ChatRequest`. If the language code is not
   in its supported-language map, the endpoint uses French. The endpoint
   creates a LangChain `HumanMessage`, invokes the graph with the submitted
   session identifier as its `thread_id`, and returns a `ChatResponse` with a
   single `response` string.
3. LangGraph restores state for that thread, appends the new user message, and
   starts at `classify_situation`. It preserves the message list and workflow
   fields in a `MemorySaver` held in the backend process.
4. The classifier gives the model the formatted full conversation, the
   previous assessment, pending-question markers, and the violence criteria.
   The model is asked for a structured `Situation`, not free-form prose.
5. A Python router examines the returned fields and sends the workflow to a
   clarification, violence, conflict, or general-response path.
6. The chosen response node calls the model with a prompt for that specific
   path. For a violence path, it first evaluates the relevant actions and
   supplies only the selected answer material to the final response prompt.
7. The graph adds the generated assistant message to the stored conversation.
   FastAPI returns the text; the browser adds it to the visible chat. If the
   request fails, the browser shows its translated generic error message.

The workflow is a hybrid: the language model interprets text and produces
structured assessments, while ordinary Python code applies the routing rules.
The routing is deterministic given an assessment; the assessment and final
wording are model-generated and can vary.

### The routing algorithm

`Situation` contains nullable fields for conflict, four violence types,
children, forced marriage, and residence-permit concerns, plus a
`needs_clarification` flag and reason. A field can be `true`, `false`, or
`null`; `null` means that the conversation does not establish an answer.
`Situation.violence_types` returns a code only for violence fields that are
exactly `true`. It does not turn an unknown value into a positive or negative
finding.

The assessment fields are `conflict`, `physical_violence`,
`sexual_violence`, `psychological_violence`, `economical_violence`,
`residential_permit`, `children_involved`, `forced_marriage`,
`needs_clarification`, and `clarification_reason`. The four violence fields
map to the internal codes `PHY`, `SEX`, `PSY`, and `ECO`; the router uses the
resulting list to decide whether to evaluate violence-specific actions. The
model can record the other context fields, but the routing and action lookup
do not treat each as a separate branch. The class also declares a
`_VIOLENCE_MAP`, but the current `violence_types` property builds its result
directly from the four Boolean fields.

After classification, the router applies these rules in order:

```text
if more information is needed and fewer than two follow-up questions were sent:
    ask for clarification
else if one or more violence types are true:
    evaluate actions for each identified type, then write a violence response
else if conflict is exactly true:
    write a conflict response
else:
    write a general response
```

The first clarification reply uses the initial-guidance prompt: it asks the
model to give only cautious support based on known facts and one focused
question. That initial question does not increment the follow-up counter. If
uncertainty remains after the person's reply, the clarification-only prompt is
used and the counter increases. The workflow allows up to two such follow-up
rounds. Once the limit is reached, it stops asking through the clarification
route and continues to the best available response path, while retaining the
uncertainty in the state.

The count, initial-guidance flag, current assessment, and message history are
held per `thread_id`, so different session identifiers have separate workflow
state. The tests exercise this isolation and the stop-after-two behavior. Since
the checkpointer is in memory, restarting the backend discards its saved
conversation state.

### How violence-specific advice is selected

The action selection uses three kinds of TSV data:

1. **Violence criteria** describe the four violence categories. The helper adds
   each category's criteria to the situation-assessment prompt.
2. **Action conditions** contain example circumstances for each possible
   action, grouped by violence category. PHY, SEX, and ECO use the original
   `Conditions Actions.tsv` and evaluate all applicable conditions for a
   category in one structured model request. PSY uses
   `Conditions Actions(1).tsv`: each nonblank action criterion other than
   `Ne peut pas arriver dans ce cas.` is evaluated in its own sequential model
   request, with the full conversation, action name, and only that action's
   criterion. Blank and sentinel cells are recorded as `false` without a
   request. Each PSY request returns a single `applies` Boolean, and the results
   are mapped by action column to the corresponding `Condition` field.
3. **Responses** contain the written material associated with those actions.
   The helper selects the response text whose condition is `true`. If multiple
   violence types were identified, their selected text is combined before the
   final response is generated.

The current action fields cover police, preparing to leave, leaving home,
documents, evidence, medical records, counselling, trusted people or
neighbours, LAVI and other financial/legal/psychological support, asset
protection, and several forms of psychological or digital control, threats,
harassment, and interference with work. A selected condition means that its
material is offered to the response-writing model; it does not mean that a
human assessed or approved the action for that person.

The 24 Boolean fields in `Condition` are `police`, `pack_your_things`,
`leave_home`, `gather_docs`, `preserve_evidence`, `medical_report`,
`counselling_support_group`, `trusted_person`, `neighbour`, `lavi`,
`fin_legal_psy_support`, `assets_protection`, `humiliation_recognition`,
`doubt_recognition`, `responsibility_recognition`, `isolation_support`,
`daily_control_recognition`, `digital_privacy_protection`,
`intimidation_threats_handling`, `children_threats_handling`,
`harassment_handling`, `self_harm_threats_handling`,
`private_informations_revelation_threats_handling`, and `prevent_work`.
They default to `false`; the evaluator fills them from the active criteria.

The `Condition.mask`, `condition_titles`, and answer TSV columns are positional
partners when selecting response text. The non-PSY criteria helper also pairs
action columns with titles by position. The PSY evaluator instead maps its
action columns explicitly to `Condition` fields and validates the column set.
Keep the action schema, mapping, titles, and TSV columns aligned when changing
these data.

The assessment schema can record children, forced marriage, and
residence-permit concerns. However, the current action lookup is organized by
the four violence codes, not by dedicated routes for those additional fields.
The response code explicitly adds unknown child involvement as a possible
follow-up topic; the other fields are not each given their own action
catalogue. This distinction matters: a field being recognized in the
assessment does not by itself mean that the application has a complete
specialized advice pathway for it.

### Model calls and prompt roles

The backend creates one `ChatOpenAI` client configured with the
`swiss-ai/Apertus-large` model, the EPFL RCP-compatible endpoint, and
temperature `0.2`. The API key is read from `backend/.env`; the service raises
an error during startup if it is missing. There is no task-specific model
training in this application. Instead, the code supplies the criteria, data,
conversation, and instructions at request time.

Each incoming message triggers one situation-classification call. A
clarification, conflict, or general path then makes one additional response
call. A violence path makes one condition-evaluation call for each identified
PHY, SEX, or ECO type. For PSY, it makes one condition-evaluation call for
each applicable action criterion. All condition calls run one after another,
followed by one response-writing call. A message classified with several
violence types or several applicable PSY actions therefore uses more model
calls than a message routed to general support.

The prompts have separate jobs:

- **Situation assessment** asks for structured labels and uncertainty from the
  whole conversation, including earlier turns. It says to use `null` for
  unknown or ambiguous details and not to assume children are absent just
  because they were not mentioned.
- **Action-condition assessment for PHY, SEX, and ECO** asks which supplied
  conditions are present and requests the fields in the `Condition` schema.
- **PSY action assessment** evaluates one action at a time and requests only an
  `applies` Boolean for that action's criterion.
- **Initial guidance and clarification** use simple language in the selected
  language. The first can combine cautious support with one question; later
  clarification prompts ask one non-repetitive question without extra advice.
- **Violence response** receives selected answer text, uncertainty, unknown
  child involvement, and the conversation. Its prompt requests a concise
  answer of at most three sentences and 200 words, and tells the model not to
  repeat earlier advice.
- **Conflict and general responses** have separate instructions. The conflict
  prompt can ask whether the person feels unsafe or experienced violence; the
  general prompt gives broad support and does not ask a new question.

The criteria and reference answers are primarily written in French. The
prompts ask the model to produce the final reply in the selected language, so
the language of a generated translation is not the same as a reviewed,
maintained translation of every answer.

### Conversation state and browser behavior

The backend state is a `ChatbotState`: it contains the LangChain message
sequence, current language, situation assessment, clarification status and
count, pending-question markers, selected conditions and answer text, and the
last response. LangGraph's message reducer appends messages between calls;
the other fields hold the working results for the current conversation.

The browser stores the selected language in `localStorage` and the generated
conversation identifier in `sessionStorage`. The chat transcript itself is
React component state, not browser storage. Closing the chat hides it but does
not reset its messages. Changing language clears the visible transcript but
does not generate a new session identifier, so subsequent messages can still
use the backend thread that contains the previous conversation. Reloading
resets the page's visible transcript; it does not clear the backend's
in-memory thread or console output.

The camouflage control changes the page title, favicon, and visible content to
a recipe page. Quick exit navigates the tab to YouTube; pressing Escape twice
within half a second triggers the same navigation. These are front-end display
behaviors, not security or deletion mechanisms. The checklist is also
front-end-only: opening it resets its checkboxes, and no checklist state is
sent to the backend.

### What the tests cover

`test_conversation_flow.py` replaces model calls with fakes so the tests do not
need an API key or make hosted-model requests. It checks that:

- A classifier preserves the clarification count and an unknown child field.
- The initial clarification supplies cautious guidance without counting as a
  follow-up round.
- Follow-up rounds increment and routing moves on after the configured limit.
- A resolved clarification proceeds to advice without asking another question.
- Two different thread identifiers do not share clarification counters.
- The criteria loaders keep the original and PSY action TSV sources separate.
- PSY actions receive only their own criteria; blank and sentinel cells are
  skipped and remain false, while non-PSY evaluation stays on its single-call
  path.

These are workflow tests, not evidence that the language model classifies every
case correctly, that all translations are accurate, or that the advice data is
complete or current.

Useful implementation references:

- [Chat endpoint](./backend/main.py#L37)
- [Conversation routing](./backend/utils/graph.py#L18)
- [Situation assessment](./backend/evaluation/evaluation.py#L17)
- [Response generation](./backend/response/response.py#L103)
- [Model configuration](./backend/utils/llm/llm_config.py#L17)
- [Criteria and response data loading](./backend/data/data_loader.py#L5)
- [Website and chat interface](./frontend/src/App.tsx#L251)

Useful contributor command:

```bat
cd frontend
npm run build
```

The backend requires Python `3.12+`; its exact dependencies are recorded in
`backend/pyproject.toml` and `backend/uv.lock`.
