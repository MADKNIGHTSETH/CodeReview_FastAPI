"""
Usage:
    python send.py input.json
    python send.py clean.json
    python send.py messy.json

Reads a JSON file and posts it to the CodeReview API,
exactly as Spring Boot would over HTTP.
"""
import json
import sys
import urllib.request

API_URL = "http://localhost:8000/analyses/"

json_file = sys.argv[1] if len(sys.argv) > 1 else "input.json"

with open(json_file, encoding="utf-8") as f:
    raw = f.read()

# Validate JSON before sending so you get a clear error if the file is malformed
try:
    json.loads(raw)
except json.JSONDecodeError as e:
    print(f"ERROR: {json_file} is not valid JSON — {e}")
    sys.exit(1)

req = urllib.request.Request(
    API_URL,
    data=raw.encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST",
)

with urllib.request.urlopen(req) as resp:
    result = json.loads(resp.read())

print(json.dumps(result, indent=2))
