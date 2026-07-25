# Autonomous Research Agent

An AI research agent that plans its approach, uses tools to gather information, produces structured answers with confidence scores, and reflects on its own output — all powered by Claude's native tool use API.

## How it works

1. You ask a research question
2. Claude writes a step-by-step research plan before acting
3. Claude executes the plan using tools (web search, file reading, code execution)
4. The answer is structured into key points with a confidence score
5. Claude reflects on its own answer and flags gaps

## Tools

| Tool | When Claude uses it |
|---|---|
| `search_web` | Current events, facts, prices, people |
| `read_file` | Questions about files (including PDFs) |
| `run_code` | Math, calculations, data processing |

## Example

```
You: Who founded Anthropic and what's their background?

📋 Research Plan:
  1. search_web — "Anthropic founders" (get founding team)
  2. search_web — "Dario Amodei Daniela Amodei background" (get background)
  3. synthesize — combine findings

🔍 search_web("Anthropic founders")
🔍 search_web("Dario Amodei background OpenAI")

● High confidence
Anthropic was founded in 2021 by Dario Amodei (CEO) and Daniela Amodei (President)...

Key Points:
• Previously led AI safety at OpenAI
• Raised over $7B in funding
• Focus on safe, interpretable AI systems
```

## Concepts covered

- Multi-step planning (Claude plans before acting)
- Native tool use (Anthropic tool use API)
- Web search (DuckDuckGo)
- Structured JSON outputs (confidence, key points, gaps)
- Reflection (Claude scores its own answer)
- Evaluation suite (`eval.py`)

## Setup

```bash
cd autonomous-research-agent
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` file in the parent `AI-Projects/` folder:

```
ANTHROPIC_API_KEY=your_api_key_here
```

## Usage

```bash
python3 app.py
```

Open [http://localhost:8084](http://localhost:8084)

## Evaluation suite

```bash
# Start the server first, then in a second terminal:
python3 eval.py
```

Runs 5 test questions and scores accuracy, confidence, and reflection quality.

## Tech Stack

- [Anthropic Claude](https://anthropic.com) — planning, tool use, reflection (claude-haiku-4-5)
- [ddgs](https://github.com/deedy5/duckduckgo_search) — web search
- [Flask](https://flask.palletsprojects.com) — web server
- [python-dotenv](https://github.com/theskumar/python-dotenv) — environment variables

## Topics

`python` `ai` `claude` `anthropic` `agents` `tool-use` `rag` `llm` `autonomous-agent` `reflection`
