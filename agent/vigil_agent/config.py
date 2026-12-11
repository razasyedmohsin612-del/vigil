"""Configuration for the VIGIL macOS endpoint agent."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AgentConfig:
    server_url: str
    device_key: str
    agent_key: str
    subject_id: str
    department: str = ""
    role: str = ""
    queue_path: Path = Path.home() / ".vigil" / "agent_queue.db"
    poll_interval: float = 5.0
    heartbeat_interval: float = 60.0
    batch_size: int = 100

    @classmethod
    def from_env(cls) -> AgentConfig:
        server = os.getenv("VIGIL_SERVER_URL", "http://127.0.0.1:8000").rstrip("/")
        device_key = os.getenv("VIGIL_DEVICE_KEY", "").strip()
        agent_key = os.getenv("VIGIL_AGENT_KEY", "").strip()
        subject_id = os.getenv("VIGIL_SUBJECT_ID", "LOCAL-USER").strip()
        if not device_key or not agent_key:
            raise ValueError("VIGIL_DEVICE_KEY and VIGIL_AGENT_KEY must be set")
        queue_path = Path(os.getenv("VIGIL_QUEUE_PATH", str(Path.home() / ".vigil" / "agent_queue.db")))
        return cls(
            server_url=server,
            device_key=device_key,
            agent_key=agent_key,
            subject_id=subject_id,
            department=os.getenv("VIGIL_DEPARTMENT", ""),
            role=os.getenv("VIGIL_ROLE", ""),
            queue_path=queue_path,
            poll_interval=float(os.getenv("VIGIL_POLL_INTERVAL", "5.0")),
            heartbeat_interval=float(os.getenv("VIGIL_HEARTBEAT_INTERVAL", "60.0")),
            batch_size=int(os.getenv("VIGIL_BATCH_SIZE", "100")),
        )
