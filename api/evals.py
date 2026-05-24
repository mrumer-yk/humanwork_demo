from __future__ import annotations

import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from humwork_server import json_response, run_evals  # noqa: E402


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        json_response(self, run_evals())
