import os
import re
import json
import subprocess
from flask import Flask, request, jsonify, render_template
from dotenv import load_dotenv
import anthropic
from ddgs import DDGS

load_dotenv(dotenv_path="../.env")

app = Flask(__name__)
client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

conversation_history = []

tools = [
    {
        "name": "search_web",
        "description": "Search the internet for current information. Use for news, facts, prices, people, events — anything that needs up-to-date data.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "The search query"}
            },
            "required": ["query"]
        }
    },
    {
        "name": "read_file",
        "description": "Read the contents of a local file. Use when the user asks about a file on their computer.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path to the file (absolute or relative)"}
            },
            "required": ["path"]
        }
    },
    {
        "name": "run_code",
        "description": "Execute a Python snippet and return the output. Use for calculations, data processing, or anything that needs computation.",
        "input_schema": {
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "Python code to execute"}
            },
            "required": ["code"]
        }
    }
]


# --- Tool implementations ---

def search_web(query, max_results=8):
    results = []
    with DDGS() as ddgs:
        for r in ddgs.text(query, max_results=max_results):
            results.append(r)
    if not results:
        return "No results found."
    all_text = ""
    for i, r in enumerate(results, 1):
        all_text += f"\n--- Result {i}: {r.get('title','')} ({r.get('href','')}) ---\n{r.get('body','')}"
    return all_text


def read_file(path):
    path = os.path.expanduser(path)
    try:
        if path.lower().endswith(".pdf"):
            import PyPDF2
            with open(path, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                text = "\n".join(page.extract_text() or "" for page in reader.pages)
            return text.strip() or "PDF contained no extractable text."
        else:
            with open(path, "r") as f:
                return f.read()
    except FileNotFoundError:
        return f"File not found: {path}"
    except Exception as e:
        return f"Error reading file: {e}"


def run_code(code):
    try:
        result = subprocess.run(
            ["python3", "-c", code],
            capture_output=True, text=True, timeout=10
        )
        output = result.stdout or result.stderr
        return output.strip() or "Code ran with no output."
    except subprocess.TimeoutExpired:
        return "Code timed out after 10 seconds."
    except Exception as e:
        return f"Error: {e}"


def execute_tool(name, inputs):
    if name == "search_web":
        return search_web(inputs["query"])
    elif name == "read_file":
        return read_file(inputs["path"])
    elif name == "run_code":
        return run_code(inputs["code"])
    return f"Unknown tool: {name}"


def extract_json(text, kind="object"):
    """Pull a JSON object or array out of a text response."""
    pattern = r'\{.*\}' if kind == "object" else r'\[.*\]'
    match = re.search(pattern, text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except Exception:
            pass
    return None


# --- Phase 1: Planning ---

def plan_research(question):
    """Ask Claude to write a step-by-step plan before acting."""
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=512,
        messages=[{"role": "user", "content": f"""You are an autonomous research agent. Before acting, write a research plan.

Question: "{question}"

Return a JSON array of 2-4 steps. Each step has:
- "step": number
- "action": "search_web" | "run_code" | "read_file" | "synthesize"
- "input": what to search / compute / read (empty string for synthesize)
- "reason": one sentence why this step helps

Return ONLY a valid JSON array, nothing else."""}]
    )
    return extract_json(response.content[0].text, kind="array") or []


# --- Phase 2: Agentic execution ---

def run_agentic_loop(question, plan):
    """Execute the plan using Claude's native tool use loop."""
    global conversation_history

    plan_text = "\n".join(
        f"Step {s['step']}: {s['action']} — {s['input']} ({s['reason']})"
        for s in plan
    ) if plan else "No plan — use best judgment."

    prompt = f"""You are an autonomous research agent. Execute this plan to answer the question.

Plan:
{plan_text}

Question: "{question}"

Use the tools to gather information, then give a comprehensive answer."""

    conversation_history.append({"role": "user", "content": prompt})
    tools_used = []

    while True:
        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=1024,
            tools=tools,
            messages=conversation_history
        )
        conversation_history.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            for block in response.content:
                if hasattr(block, "text"):
                    return block.text, tools_used
            return "", tools_used

        if response.stop_reason == "tool_use":
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    label = list(block.input.values())[0] if block.input else ""
                    tools_used.append({"name": block.name, "input": str(label)[:80]})
                    result = execute_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result
                    })
            conversation_history.append({"role": "user", "content": tool_results})


# --- Phase 3: Structured output ---

def synthesize_answer(question, raw_answer):
    """Convert the raw answer into structured JSON."""
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=768,
        messages=[{"role": "user", "content": f"""Structure this research answer as JSON.

Question: "{question}"
Raw answer: {raw_answer}

Return JSON with exactly these keys:
{{
  "answer": "clear concise answer in plain text",
  "confidence": "high" or "medium" or "low",
  "key_points": ["point 1", "point 2", "point 3"],
  "gaps": ["anything that couldn't be answered, or empty list"]
}}

Return ONLY valid JSON, nothing else."""}]
    )
    result = extract_json(response.content[0].text, kind="object")
    if result and "answer" in result:
        return result
    return {"answer": raw_answer, "confidence": "medium", "key_points": [], "gaps": []}


# --- Phase 4: Reflection ---

def reflect_on_answer(question, structured):
    """Claude evaluates the quality of its own answer."""
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=256,
        messages=[{"role": "user", "content": f"""Critically evaluate this research answer.

Question: "{question}"
Answer: "{structured.get('answer', '')}"
Confidence: {structured.get('confidence', 'medium')}
Gaps: {structured.get('gaps', [])}

Return JSON:
{{
  "fully_answered": true or false,
  "quality": "good" or "partial" or "poor",
  "suggestion": "one sentence on what would improve this answer, or empty string if the answer is good"
}}

Return ONLY valid JSON."""}]
    )
    result = extract_json(response.content[0].text, kind="object")
    if result and "quality" in result:
        return result
    return {"fully_answered": True, "quality": "good", "suggestion": ""}


# --- Flask routes ---

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/ask", methods=["POST"])
def ask():
    data = request.json
    message = data.get("message", "").strip()
    if not message:
        return jsonify({"error": "No message provided"}), 400

    plan = plan_research(message)
    raw_answer, tools_used = run_agentic_loop(message, plan)
    structured = synthesize_answer(message, raw_answer)
    reflection = reflect_on_answer(message, structured)

    return jsonify({
        "plan": plan,
        "tools_used": tools_used,
        "structured": structured,
        "reflection": reflection
    })


@app.route("/clear", methods=["POST"])
def clear():
    global conversation_history
    conversation_history = []
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    print("Starting Autonomous Research Agent at http://localhost:8084")
    app.run(debug=True, port=8084)
