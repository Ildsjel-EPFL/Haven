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
country. The chat's opening greeting is translated through the selected
interface language. Do not assume these controls connect to a local support
service.
Guidance in the response materials includes examples for Vaud, Switzerland, so
people elsewhere should verify any service names or numbers before relying on
them.

## How a chat response is prepared

In everyday terms, the conversation follows these steps:

1. **The person writes a message.** They can use their own words. It is best to
   leave out names, addresses, workplaces, and other details that could
   identify anyone.
2. **Haven checks what the latest message is asking.** A structured intent
   check looks at the latest user message and up to six recent messages to
   resolve references such as “How do I do that?” It distinguishes new
   situation details, an information question, both, or neither. Earlier
   disclosures are not treated as new details in this check.
3. **An information-only question takes a direct answer path.** This works on
   the first turn as well as in a follow-up. Haven supplies the model with all
   non-empty user-facing entries from the approved response table, labelled by
   topic and situation category. The reply should answer only the question and
   use facts from that table. If the table does not support an answer, the bot
   should say what is unknown rather than invent details. This path does not
   rerun the situation assessment or action/advice evaluation.
4. **Situation details still receive the safety assessment.** For a new
   disclosure, or a message that combines a question with new details, the
   model assesses the full conversation against project criteria for conflict
   and physical, sexual, psychological, and economic violence. The assessment
   also records children, forced marriage, and residence-permit concerns.
   Several forms of violence may be identified at once. In a combined
   question-and-disclosure turn, Haven keeps the normal safety response and
   adds a focused answer to the information question.
5. **Haven keeps uncertainty visible and chooses a response path.** When no
   violence category is identified and the situation is classified as
   conflict, unclear information can lead to cautious support and a focused
   clarification question. The conversation can include up to two further
   clarification rounds. If details remain unclear, an unknown answer is not
   treated as a definite yes or no. Conflict, general, and violence-related
   situations use their corresponding response paths.
6. **The AI writes the message.** It uses the conversation, assessment, and
   selected written material to produce a reply in the chosen language. A
   full violence-advice reply retains an invitation to ask further questions;
   a direct information-only reply does not add that generic invitation. The
   model generates the final wording, so replies may still be incomplete,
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
- The backend no longer prints the conversation assessment or session
  identifier from the chat endpoint. Logs produced before this change are not
  erased by the application.
- The project code does not define or guarantee how long the hosted model
  provider or an eventual production host may retain or process information.
- “Delete conversation and close” asks the backend to erase that conversation's
  in-memory state before closing the panel. When the tab is closed or leaves the
  page, the browser sends a best-effort deletion request. Since browsers may
  not deliver that request (for example, after a crash or network loss), the
  backend also expires inactive conversation state after 30 minutes, checked
  once per minute. Restarting the backend clears its in-memory state as well.
  These actions do not erase earlier server logs or provider-side records.
- Quick exit redirects the current tab to MeteoSwiss; camouflage changes the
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

When running in a VS Code remote environment, forward the frontend port (5173).
Vite forwards chat requests to the backend on port 8000, so the backend port
does not need to be forwarded separately.

Keep both command windows open while using Haven. To stop the application,
close those windows or press `Ctrl+C` in each one.

## Using the website

1. Choose a language from the menu.
2. Open the chat and describe the situation in your own words. Avoid names,
   addresses, workplaces, and other identifying details.
3. Read the reply. It may ask a question if important information is missing.
   Consider any suggestions only if they are safe and appropriate for the
   person concerned.
4. Use **Delete conversation and close** to request deletion of the backend
   conversation state. Closing the tab also sends a best-effort deletion
   request; if that request cannot be delivered, inactive backend state expires
   after 30 minutes. Quick exit and camouflage change or leave the visible page
   but cannot erase browser history, network records, or provider-side data.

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
| `backend/evaluation/evaluation.py` | Classifies the latest turn's intent, assesses the full conversation, and evaluates action conditions, including separate PSY action checks. |
| `backend/response/response.py` | Implements clarification, conflict, general, violence-advice, and database-backed information responses. |
| `backend/utils/graph.py` | Connects workflow steps and routes information-only, situation, and mixed turns. |
| `backend/data/data_loader.py` and `backend/data/*.tsv` | Load violence criteria, action-condition matrices, and all approved response information. |
| `backend/tests/test_conversation_flow.py` | Tests intent routing, information-only and mixed turns, clarification behavior, criteria-source selection, and PSY per-action evaluation with mocked model calls. |

### One request, from browser to reply

1. The chat component trims the text and ignores an empty message or a second
   send while the first is still in progress. It immediately adds the person's
   message to the page and sends JSON containing `message`, `language`, and
   `session_id` to the relative `/chat` endpoint. Vite proxies this endpoint to
   `http://127.0.0.1:8000/chat` during local development.
2. FastAPI validates the JSON using `ChatRequest`. If the language code is not
   in its supported-language map, the endpoint uses French. The endpoint
   creates a LangChain `HumanMessage`, invokes the graph with the submitted
   session identifier as its `thread_id`, and returns a `ChatResponse` with a
   single `response` string.
3. LangGraph restores state for that thread, appends the new user message, and
   starts with structured intent detection. The detector receives the latest
   user message separately and up to six preceding messages as context, so it
   can interpret references without treating old disclosures as new ones.
4. If the latest turn is an information-only question, the graph bypasses
   situation classification and action evaluation. It loads all non-empty
   user-facing entries from `backend/data/Transformative Project - Réponses.tsv`
   and asks the response model to answer only from that approved content. If
   the content does not support an answer, the prompt instructs the model to
   state what is unknown and ask only for a necessary detail.
5. For situation updates, unclear turns, and mixed turns, the classifier gets
   the formatted full conversation, previous assessment, pending-question
   markers, and violence criteria. It returns a structured `Situation`, not
   free-form prose.
6. A Python router examines the assessment and sends the workflow to a
   clarification, violence, conflict, or general-response path. For a
   violence path, the backend evaluates the relevant actions and supplies
   only selected answer material to the advice-response prompt.
7. When a turn contains both a question and new situation details, the normal
   assessment and safety-response path runs, then a focused information
   response is added to it. The graph stores the combined reply as one
   assistant message. Information-only replies do not add a generic
   “Do you have other questions?” invitation; the full violence-advice path
   retains that invitation.
8. The graph stores the generated assistant message with the thread state.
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

Before situation classification, the graph routes an information-only turn
directly to the approved-response answer path:

```text
if latest turn intent is resource_question:
    load all non-empty approved response entries and answer from that data
else:
    classify the full conversation and apply the situation rules below
```

For turns that continue to situation classification, the router applies these
rules in order:

```text
if one or more violence types are identified:
    evaluate actions for each identified type, then write a violence response
else if conflict is identified:
    if clarification is needed and fewer than two follow-up questions were sent:
        ask for clarification
    else:
        write a conflict response
else:
    write a general response
```

If the intent check identifies both a resource question and new situation
details, the normal assessment and safety response still run. Haven then adds
a focused answer generated from the approved response data. Information-only
turns do not enter the situation or action-evaluation pipeline.

The clarification route applies only when no violence category is identified
and conflict is identified. Its first reply uses the initial-guidance prompt:
it asks the model to give only cautious support based on known facts and one
focused question. That initial question does not increment the follow-up
counter. If uncertainty remains after the person's reply, the
clarification-only prompt is used and the counter increases. The workflow
allows up to two such follow-up rounds. Once the limit is reached, it stops
asking through the clarification route and provides a conflict response,
while retaining the uncertainty in the state. If violence is identified, the
violence response path takes precedence even when the assessment also needs
clarification.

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
   category in one structured model request. PSY also uses
   `Conditions Actions.tsv`, but each nonblank action criterion other than
   `Ne peut pas arriver dans ce cas.` is evaluated in its own sequential model
   request, with the full conversation, action name, and only that action's
   criterion. Blank and sentinel cells are recorded as `false` without a
   request. Each PSY request returns a single `applies` Boolean, and the results
   are mapped by action column to the corresponding `Condition` field.
3. **Responses** contain the written material associated with those actions.
   The helper selects the response text whose condition is `true`. If multiple
   violence types were identified, their selected text is combined before the
   final response is generated.

Information questions use a separate path from violence-specific advice. That
path loads every non-empty user-facing entry in
`Transformative Project - Réponses.tsv`, including topics beyond LAVI and 142,
and labels each entry with its topic and situation category. It does not infer
which advice action applies. The information-response prompt instructs the
model to make factual claims only when supported by this approved content and
to say when the answer is not available. Mocked tests verify that an empty
source reaches the response prompt as empty; they do not validate what a live
model will answer. The generated answer can still be wrong, so this is not a
guarantee of factual accuracy.

The current action fields cover police, preparing to leave, leaving home,
documents, evidence, medical records, counselling, trusted people or
neighbours, LAVI and other financial/legal/psychological support, asset
protection, and several forms of psychological or digital control, threats,
harassment, and interference with work. A selected condition means that its
material is offered to the response-writing model; it does not mean that a
human assessed or approved the action for that person.

When a `Situation.residential_permit` field is `true` and at least one
evaluated `Condition.police` field is `true`, the violence response also
receives an additional permit-specific guideline. It explains the CSP and SPOP
resources, access to police protection regardless of residence status, and
the fact that police officers may have to report knowledge of an irregular
stay. This is additional generated guidance, not a guarantee of legal or
administrative advice.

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
partners when selecting response text. The non-PSY criteria helper pairs action
columns with titles by position. The PSY evaluator instead maps its action
columns explicitly to `Condition` fields and validates the column set. Keep
the action schema, mapping, titles, and TSV columns aligned when changing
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

Every incoming message first triggers one structured turn-intent call. An
information-only turn then makes one information-response call and skips
situation classification and action evaluation. Other turns make one
situation-classification call. A clarification, conflict, or general path
then makes one additional response call. A violence path makes one
condition-evaluation call for each identified PHY, SEX, or ECO type. For PSY,
it makes one condition-evaluation call for each applicable action criterion.
All condition calls run one after another, followed by one response-writing
call. A mixed question-and-situation turn also makes a focused information
response call after its safety path. Multiple violence types or applicable
PSY actions therefore use more model calls than a simple information question
or general-support turn.

The prompts have separate jobs:

- **Turn intent** classifies only the latest user message as a situation
  update, information/resource question, both, or other/unclear. It receives
  up to six previous messages to resolve references, but does not use earlier
  disclosures as the new turn.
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
  repeat earlier advice. Violence responses begin with brief empathetic
  support and use only applicable advice selected from the response data. They
  preserve uncertainty, do not ask diagnostic follow-up questions, and end by
  inviting the person to ask other questions. That closing invitation is not
  recorded as a pending diagnostic question.
- **Information response** receives the latest question, recent context, and
  the complete set of approved response entries. It asks for a focused answer
  based on that content, without repeating earlier advice or adding a generic
  invitation to ask more questions. When the data does not support an answer,
  the prompt asks the model to say so rather than inventing facts.
- **Conflict and general responses** have separate instructions. The conflict
  prompt can ask whether the person feels unsafe or experienced violence; the
  general prompt gives broad support and does not ask a new question.

The criteria and reference answers are primarily written in French. The
prompts ask the model to produce the final reply in the selected language, so
the language of a generated translation is not the same as a reviewed,
maintained translation of every answer.

### Conversation state and browser behavior

The backend state is a `ChatbotState`: it contains the LangChain message
sequence, current language, latest-turn intent and question context, situation
assessment, clarification status and count, pending-question markers, selected
conditions and answer text, and the last response. LangGraph's message
reducer appends messages between calls; the other fields hold the working
results for the current conversation.

The browser stores the selected language in `localStorage` and the generated
conversation identifier in `sessionStorage`. The chat transcript itself is
React component state, not browser storage. Closing the chat with its X button
hides it but does not reset its messages. **Delete conversation and close**
waits for the backend deletion to succeed before clearing the transcript,
removing the identifier, and closing the panel. On page exit, `pagehide` sends
a best-effort deletion request and removes the identifier if the browser queues
it. A tab restored from the back-forward cache clears its visible transcript
when that identifier was removed. Changing language clears the visible
transcript but keeps the current identifier. Reloading or closing a tab may
prevent the deletion request from reaching the backend; the 30-minute idle
expiry is the fallback for that in-memory state.

The camouflage control changes the page title, favicon, and visible content to
a recipe page. Quick exit navigates the tab to MeteoSwiss; pressing Escape twice
within half a second triggers the same navigation. These are front-end display
behaviors, not security or deletion mechanisms. The checklist is also
front-end-only: opening it resets its checkboxes, and no checklist state is
sent to the backend.

### What the tests cover

`test_conversation_flow.py` replaces model calls with fakes so the tests do not
need an API key or make hosted-model requests. It checks that:

- Intent classification uses the latest user message and recent context.
- The approved-response loader includes non-empty entries across topics and
  labels them with their situation category.
- Information-only follow-ups bypass situation and advice evaluation, while a
  first-turn question can use approved information outside LAVI/142.
- Mixed turns preserve the safety response and add a focused information
  answer; empty information data is passed as empty rather than supplemented
  by application-generated facts.
- A classifier preserves the clarification count and an unknown child field.
- The initial clarification supplies cautious guidance without counting as a
  follow-up round.
- Follow-up rounds increment and routing moves on after the configured limit.
- A resolved clarification proceeds to advice without asking another question.
- Violence takes precedence over clarification, while conflict-only
  situations can still be clarified.
- Violence responses pass selected advice without creating pending questions.
- Two different thread identifiers do not share clarification counters.
- The criteria loaders use the active action TSV; PSY actions are evaluated
  individually while other violence categories retain their grouped call.
- PSY actions receive only their own criteria; blank and sentinel cells are
  skipped and remain false, while non-PSY evaluation stays on its single-call
  path.

These are workflow tests, not evidence that the language model classifies every
case correctly, that all translations are accurate, or that the advice data is
complete or current.

Useful implementation references:

- [Chat endpoint](./backend/main.py#L37)
- [Latest-turn intent classification](./backend/evaluation/evaluation.py#L70)
- [Situation assessment](./backend/evaluation/evaluation.py#L104)
- [Conversation routing](./backend/utils/graph.py#L23)
- [Violence response](./backend/response/response.py#L113)
- [Information response](./backend/response/response.py#L130)
- [Approved response information loader](./backend/data/data_loader.py#L33)
- [Model configuration](./backend/utils/llm/llm_config.py#L17)
- [Website and chat interface](./frontend/src/App.tsx#L251)

Useful contributor command:

```bat
cd frontend
npm run build
```

The backend requires Python `3.12+`; its exact dependencies are recorded in
`backend/pyproject.toml` and `backend/uv.lock`.
