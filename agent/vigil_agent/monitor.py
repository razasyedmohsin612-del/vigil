"""Low-resource macOS protected-folder file-system monitor."""
from __future__ import annotations

import datetime as dt
import os
import uuid
from dataclasses import dataclass
from pathlib import Path

_IGNORED_NAMES = {".DS_Store", ".localized"}
_IGNORED_SUFFIXES = (".tmp", ".swp", ".part")


@dataclass(frozen=True)
class FileState:
    inode: int
    size: int
    mtime_ns: int


def _is_ignored(name: str) -> bool:
    return name in _IGNORED_NAMES or name.startswith("~$") or name.endswith(_IGNORED_SUFFIXES)


def _is_canary(path: Path) -> bool:
    low = path.name.lower()
    return "canary" in low or ".vigil_canary" in low


def snapshot_folder(folder: Path, max_entries: int = 10000) -> dict[str, FileState]:
    """Scan a single protected folder safely, handling PermissionError/OSError."""
    state: dict[str, FileState] = {}
    if not folder.exists() or not folder.is_dir():
        return state

    stack = [folder]
    count = 0
    while stack and count < max_entries:
        current = stack.pop()
        try:
            with os.scandir(current) as it:
                for entry in it:
                    if count >= max_entries:
                        break
                    if _is_ignored(entry.name):
                        continue
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            stack.append(Path(entry.path))
                        elif entry.is_file(follow_symlinks=False):
                            st = entry.stat(follow_symlinks=False)
                            state[entry.path] = FileState(
                                inode=st.st_ino,
                                size=st.st_size,
                                mtime_ns=st.st_mtime_ns,
                            )
                            count += 1
                    except (PermissionError, FileNotFoundError, OSError):
                        continue
        except (PermissionError, FileNotFoundError, OSError):
            continue
    return state


class FolderMonitor:
    """Tracks protected folders and emits structured VIGIL endpoint events on changes."""

    def __init__(self, subject_id: str, device_key: str, department: str = "", role: str = "") -> None:
        self.subject_id = subject_id
        self.device_key = device_key
        self.department = department
        self.role = role
        self._snapshots: dict[str, dict[str, FileState]] = {}

    def _make_event(self, event_type: str, file_path: Path, size_bytes: int = 0) -> dict:
        return {
            "timestamp": dt.datetime.now(dt.timezone.utc).replace(tzinfo=None).isoformat(),
            "user_id": self.subject_id,
            "department": self.department,
            "role": self.role,
            "event_type": "canary_hit" if _is_canary(file_path) else event_type,
            "device_id": self.device_key,
            "resource": file_path.name[:64],
            "sensitivity": "sensitive" if _is_canary(file_path) else "",
            "size_mb": round(size_bytes / (1024 * 1024), 4),
            "file_ext": file_path.suffix[:16],
            "origin": "endpoint_agent",
            "external_event_id": str(uuid.uuid4()),
        }

    def poll(self, folders: list[str]) -> list[dict]:
        """Compare current folder snapshots against previous state and return new events."""
        events: list[dict] = []
        active = set(folders)
        for stale in list(self._snapshots.keys()):
            if stale not in active:
                del self._snapshots[stale]

        for folder_str in folders:
            folder = Path(folder_str)
            curr = snapshot_folder(folder)
            if folder_str not in self._snapshots:
                # Baseline scan on first sight: do not emit historical files as new events.
                self._snapshots[folder_str] = curr
                continue

            prev = self._snapshots[folder_str]
            added = {p: st for p, st in curr.items() if p not in prev}
            removed = {p: st for p, st in prev.items() if p not in curr}

            # Match renames by inode when both removed and added share an inode.
            removed_by_ino = {st.inode: p for p, st in removed.items() if st.inode}
            matched_removed: set[str] = set()
            matched_added: set[str] = set()

            for path_str, st in added.items():
                if st.inode and st.inode in removed_by_ino:
                    old_path = removed_by_ino[st.inode]
                    matched_removed.add(old_path)
                    matched_added.add(path_str)
                    events.append(self._make_event("file_rename", Path(path_str), st.size))

            for path_str, st in added.items():
                if path_str not in matched_added:
                    events.append(self._make_event("file_create", Path(path_str), st.size))

            for path_str, st in removed.items():
                if path_str not in matched_removed:
                    events.append(self._make_event("file_delete", Path(path_str), st.size))

            for path_str, st in curr.items():
                if path_str in prev and (st.mtime_ns != prev[path_str].mtime_ns or st.size != prev[path_str].size):
                    events.append(self._make_event("file_modify", Path(path_str), st.size))

            self._snapshots[folder_str] = curr

        return events
