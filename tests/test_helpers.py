import ast
import json
from datetime import datetime, timezone
from pathlib import Path

source = Path(__file__).parents[1].joinpath("app.py").read_text(encoding="utf-8")
tree = ast.parse(source)
wanted = {"make_export", "friendly_api_error"}
nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in wanted]
module = ast.Module(body=nodes, type_ignores=[])

class AuthenticationError(Exception): pass
class RateLimitError(Exception): pass
class APIConnectionError(Exception): pass
class APIError(Exception): pass

ns = {
    "json": json,
    "datetime": datetime,
    "timezone": timezone,
    "APP_NAME": "AI Chat Studio",
    "AuthenticationError": AuthenticationError,
    "RateLimitError": RateLimitError,
    "APIConnectionError": APIConnectionError,
    "APIError": APIError,
}
exec(compile(module, "app_helpers", "exec"), ns)

payload = ns["make_export"]([{"role": "user", "content": "hello"}])
assert b'"content": "hello"' in payload
assert "OpenAI rejected this key" in ns["friendly_api_error"](AuthenticationError())
assert "usage limit" in ns["friendly_api_error"](RateLimitError())
assert "connect to OpenAI" in ns["friendly_api_error"](APIConnectionError())
assert "API error" in ns["friendly_api_error"](APIError())
print("Helper tests passed.")
