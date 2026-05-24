from __future__ import annotations

import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from humwork_server import json_response, read_json, run_live_agent  # noqa: E402


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        payload = read_json(self)
        prompt = str(payload.get("prompt", "")).strip()
        agent = str(payload.get("agent", "Humwork live agent")).strip() or "Humwork live agent"
        if len(prompt) < 10:
            json_response(self, {"error": "Ask the agent a real task first."}, 400)
            return
        json_response(self, run_live_agent(prompt, agent), 201)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
