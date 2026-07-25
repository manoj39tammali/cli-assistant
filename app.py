import os
import subprocess
from flask import Flask, request, jsonify, render_template
from dotenv import load_dotenv
import anthropic
from ddgs import DDGS

load_dotenv(dotenv_path="../.env")

app = Flask(__name__)
client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

conversation_history = []

# Tell Claude what tools it can use and when to use them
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
        title = r.get("title", "")
        snippet = r.get("body", "")
        url = r.get("href", "")
        all_text += f"\n--- Result {i}: {title} ({url}) ---\n{snippet}"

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
            capture_output=True,
            text=True,
            timeout=10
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


# --- Agentic loop ---

def run_agent(user_message):
    global conversation_history
    conversation_history.append({"role": "user", "content": user_message})

    tools_used = []  # collect tool calls to return to the UI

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
                    # Record for the UI
                    label = list(block.input.values())[0] if block.input else ""
                    tools_used.append({"name": block.name, "input": str(label)[:80]})

                    result = execute_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result
                    })
            conversation_history.append({"role": "user", "content": tool_results})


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

    answer, tools_used = run_agent(message)
    return jsonify({"answer": answer, "tools_used": tools_used})


@app.route("/clear", methods=["POST"])
def clear():
    global conversation_history
    conversation_history = []
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    print("Starting AI Assistant at http://localhost:8084")
    app.run(debug=True, port=8084)
