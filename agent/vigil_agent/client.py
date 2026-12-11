"""Stdlib HTTP client for the VIGIL macOS endpoint agent."""
from __future__ import annotations

import json
import urllib.error
import urllib.request

from vigil_agent import __version__
from vigil_agent.config import AgentConfig


class AgentClient:
    """Communicates with the VIGIL FastAPI backend using per-device credentials."""

    def __init__(self, config: AgentConfig, timeout: float = 10.0) -> None:
        self.config = config
        self.timeout = timeout

    def _request(self, method: str, path: str, body: dict | None = None) -> dict:
        url = f"{self.config.server_url}{path}"
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(
            url,
            data=data,
            method=method,
            headers={
                "Content-Type": "application/json",
                "X-Device-Key": self.config.device_key,
                "X-Agent-Key": self.config.agent_key,
            },
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def fetch_config(self) -> dict:
        return self._request("GET", "/api/agent/config")

    def heartbeat(self) -> dict:
        return self._request("POST", "/api/agent/heartbeat", {"agent_version": __version__})

    def send_events(self, events: list[dict]) -> dict:
        return self._request("POST", "/api/agent/events", {"events": events})
