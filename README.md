# OpenResearch AI

OpenResearch AI is a research assistant for exploring scientific literature. Ask a question in the chat and follow the answer as it is written. The assistant can search arXiv and OpenAlex for relevant publications and use the results to help you decide what to read next.

## Why I built it

Finding papers is only the first step in a literature review. You still have to work out which ones address your question, what they contribute, and which claims are worth checking in the original publications. I built OpenResearch AI to make that first pass easier and give researchers and students a starting point for their own reading.

The project's contribution is to bring literature search and an initial synthesis into one conversation. You can ask a question in plain language and request a comparison of approaches or a summary of the available evidence. The papers remain the source of record, especially when a result depends on details from the full text.

## How it works

The chat is where you ask a question and follow the response. A research agent decides whether to search for papers and can use the results to refine its search or write an answer. The server sends progress and partial text back to the chat as the agent works.

### Research graph

```mermaid
flowchart TD
    Start([Research question]) --> Agent[Research agent]
    Agent --> Decision{Search for papers?}
    Decision -->|Yes| Search[Search arXiv or OpenAlex]
    Search -->|Review results| Agent
    Decision -->|Ready to answer| End([Final response])
```

## Run it locally

You need Python 3.14, [uv](https://docs.astral.sh/uv/), and Node.js 24 with npm.

```bash
git clone https://github.com/Eng-suso/OpenResearch-AI.git
cd OpenResearch-AI
uv sync
npm --prefix frontend ci
```

Create a `.env` file in the project folder and set `OPENAI_API_KEY` and `MODEL_NAME`. Choose a model you have access to that supports streaming and tool calls through Chat Completions. Keep the `.env` file local.

```bash
npm run dev
```

Open [OpenResearch AI](http://127.0.0.1:5173/). Try a question such as *What approaches have researchers proposed for discovering processes from noisy event logs? Include links to the papers.* Press `Ctrl+C` in the terminal to stop the app.

## Current limitations

- The assistant searches publication metadata and available abstracts. Automatic retrieval and analysis of full papers is still pending.
- The chat accepts attachments, including PDF, Word, Excel, and CSV files. Reading their contents during research is still pending.
- Conversations and uploads are temporary. Reloading the page clears the visible history, and restarting the server clears session data.
- Each search tool accepts one to five results per call. A request outside that range can interrupt a search.

## Run the checks

```bash
uv run pytest -q tests/test_session_api.py tests/test_models.py tests/test_skill.py
npm --prefix frontend run build
```

With the app running, use `npm run test:api` in a second terminal to check the connection between the chat and the server, including live updates.
