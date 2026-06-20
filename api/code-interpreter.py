from http.server import BaseHTTPRequestHandler
import json, sys, traceback
from io import StringIO
import urllib.request

AIPIPE_TOKEN = "eyJhbGciOiJIUzI1NiJ9.eyJlbWFpbCI6IjIzZjIwMDM5NjBAZHMuc3R1ZHkuaWl0bS5hYy5pbiIsImlhdCI6MTc4MTk3OTIyMiwiaXNzIjoiaHR0cHM6Ly9haXBpcGUub3JnIiwiYXVkIjoiYWlwaXBlLWFwaSIsImV4cCI6MTc4MjU4NDAyMn0.mo81LfOuQg5j-NSefHKCI8w-98VeixDh0L2ir4rXwG4"

def execute_python_code(code):
    old_stdout = sys.stdout
    sys.stdout = StringIO()
    try:
        exec(code, {})
        output = sys.stdout.getvalue()
        return {"success": True, "output": output}
    except Exception:
        output = traceback.format_exc()
        return {"success": False, "output": output}
    finally:
        sys.stdout = old_stdout

def analyze_error_with_ai(code, tb):
    prompt = f"""Analyze this Python code and traceback. Return ONLY a JSON object with key "error_lines" containing an array of integer line numbers where the error occurred.

CODE:
{code}

TRACEBACK:
{tb}"""

    payload = json.dumps({
        "model": "openai/gpt-4o-mini",
        "messages": [{"role": "user", "content": prompt}],
        "response_format": {"type": "json_object"}
    }).encode()

    req = urllib.request.Request(
        "https://aipipe.org/openrouter/v1/chat/completions",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {AIPIPE_TOKEN}"
        }
    )
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read())
    content = json.loads(data["choices"][0]["message"]["content"])
    return content.get("error_lines", [])

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length))
        code = body.get("code", "")

        execution = execute_python_code(code)

        if execution["success"]:
            response = {"error": [], "result": execution["output"]}
        else:
            error_lines = analyze_error_with_ai(code, execution["output"])
            response = {"error": error_lines, "result": execution["output"]}

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(json.dumps(response).encode())

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
