# CLI Personal Assistant

A command-line AI assistant that uses Claude's native tool use API to decide — on its own — whether to search the web, read a local file, or run Python code to answer your question.

## How it works

1. You type a question in natural language
2. Claude decides which tool(s) to use
3. The app executes the tool and sends the result back to Claude
4. Claude gives you a final answer

Unlike hardcoded pipelines, Claude reasons about *what action to take* before acting — chaining multiple tools when needed.

## Tools available

| Tool | When Claude uses it |
|---|---|
| `search_web` | Current events, facts, prices, people |
| `read_file` | Questions about files on your computer |
| `run_code` | Math, calculations, data processing |

## Example questions

```
You: What's the latest news about Anthropic?
  [tool] search_web(query='Anthropic latest news 2025')
Assistant: Anthropic recently...

You: What's 23% of 4,750?
  [tool] run_code(code='print(4750 * 0.23)')
Assistant: 23% of 4,750 is 1,092.5

You: Summarize my notes.txt file
  [tool] read_file(path='notes.txt')
Assistant: Your notes cover...

You: Who founded the top AI startup you find, and what year was it?
  [tool] search_web(query='top AI startup 2025 founder')
  [tool] run_code(code='...')   # if it needs to compute something
Assistant: ...
```

## Setup

```bash
cd cli-assistant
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

## What makes this different

Every other project in this repo hardcodes the pipeline — always chunk, always retrieve. This project lets Claude decide the action. That's the core pattern behind production AI agents: define tools, let the model reason about which to call, execute, repeat until done.

## Tech Stack

- [Anthropic Claude](https://anthropic.com) — tool use + reasoning (claude-haiku-4-5)
- [ddgs](https://github.com/deedy5/duckduckgo_search) — web search
- [BeautifulSoup](https://www.crummy.com/software/BeautifulSoup/) — web scraping
- [python-dotenv](https://github.com/theskumar/python-dotenv) — environment variables

## Topics

`python` `ai` `claude` `anthropic` `agents` `tool-use` `cli` `llm`
