"""Main runtime loop for the VIGIL macOS endpoint agent."""
from __future__ import annotations

import logging
import signal
import time

from vigil_agent.client import AgentClient
from vigil_agent.config import AgentConfig
from vigil_agent.monitor import FolderMonitor
from vigil_agent.queue import OfflineEventQueue

log = logging.getLogger("vigil.agent")


class AgentRunner:
    """Coordinates config sync, protected-folder monitoring, offline queue, and heartbeats."""

    def __init__(self, config: AgentConfig, client: AgentClient | None = None) -> None:
        self.config = config
        self.client = client or AgentClient(config)
        self.queue = OfflineEventQueue(config.queue_path)
        self.monitor = FolderMonitor(
            subject_id=config.subject_id,
            device_key=config.device_key,
            department=config.department,
            role=config.role,
        )
        self.protected_folders: list[str] = []
        self._running = True
        self._last_heartbeat = 0.0

    def stop(self) -> None:
        self._running = False

    def step(self) -> dict:
        """Execute one sync + monitor + flush cycle (testable without infinite loop)."""
        try:
            cfg = self.client.fetch_config()
            self.protected_folders = cfg.get("protected_folders", [])
        except Exception as exc:
            log.warning("Config sync failed (using cached folders): %s", exc)

        now = time.monotonic()
        if now - self._last_heartbeat >= self.config.heartbeat_interval:
            try:
                self.client.heartbeat()
                self._last_heartbeat = now
            except Exception as exc:
                log.warning("Heartbeat failed: %s", exc)

        new_events = self.monitor.poll(self.protected_folders)
        if new_events:
            self.queue.enqueue(new_events)

        flushed = 0
        batch = self.queue.peek_batch(self.config.batch_size)
        if batch:
            row_ids = [r[0] for r in batch]
            payloads = [r[1] for r in batch]
            try:
                self.client.send_events(payloads)
                self.queue.ack_batch(row_ids)
                flushed = len(payloads)
            except Exception as exc:
                log.warning("Backend unavailable; %d event(s) retained in offline queue: %s", self.queue.count(), exc)

        return {"detected": len(new_events), "flushed": flushed, "queued": self.queue.count()}

    def run_forever(self) -> None:
        def _handle_signal(_signum, _frame):
            log.info("Shutting down VIGIL macOS endpoint agent...")
            self.stop()

        signal.signal(signal.SIGINT, _handle_signal)
        signal.signal(signal.SIGTERM, _handle_signal)

        try:
            while self._running:
                self.step()
                time.sleep(self.config.poll_interval)
        finally:
            self.queue.close()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    cfg = AgentConfig.from_env()
    AgentRunner(cfg).run_forever()


if __name__ == "__main__":
    main()
