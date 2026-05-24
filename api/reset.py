from __future__ import annotations

import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from humwork_server import json_response, reset_demo_data  # noqa: E402


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        json_response(self, reset_demo_data())
