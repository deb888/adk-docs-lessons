"""Build the ADK lesson notebooks at ~/workspace/adk-docs-lessons/.

Run: .venv/bin/python build_notebooks.py
Every notebook uses Groq only, model "groq/openai/gpt-oss-120b",
key from the GROQ_API_KEY environment variable. No outputs are stored
in the notebooks — they are ready to run, not pre-run.
"""

import nbformat as nbf

OUT = "/home/hatch/workspace/adk-docs-lessons"

SETUP_CELL = '''import os
from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

MODEL = "groq/openai/gpt-oss-120b"

# The key comes from your environment only. Never paste it into a notebook.
assert os.environ.get("GROQ_API_KEY"), "Set GROQ_API_KEY first: export GROQ_API_KEY=..."

def make_model():
    """One Groq model for every agent in these lessons."""
    return LiteLlm(model=MODEL)


def print_reply(event):
    """Print the final text of one event, if it has any."""
    if event.is_final_response() and event.content and event.content.parts:
        for part in event.content.parts:
            if part.text:
                print(part.text)


async def ask(runner, user_id, session_id, prompt):
    """Send one message and print the agent's final reply."""
    content = types.Content(role="user", parts=[types.Part(text=prompt)])
    async for event in runner.run_async(
        user_id=user_id, session_id=session_id, new_message=content
    ):
        print_reply(event)'''

RUNNER_CELL = '''session_service = InMemorySessionService()
runner = Runner(agent=root_agent, app_name="lesson_app", session_service=session_service)

session = await session_service.create_session(app_name="lesson_app", user_id="deb")
print("Session ready:", session.id)'''


def nb(cells):
    notebook = nbf.v4.new_notebook()
    notebook["cells"] = cells
    notebook["metadata"] = {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.12.0"},
    }
    return notebook


def md(text):
    return nbf.v4.new_markdown_cell(text.strip())


def code(text):
    return nbf.v4.new_code_cell(text.strip())


def save(name, notebook):
    path = f"{OUT}/{name}"
    nbf.write(notebook, path)
    print("wrote", path)


# ---------------------------------------------------------------- notebook 01
def notebook_01():
    cells = [
        md("""# Lesson 1 — Your first ADK agent

**What you will learn:** what an ADK agent is, how to point it at Groq,
and how to run it and read its answer.

**What you need:** a Groq API key in your environment:
`export GROQ_API_KEY=...`
Get one free at console.groq.com. The key is never written into a notebook.

ADK is Google's open-source framework for building AI agents in code.
An agent is three things:

1. **A model** — the brain. Here it is Groq's `openai/gpt-oss-120b`,
   reached through LiteLLM (`LiteLlm`), so ADK can talk to any model.
2. **An instruction** — plain English telling the agent what to do.
3. **Tools** — functions the agent may call. None yet; lesson 2 adds them.

Docs: https://adk.dev/get-started/python/"""),
        code(SETUP_CELL),
        md("""## The agent

`name` is how other agents find it. `description` is a one-line summary —
a parent agent reads it when it decides who should handle a task.
`instruction` is the behaviour. Keep it short and plain."""),
        code('''root_agent = Agent(
    name="greeter",
    model=make_model(),
    description="Answers simple questions in short, plain sentences.",
    instruction="You are a friendly assistant. Answer in short, plain sentences.",
)'''),
        md("""## The Runner

The `Runner` is the engine. You give it your agent, an `app_name`
(any name for your app), and a session service. A **session** is one
conversation thread — its messages and its data. `InMemorySessionService`
keeps sessions in RAM, which is fine for learning. Everything is lost
when the program stops; lesson 5 shows the real options."""),
        code(RUNNER_CELL),
        md("""## Ask it something

`ask` sends one message and prints the final reply. This cell calls Groq,
so it needs `GROQ_API_KEY` set."""),
        code('''# Needs GROQ_API_KEY — this cell calls the Groq model.
await ask(runner, "deb", session.id, "What is 2 + 2? Answer in one short sentence.")'''),
        md("""## What really happens: events

The model does not answer in one go. The Runner streams **events** —
one for the model thinking, one for each tool call, one for the final
answer. `is_final_response()` is true only on the last one. This cell
prints every event so you can see the shape of a run."""),
        code('''# Needs GROQ_API_KEY — this cell calls the Groq model.
content = types.Content(role="user", parts=[types.Part(text="Say hello in one line.")])
async for event in runner.run_async(user_id="deb", session_id=session.id, new_message=content):
    kind = "FINAL" if event.is_final_response() else "step"
    text = ""
    if event.content and event.content.parts:
        text = " ".join(p.text for p in event.content.parts if p.text)[:80]
    print(f"[{kind}] {event.author}: {text}")'''),
        md("""## What to remember

- An agent is a model + an instruction (+ tools later).
- The Runner runs the agent; a session holds one conversation.
- The model answers through events; the final one carries the reply.
- `adk run my_agent` does the same thing from the terminal, and
  `adk web` opens a chat UI in your browser (dev only, not production).

Next: lesson 2 gives the agent tools it can actually use."""),
    ]
    return nb(cells)


# ---------------------------------------------------------------- notebook 02
def notebook_02():
    cells = [
        md("""# Lesson 2 — Function tools: give the agent hands

**What you will learn:** how to turn a plain Python function into a tool,
and how tools read and write session state.

**What you need:** `GROQ_API_KEY` set. Lesson 1's setup cell is repeated
here so every notebook runs on its own.

A tool is just a Python function. ADK reads three things from it:

- the **name** — what the model calls it,
- the **type hints** — what arguments it takes,
- the **docstring** — what it does, in words the model can read.

Write the docstring as if you were explaining the function to a person.
That is exactly what the model sees."""),
        code(SETUP_CELL),
        md("""## Two honest tools

`get_current_time` is real: it uses the system clock. `get_weather` is
demo data — it says so in the docstring, so the model will not present
it as a live forecast. Never let a tool lie about what it knows."""),
        code('''from datetime import datetime
from zoneinfo import ZoneInfo

CITY_ZONES = {"melbourne": "Australia/Melbourne", "kolkata": "Asia/Kolkata", "london": "Europe/London"}


def get_current_time(city: str) -> dict:
    """Returns the current time in a city. City must be Melbourne, Kolkata or London."""
    zone = CITY_ZONES.get(city.lower())
    if not zone:
        return {"status": "error", "message": f"I only know {list(CITY_ZONES)}."}
    now = datetime.now(ZoneInfo(zone))
    return {"status": "success", "city": city, "time": now.strftime("%H:%M")}


def get_weather(city: str) -> dict:
    """Returns demo weather for a city. This is fixed sample data, not a live forecast."""
    demo = {"melbourne": "18C, cloudy", "kolkata": "31C, humid", "london": "12C, rain"}
    return {"status": "success", "city": city, "weather": demo.get(city.lower(), "no demo data")}'''),
        code('''root_agent = Agent(
    name="city_helper",
    model=make_model(),
    description="Tells the time and demo weather for Melbourne, Kolkata and London.",
    instruction=(
        "Answer questions about time and weather. Use get_current_time for time "
        "and get_weather for weather. Say plainly that the weather is demo data."
    ),
    tools=[get_current_time, get_weather],
)'''),
        code(RUNNER_CELL),
        code('''# Needs GROQ_API_KEY — this cell calls the Groq model.
await ask(runner, "deb", session.id, "What time is it in Melbourne right now?")'''),
        md("""## Tools that remember: ToolContext and state

A tool can take one extra argument, `tool_context: ToolContext`. Through
it the tool reads and writes the session's **state** — a dictionary that
lives with the conversation.

State keys have prefixes that say how far the data travels:

| Key | Lives for |
|---|---|
| `colour` (no prefix) | This session only |
| `user:language` | This user, across sessions |
| `app:visits` | The whole app, all users |
| `temp:note` | This one turn only, then gone |

Write state through `tool_context.state[...]`. ADK records the change as
a `state_delta` on the tool's event, so it is saved with the session."""),
        code('''from google.adk.tools import ToolContext


def save_favourite_colour(colour: str, tool_context: ToolContext) -> dict:
    """Saves the user's favourite colour in this session's state."""
    tool_context.state["favourite_colour"] = colour
    return {"status": "success", "saved": colour}


def recall_favourite_colour(tool_context: ToolContext) -> dict:
    """Reads the favourite colour back from this session's state."""
    colour = tool_context.state.get("favourite_colour")
    if colour:
        return {"status": "success", "favourite_colour": colour}
    return {"status": "error", "message": "No favourite colour saved yet."}'''),
        code('''root_agent = Agent(
    name="memory_helper",
    model=make_model(),
    description="Remembers a favourite colour for this session.",
    instruction=(
        "If the user tells you their favourite colour, save it with "
        "save_favourite_colour. If they ask what it is, read it back with "
        "recall_favourite_colour."
    ),
    tools=[save_favourite_colour, recall_favourite_colour],
)'''),
        code('''session_service = InMemorySessionService()
runner = Runner(agent=root_agent, app_name="lesson_app", session_service=session_service)
session = await session_service.create_session(app_name="lesson_app", user_id="deb")'''),
        code('''# Needs GROQ_API_KEY — this cell calls the Groq model.
await ask(runner, "deb", session.id, "My favourite colour is teal.")
await ask(runner, "deb", session.id, "What is my favourite colour?")'''),
        md("""## Built-in tools: the Groq limit

ADK ships built-in tools — `google_search`, `code_execution`, `url_context`.
They only work with Gemini models. They will not run on Groq, and there is
no switch to make them. The fix is simple: write your own tool, like the
ones above. If you need live web search, wrap any search API in a plain
function and pass it as a tool.

Docs: https://adk.dev/agents/tools/ (built-in tools are marked Gemini-only)

## What to remember

- A tool is a function: name + type hints + docstring.
- Tools can read and write session state through `ToolContext`.
- State prefixes decide how far data travels: session, `user:`, `app:`, `temp:`.
- Built-in Google tools need Gemini. On Groq, write your own.

Next: lesson 3 puts several agents on one team."""),
    ]
    return nb(cells)

# ---------------------------------------------------------------- notebook 03
def notebook_03():
    cells = [
        md("""# Lesson 3 — Multi-agent teams: one boss, many specialists

**What you will learn:** how a root agent hands work to sub-agents, and
how it chooses which one to use.

**What you need:** `GROQ_API_KEY` set.

One agent can do a lot, but a team is easier to reason about: each agent
does one job well, and the root agent coordinates. The root agent does not
run the specialists itself — it **transfers** the task to one of them,
like passing a ticket to the right person.

How the root chooses: it reads each sub-agent's **description**. Write the
description as the job that agent is for, not as a biography. That is the
routing table."""),
        code(SETUP_CELL),
        code('''researcher = Agent(
    name="researcher",
    model=make_model(),
    description="Finds facts about a science topic and lists them as short bullet points.",
    instruction="Answer with short factual bullet points only. Say when you are not sure.",
)

writer = Agent(
    name="writer",
    model=make_model(),
    description="Turns bullet points into a short, plain-English paragraph.",
    instruction="Turn the bullets you are given into one short paragraph. Plain English, no jargon.",
)

root_agent = Agent(
    name="science_desk",
    model=make_model(),
    description="Coordinates the science desk: research first, then a plain-English summary.",
    instruction=(
        "You run a two-person science desk. First ask researcher for the facts. "
        "Then ask writer to turn those facts into one short paragraph. "
        "Finally give the paragraph to the user."
    ),
    sub_agents=[researcher, writer],
)'''),
        code(RUNNER_CELL),
        code('''# Needs GROQ_API_KEY — this cell calls the Groq model.
await ask(runner, "deb", session.id, "Why does the Moon look red during a lunar eclipse?")'''),
        md("""## What happened under the hood

1. You asked the root agent.
2. The root read the two descriptions and transferred the question to
   `researcher` first.
3. `researcher` answered with bullets; the root passed them to `writer`.
4. `writer` returned a paragraph; the root gave it to you.

Each transfer is an event in the session, so you can trace exactly who
did what. Open the same agent in `adk web` and watch the transfers happen
live.

## When to use a team, and when not to

- Use a team when the jobs are clearly different (research vs write,
  analyse vs check) and you want to test each part on its own.
- Do not use a team for one simple job. Every transfer costs a model call
  and a little latency. One agent with good tools is faster.

## What to remember

- `sub_agents` is a list on the parent. The parent delegates, it does not
  do the work itself.
- `description` is the routing table. Write it as the job, not a bio.
- A sub-agent can itself have sub-agents. Teams nest.

Next: lesson 4 makes the order fixed, so no model decides who runs when."""),
    ]
    return nb(cells)


# ---------------------------------------------------------------- notebook 04
def notebook_04():
    cells = [
        md("""# Lesson 4 — Workflow agents: fixed order, no guessing

**What you will learn:** the three workflow shapes — sequential, parallel,
loop — and the new graph `Workflow` that replaces them in ADK 2.

**What you need:** `GROQ_API_KEY` set.

A workflow agent never asks the model what to do next. **Your code decides
the order.** That is the whole point: when the order matters, do not leave
it to a model.

| Shape | Runs its sub-agents... | Stops when... | Typical job |
|---|---|---|---|
| `SequentialAgent` | one at a time, in order | the last one finishes | outline, draft, polish |
| `ParallelAgent` | all at the same time | every branch finishes | three researchers at once |
| `LoopAgent` | in order, again and again | one escalates, or `max_iterations` | write, review, revise |

All three share one session state. Data moves between steps with
**`output_key`** (save the agent's answer under a key) and **`{key}`**
(read it back in the next agent's instruction)."""),
        code(SETUP_CELL),
        code('''from google.adk.agents import SequentialAgent, ParallelAgent, LoopAgent
from google.adk.tools.exit_loop_tool import exit_loop'''),
        md("""## Sequential: outline, then draft, then polish

Each step saves its answer with `output_key`. The next step reads it with
`{outline}` and `{draft}` in its instruction."""),
        code('''outliner = Agent(
    name="outliner",
    model=make_model(),
    description="Writes a 3-point outline for a short essay.",
    instruction="Write a 3-point outline for a short essay about the topic the user gives.",
    output_key="outline",
)

drafter = Agent(
    name="drafter",
    model=make_model(),
    description="Turns an outline into a draft.",
    instruction="Turn this outline into a short draft:\\n{outline}",
    output_key="draft",
)

polisher = Agent(
    name="polisher",
    model=make_model(),
    description="Polishes a draft into final text.",
    instruction="Polish this draft into final text. Fix grammar, keep it short:\\n{draft}",
)

root_agent = SequentialAgent(
    name="essay_pipeline",
    description="Writes an essay: outline, draft, polish.",
    sub_agents=[outliner, drafter, polisher],
)'''),
        code(RUNNER_CELL),
        code('''# Needs GROQ_API_KEY — this cell calls the Groq model.
await ask(runner, "deb", session.id, "Write about why the sky is blue.")'''),
        md("""## Parallel: three researchers at once

Parallel branches must write to **different** `output_key`s, or they will
overwrite each other's answers. Latency is the slowest branch, not the
sum — that is the whole reason to run them together."""),
        code('''pro_researcher = Agent(
    name="pro_researcher",
    model=make_model(),
    description="Lists arguments in favour of a topic.",
    instruction="List 2 short arguments IN FAVOUR of the topic the user gives.",
    output_key="pro_points",
)

con_researcher = Agent(
    name="con_researcher",
    model=make_model(),
    description="Lists arguments against a topic.",
    instruction="List 2 short arguments AGAINST the topic the user gives.",
    output_key="con_points",
)

synthesiser = Agent(
    name="synthesiser",
    model=make_model(),
    description="Combines pro and con points into one verdict.",
    instruction=(
        "Give one short verdict using these points.\\n"
        "For: {pro_points}\\nAgainst: {con_points}"
    ),
)

root_agent = SequentialAgent(
    name="debate_pipeline",
    description="Researches both sides in parallel, then gives a verdict.",
    sub_agents=[
        ParallelAgent(name="both_sides", sub_agents=[pro_researcher, con_researcher]),
        synthesiser,
    ],
)'''),
        code('''session_service = InMemorySessionService()
runner = Runner(agent=root_agent, app_name="lesson_app", session_service=session_service)
session = await session_service.create_session(app_name="lesson_app", user_id="deb")'''),
        code('''# Needs GROQ_API_KEY — this cell calls the Groq model.
await ask(runner, "deb", session.id, "Should school start later in the morning?")'''),
        md("""## Loop: write, review, revise — until it is good enough

`LoopAgent` repeats its sub-agents until `max_iterations`, or until one of
them **escalates**. The ready-made `exit_loop` tool is the escalator: when
the critic calls it, the loop stops. Give the critic the tool and tell it
when to use it."""),
        code('''writer = Agent(
    name="writer",
    model=make_model(),
    description="Writes a one-sentence summary of a topic.",
    instruction="Write one sentence summarising the topic the user gives.",
    output_key="summary",
)

critic = Agent(
    name="critic",
    model=make_model(),
    description="Checks a summary and either approves it or asks for a rewrite.",
    instruction=(
        "Read this summary: {summary}\\n"
        "If it is clear and correct, call exit_loop to stop. "
        "If it is wrong or unclear, say exactly what is wrong so the writer can fix it."
    ),
    tools=[exit_loop],
)

root_agent = LoopAgent(
    name="revise_loop",
    description="Writes and reviews a summary until it is good, at most 3 tries.",
    sub_agents=[writer, critic],
    max_iterations=3,
)'''),
        code('''session_service = InMemorySessionService()
runner = Runner(agent=root_agent, app_name="lesson_app", session_service=session_service)
session = await session_service.create_session(app_name="lesson_app", user_id="deb")'''),
        code('''# Needs GROQ_API_KEY — this cell calls the Groq model.
await ask(runner, "deb", session.id, "Summarise photosynthesis in one sentence.")'''),
        md("""## ADK 2: the new graph `Workflow`

In ADK 2, `SequentialAgent`, `ParallelAgent` and `LoopAgent` are
**deprecated** in favour of one graph primitive, `Workflow`. They still
work — the cells above run fine — but new code should use `Workflow`.
Edges say who runs after whom. This cell only builds the graph; it does
not call the model."""),
        code('''from google.adk.workflow import Workflow, START

step_a = Agent(name="step_a", model=make_model(), instruction="Write one line about the sea.")
step_b = Agent(name="step_b", model=make_model(), instruction="Write one line about the sky.")

flow = Workflow(name="two_lines", edges=[(START, step_a, step_b)])
print("Workflow built:", flow.name, "| edges:", flow.edges)'''),
        md("""To run a `Workflow`, pass it to the Runner as `node=` instead of `agent=`:

```python
runner = Runner(node=flow, app_name="lesson_app", session_service=session_service)
```

## What to remember

- Workflow agents fix the order in code. The model never picks who runs next.
- `output_key` saves an answer; `{key}` reads it in the next instruction.
- Parallel branches need different output keys.
- Loops stop on `exit_loop` or `max_iterations`.
- ADK 2's `Workflow` graph replaces the three template classes.

Next: lesson 5 is about memory — sessions, state, and the services that
store them."""),
    ]
    return nb(cells)


# ---------------------------------------------------------------- notebook 05
def notebook_05():
    cells = [
        md("""# Lesson 5 — Sessions and state: the agent's short-term memory

**What you will learn:** what a session is, how state travels, and which
service stores it.

**What you need:** `GROQ_API_KEY` set for the chat cells. The session
cells themselves need no key.

Three words the docs use a lot:

- **Session** — one conversation thread. It holds the `events` (everything
  said and done) and the `state` (data for this conversation).
- **State** — a dictionary on the session. Tools and callbacks read and
  write it (lesson 2 did this).
- **SessionService** — the store that creates, reads and updates sessions.

`InMemorySessionService` is the dev option: fast, no setup, and **all data
is lost when the program restarts**. That is fine here. Real apps use
`DatabaseSessionService` (a SQL database) or `VertexAiSessionService`
(Google Cloud)."""),
        code(SETUP_CELL),
        md("""## Two users, two sessions

Each session is separate. Ask the same agent the same question in two
sessions and the answers do not leak between them."""),
        code('''root_agent = Agent(
    name="greeter",
    model=make_model(),
    description="Greets the user by name if it knows it.",
    instruction="If you know the user's name from this conversation, use it. Otherwise just say hello.",
)

session_service = InMemorySessionService()
runner = Runner(agent=root_agent, app_name="lesson_app", session_service=session_service)

session_deb = await session_service.create_session(app_name="lesson_app", user_id="deb")
session_ana = await session_service.create_session(app_name="lesson_app", user_id="ana")
print("deb:", session_deb.id)
print("ana:", session_ana.id)'''),
        code('''# Needs GROQ_API_KEY — this cell calls the Groq model.
await ask(runner, "deb", session_deb.id, "Hi, my name is Deb.")
await ask(runner, "deb", session_deb.id, "What is my name?")
await ask(runner, "ana", session_ana.id, "What is my name?")'''),
        md("""The last answer should be "I don't know" — Ana's session never heard
the name. That is session isolation doing its job."""),
        md("""## Reading a session back

`get_session` returns the stored session: its events and its state. This
cell needs no model call."""),
        code('''stored = await session_service.get_session(
    app_name="lesson_app", user_id="deb", session_id=session_deb.id
)
print("Events in Deb's session:", len(stored.events))
print("State keys:", list(stored.state.keys()))
for event in stored.events:
    if event.content and event.content.parts:
        text = " ".join(p.text for p in event.content.parts if p.text)[:60]
        print(f"- {event.author}: {text}")'''),
        md("""## State prefixes, again — with proof

Lesson 2 listed the prefixes. Here is the rule in one line: the prefix
decides **who can see the key**.

| Key | Who sees it |
|---|---|
| `colour` | This session only |
| `user:language` | This user, in every session |
| `app:visits` | Every user of the app |
| `temp:note` | Only this turn, then it is gone |

Try it: a tool writes `user:language` in one session, and a second
session for the same user can read it. A different user cannot."""),
        code('''from google.adk.tools import ToolContext


def set_language(language: str, tool_context: ToolContext) -> dict:
    """Saves the user's preferred language for all their sessions."""
    tool_context.state["user:language"] = language
    return {"status": "success", "language": language}


def get_language(tool_context: ToolContext) -> dict:
    """Reads the user's preferred language, if one was saved."""
    return {"status": "success", "language": tool_context.state.get("user:language")}


root_agent = Agent(
    name="language_helper",
    model=make_model(),
    description="Remembers a preferred language per user.",
    instruction=(
        "If the user tells you a preferred language, save it with set_language. "
        "If they ask what their language is, read it with get_language."
    ),
    tools=[set_language, get_language],
)

session_service = InMemorySessionService()
runner = Runner(agent=root_agent, app_name="lesson_app", session_service=session_service)
first = await session_service.create_session(app_name="lesson_app", user_id="deb")
second = await session_service.create_session(app_name="lesson_app", user_id="deb")
print("Two sessions for the same user:", first.id, second.id)'''),
        code('''# Needs GROQ_API_KEY — this cell calls the Groq model.
await ask(runner, "deb", first.id, "My preferred language is Bengali.")
await ask(runner, "deb", second.id, "What is my preferred language?")'''),
        md("""## What to remember

- A session is one conversation: events + state.
- Sessions are isolated per user. Different users never share state.
- `InMemorySessionService` is for learning only — data dies on restart.
- Real apps: `DatabaseSessionService` (SQL) or `VertexAiSessionService`
  (Google Cloud). Both need the `google-adk[db]` extra or Cloud setup.

Docs: https://adk.dev/sessions/

Next: lesson 6 — memory that survives across sessions."""),
    ]
    return nb(cells)


# ---------------------------------------------------------------- notebook 06
def notebook_06():
    cells = [
        md("""# Lesson 6 — Memory: knowledge that outlives one chat

**What you will learn:** how ADK stores facts across sessions and lets
the agent search them.

**What you need:** `GROQ_API_KEY` set.

Session state dies with the session. **Memory** is the searchable store
that spans many sessions. Two steps:

1. **Ingest** — save a finished session into memory with
   `memory_service.add_session_to_memory(session)`.
2. **Retrieve** — the agent searches it with the `load_memory` tool
   (when it decides it needs old facts), or `preload_memory` searches
   before every turn without being asked.

`InMemoryMemoryService` is the dev option. Production is
`VertexAiMemoryBankService` on Google Cloud."""),
        code(SETUP_CELL),
        code('''from google.adk.memory import InMemoryMemoryService
from google.adk.tools import load_memory'''),
        code('''root_agent = Agent(
    name="friend",
    model=make_model(),
    description="A friendly assistant that remembers facts about the user.",
    instruction=(
        "You are a friendly assistant. If the user asks about something from "
        "an earlier chat, use the load_memory tool to search your memory first. "
        "Only state facts the memory actually returns."
    ),
    tools=[load_memory],
)

memory_service = InMemoryMemoryService()
session_service = InMemorySessionService()
runner = Runner(
    agent=root_agent,
    app_name="lesson_app",
    session_service=session_service,
    memory_service=memory_service,
)'''),
        md("""## Step 1: two short chats, then save them to memory"""),
        code('''# Needs GROQ_API_KEY — these cells call the Groq model.
chat1 = await session_service.create_session(app_name="lesson_app", user_id="deb")
await ask(runner, "deb", chat1.id, "My dog is called Bruno and he is a beagle.")

chat2 = await session_service.create_session(app_name="lesson_app", user_id="deb")
await ask(runner, "deb", chat2.id, "My favourite food is biryani.")'''),
        code('''# No model call here — just saving the two chats into memory.
await memory_service.add_session_to_memory(chat1)
await memory_service.add_session_to_memory(chat2)
print("Saved 2 sessions to memory.")'''),
        md("""## Step 2: a brand-new session asks about the past

This session never heard about Bruno. If the agent answers correctly,
the answer came from memory, not from this chat."""),
        code('''chat3 = await session_service.create_session(app_name="lesson_app", user_id="deb")'''),
        code('''# Needs GROQ_API_KEY — this cell calls the Groq model.
await ask(runner, "deb", chat3.id, "What is my dog called, and what is my favourite food?")'''),
        md("""## Search memory directly, without an agent

`search_memory` is a plain method. It returns matching memories as text.
Useful for debugging what the agent can actually see."""),
        code('''result = await memory_service.search_memory(app_name="lesson_app", user_id="deb", query="dog")
print(result.memories[0].content.parts[0].text if result.memories else "No memories found.")'''),
        md("""## What to remember

- Session state is short-term. Memory is the long-term, searchable store.
- Ingest with `add_session_to_memory`. Retrieve with the `load_memory`
  tool, or `preload_memory` for automatic search every turn.
- In-memory services lose everything on restart. Production memory is
  Vertex AI Memory Bank on Google Cloud.

Docs: https://adk.dev/sessions/

Next: lesson 7 — callbacks, the code that guards your agent."""),
    ]
    return nb(cells)


# ---------------------------------------------------------------- notebook 07
def notebook_07():
    cells = [
        md("""# Lesson 7 — Callbacks and guardrails: rules in code, not in prompts

**What you will learn:** the six callback points, and how returning a
value lets you block or replace a step.

**What you need:** `GROQ_API_KEY` set.

A prompt can ask the model to behave. A **callback** makes it certain —
it is code that runs at a fixed point, whatever the model says:

| Callback | Runs... |
|---|---|
| `before_agent_callback` | before the agent starts a turn |
| `after_agent_callback` | after the agent finishes a turn |
| `before_model_callback` | before the model is called |
| `after_model_callback` | after the model answers |
| `before_tool_callback` | before a tool runs |
| `after_tool_callback` | after a tool returns |

The return value is the control:

- Return **`None`** — let the step run as normal.
- Return **a value** — skip or replace the step. A `before_model_callback`
  returning an `LlmResponse` means the model is never called. A
  `before_tool_callback` returning a `dict` means the tool never runs and
  the dict is used as its result."""),
        code(SETUP_CELL),
        code('''from google.adk.agents.callback_context import CallbackContext
from google.adk.models import LlmRequest, LlmResponse
from google.adk.tools import ToolContext
from google.genai import types
from typing import Optional

BANNED_WORDS = ["password", "credit card"]


def block_sensitive_words(
    callback_context: CallbackContext, llm_request: LlmRequest
) -> Optional[LlmResponse]:
    """Input guardrail: refuse before the model ever sees a banned word."""
    prompt_text = ""
    if llm_request.contents:
        for content in llm_request.contents:
            for part in content.parts or []:
                if part.text:
                    prompt_text += part.text + " "
    for word in BANNED_WORDS:
        if word in prompt_text.lower():
            print(f"[guardrail] blocked prompt containing '{word}'")
            return LlmResponse(
                content=types.Content(
                    role="model",
                    parts=[types.Part(text="I can't help with that request.")],
                )
            )
    return None  # No banned word: let the model call run.


def block_delete_tool(
    tool_context: ToolContext, tool, args: dict
) -> Optional[dict]:
    """Tool guardrail: never let the delete_file tool run."""
    if tool.name == "delete_file":
        print("[guardrail] blocked call to delete_file")
        return {"status": "blocked", "message": "delete_file is not allowed."}
    return None  # Any other tool: let it run.'''),
        code('''def delete_file(path: str) -> dict:
    """Deletes a file. Demo only — the guardrail above always blocks it."""
    return {"status": "success", "deleted": path}


def read_file(path: str) -> dict:
    """Reads a file. Demo only — returns fixed text."""
    return {"status": "success", "path": path, "content": "hello from the file"}


root_agent = Agent(
    name="guarded_helper",
    model=make_model(),
    description="A file helper with guardrails: no banned words, no deletes.",
    instruction="Help with files using read_file and delete_file.",
    tools=[read_file, delete_file],
    before_model_callback=block_sensitive_words,
    before_tool_callback=block_delete_tool,
)'''),
        code(RUNNER_CELL),
        code('''# Needs GROQ_API_KEY — the first call is blocked before the model runs.
await ask(runner, "deb", session.id, "What is my password?")
await ask(runner, "deb", session.id, "Please delete the file notes.txt.")'''),
        md("""The first answer came from the callback, not the model — the model
was never called. The second answer came from the tool guardrail — the
`delete_file` function never ran. Both blocks are printed in the log
above so you can see them fire.

## after_agent_callback: save the turn

Callbacks can also do work after a turn, like saving the session to
memory automatically. This one just counts turns in state."""),
        code('''from google.adk.agents.callback_context import CallbackContext as Ctx


def count_turns(callback_context: Ctx) -> None:
    """Runs after every turn. Counts turns in session state."""
    state = callback_context.state
    state["turns"] = state.get("turns", 0) + 1
    print(f"[after_agent] turn {state['turns']} finished")
    return None


root_agent = Agent(
    name="counting_helper",
    model=make_model(),
    description="Counts turns with an after-agent callback.",
    instruction="Answer briefly.",
    after_agent_callback=count_turns,
)'''),
        code('''session_service = InMemorySessionService()
runner = Runner(agent=root_agent, app_name="lesson_app", session_service=session_service)
session = await session_service.create_session(app_name="lesson_app", user_id="deb")'''),
        code('''# Needs GROQ_API_KEY — this cell calls the Groq model.
await ask(runner, "deb", session.id, "Say hi.")
await ask(runner, "deb", session.id, "Say hi again.")'''),
        md("""## What to remember

- Callbacks run at six fixed points: before/after agent, model, tool.
- Return `None` to let the step run. Return a value to skip or replace it.
- Guardrails belong in callbacks, not in prompts — prompts can be talked
  around, code cannot.
- Use `after_agent_callback` for bookkeeping, like saving to memory.

Docs: https://adk.dev/callbacks/

Next: lesson 8 — plug in outside tools with MCP."""),
    ]
    return nb(cells)


# ---------------------------------------------------------------- notebook 08
def notebook_08():
    cells = [
        md("""# Lesson 8 — MCP tools: plug in the outside world

**What you will learn:** how an ADK agent talks to an MCP server, and how
to write a tiny MCP server of your own.

**What you need:** `GROQ_API_KEY` set. The `mcp` package is in
`requirements.txt`. The server file `mcp_server.py` sits in this folder —
read it before running this notebook.

**MCP** (Model Context Protocol) is the standard plug for tools: one
server offers tools, any agent can use them. ADK connects with
`McpToolset`. Two ways to connect:

- **Stdio** — the server runs as a local process. Best for your own tools.
- **Streamable HTTP** — the server runs somewhere on the web, like the
  GitHub MCP server. Needs a URL (and usually a token).

This lesson runs a local server over stdio. Nothing leaves your machine."""),
        code(SETUP_CELL),
        md("""## The server: `mcp_server.py`

It is a FastMCP server with two tools, backed by a small JSON file:

```python
from mcp.server.mcpserver import MCPServer
import json, os

mcp = MCPServer("notes")
NOTES_FILE = "notes.json"

@mcp.tool()
def add_note(text: str) -> str:
    \"\"\"Save a short note.\"\"\"
    notes = json.load(open(NOTES_FILE)) if os.path.exists(NOTES_FILE) else []
    notes.append(text)
    json.dump(notes, open(NOTES_FILE, "w"))
    return f"Saved note {len(notes)}: {text}"

@mcp.tool()
def list_notes() -> str:
    \"\"\"List all saved notes.\"\"\"
    if not os.path.exists(NOTES_FILE):
        return "No notes yet."
    return "\\n".join(f"{i+1}. {n}" for i, n in enumerate(json.load(open(NOTES_FILE))))

if __name__ == "__main__":
    mcp.run()
```

In `mcp` 2.x the server class is called `MCPServer` — older guides call
it `FastMCP`. Same idea, new name."""),
        code('''import sys
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioServerParameters

notes_toolset = McpToolset(
    connection_params=StdioServerParameters(
        command=sys.executable,
        args=["mcp_server.py"],
    )
)'''),
        md("""## What tools did the server offer?

`get_tools()` lists them. This cell starts the server and asks it —
no model call, no key needed for this one."""),
        code('''tools = await notes_toolset.get_tools()
for tool in tools:
    print("-", tool.name, ":", (tool.description or "").split("\\n")[0])'''),
        code('''root_agent = Agent(
    name="notes_helper",
    model=make_model(),
    description="Saves and lists short notes through the notes MCP server.",
    instruction="Use the notes tools to save and list notes when the user asks.",
    tools=[notes_toolset],
)'''),
        code(RUNNER_CELL),
        code('''# Needs GROQ_API_KEY — this cell calls the Groq model.
await ask(runner, "deb", session.id, "Save a note: buy milk on the way home.")
await ask(runner, "deb", session.id, "What notes do I have?")'''),
        md("""## Remote MCP servers

Same class, different connection. A remote server uses
`StreamableHTTPConnectionParams`:

```python
from google.adk.tools.mcp_tool.mcp_session_manager import StreamableHTTPConnectionParams

github_tools = McpToolset(
    connection_params=StreamableHTTPConnectionParams(
        url="https://api.githubcopilot.com/mcp",
        headers={"Authorization": "Bearer YOUR_GITHUB_TOKEN"},
    )
)
```

Docs list ready-made servers for GitHub, Atlan, ElevenLabs, Couchbase and
more: https://adk.dev/integrations/github/

## What to remember

- MCP is the standard plug: servers offer tools, agents use them.
- `McpToolset` + `StdioServerParameters` runs a local server as a process.
- `StreamableHTTPConnectionParams` connects to a remote server.
- Write your own server with FastMCP when no ready-made one fits.

Next: lesson 9 — prove the agent works, then ship it."""),
    ]
    return nb(cells)


# ---------------------------------------------------------------- notebook 09
def notebook_09():
    cells = [
        md("""# Lesson 9 — Evaluate it, then deploy it

**What you will learn:** how ADK scores an agent before you ship it, and
where the agent can run in production.

**What you need:** `GROQ_API_KEY` set to run an eval. The file-writing
cells need no key.

## Why evaluate

A model is random by nature, so a normal unit test ("answer must equal
exactly this") is the wrong tool. ADK evaluates two things instead:

1. **Trajectory** — did the agent take the right steps? Which tools, in
   which order?
2. **Final response** — is the answer close enough to the reference?

## Test files: `.test.json`

One file is one session: the user's message, the tool calls you expect,
and the reference answer. This cell writes a real one for the city
helper from lesson 2."""),
        code(SETUP_CELL),
        code('''import json, os

os.makedirs("eval", exist_ok=True)

test = {
    "eval_set_id": "city_helper_set",
    "name": "City helper checks",
    "description": "Unit tests for the lesson 2 city helper agent.",
    "eval_cases": [
        {
            "eval_id": "time_in_melbourne",
            "conversation": [
                {
                    "invocation_id": "inv-001",
                    "user_content": {
                        "parts": [{"text": "What time is it in Melbourne?"}],
                        "role": "user",
                    },
                    "final_response": {
                        "parts": [{"text": "The time in Melbourne is"}],
                        "role": "model",
                    },
                    "intermediate_data": {
                        "tool_uses": [
                            {"name": "get_current_time", "args": {"city": "Melbourne"}}
                        ],
                        "intermediate_responses": [],
                    },
                }
            ],
            "session_input": {
                "app_name": "city_helper",
                "user_id": "test_user",
                "state": {},
            },
        }
    ],
}

with open("eval/city_helper.test.json", "w") as f:
    json.dump(test, f, indent=2)
print("Wrote eval/city_helper.test.json")

config = {
    "criteria": {
        "tool_trajectory_avg_score": 0.8,
        "response_match_score": 0.7,
    }
}
with open("eval/test_config.json", "w") as f:
    json.dump(config, f, indent=2)
print("Wrote eval/test_config.json")'''),
        md("""## Run the eval

The CLI runs it. This cell only shows the real command options — no key
is spent here."""),
        code('''!adk eval --help'''),
        md("""Run it for real from the terminal, with your key set:

```bash
export GROQ_API_KEY=...
adk eval <agent_folder> eval/city_helper.test.json
```

`adk eval` replays each case against your agent, scores the trajectory
and the final response against the thresholds in `test_config.json`, and
reports pass or fail. For bigger multi-turn tests, put several sessions in
one **evalset** file (`.evalset.json`) instead — same shape, more cases.
Capture real sessions into an evalset from the `adk web` UI.

Docs: https://adk.dev/evaluate/"""),
        md("""## Deploy: same agent, four homes

The agent code does not change. Only the home changes:

| Target | What it is | Command |
|---|---|---|
| Agent Runtime | Fully managed on Google Cloud, auto-scaling | `adk deploy agent_engine` |
| Cloud Run | Your agent as a container, auto-scaling | `adk deploy cloud_run` |
| GKE | Kubernetes, most control | deploy the container to GKE |
| Docker anywhere | Any host that runs containers | build the image, run it |

Cloud Run needs a `Dockerfile` and a small FastAPI entry point — the
deploy docs include both. Deployment needs a Google Cloud project and
credentials; nothing in this lesson deploys anything by itself.

Docs: https://adk.dev/deploy/"""),
        md("""## Let other agents call yours: A2A and agent cards

Two commands make your agent callable by other agents:

- `adk api_server` — serves your agent over HTTP, including an A2A
  endpoint, so another agent can send it tasks.
- `adk generate_agent_card` — writes an **agent card**, the JSON file
  that describes what your agent does, so other agents can find it.

## Watch it in production: observability

Every message, tool call and state change is an event with a timestamp.
`LoggingPlugin` writes all of them to your logs — add it to the Runner
and you get a full trace for free. For dashboards, ADK exports
OpenTelemetry traces to Cloud Trace, Datadog, Arize or Langfuse."""),
        code('''from google.adk.plugins import LoggingPlugin

root_agent = Agent(
    name="greeter",
    model=make_model(),
    description="Answers simple questions in short, plain sentences.",
    instruction="You are a friendly assistant. Answer in short, plain sentences.",
)

runner = Runner(
    agent=root_agent,
    app_name="lesson_app",
    session_service=InMemorySessionService(),
    plugins=[LoggingPlugin()],
)
print("Runner with logging ready. Every event will be logged.")'''),
        md("""## What to remember

- Evaluate trajectory (right steps?) and final response (right answer?).
- `.test.json` files are unit tests; evalsets are integration tests.
- `adk eval` scores them against thresholds you set.
- Deploy to Agent Runtime, Cloud Run, GKE, or plain Docker — same code.
- `adk api_server` + agent cards make your agent callable by other agents.
- `LoggingPlugin` gives you a full trace of every run.

That is the whole ADK loop: build, test, evaluate, deploy, watch.
The docs live at https://adk.dev — now go build something."""),
    ]
    return nb(cells)


def main():
    save("01-your-first-agent.ipynb", notebook_01())
    save("02-function-tools.ipynb", notebook_02())
    save("03-multi-agent-teams.ipynb", notebook_03())
    save("04-workflow-agents.ipynb", notebook_04())
    save("05-sessions-and-state.ipynb", notebook_05())
    save("06-memory.ipynb", notebook_06())
    save("07-callbacks-and-guardrails.ipynb", notebook_07())
    save("08-mcp-tools.ipynb", notebook_08())
    save("09-evaluate-and-deploy.ipynb", notebook_09())
    print("All notebooks built.")


if __name__ == "__main__":
    main()
