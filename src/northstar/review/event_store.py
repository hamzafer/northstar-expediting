"""Where the shared demo event log lives: Upstash Redis (REST) when configured, else a local file.

All keys sit under the ``northstar:`` prefix so the Redis database can be shared safely.
"""

import contextlib
import fcntl
import json
import os
import tempfile
import urllib.request
from pathlib import Path
from typing import Any, Protocol

from northstar.config import REPO_ROOT

KEY_PREFIX = "northstar:"
EVENTS_KEY = f"{KEY_PREFIX}demo:events"
UI_EVENTS_KEY = f"{KEY_PREFIX}telemetry:ui"
MAX_UI_EVENTS = 2000
LOCAL_DIR = Path(os.environ.get("NORTHSTAR_RUNTIME_DIR", REPO_ROOT / "data" / "runtime"))


class EventStore(Protocol):
    backend: str

    def read(self, key: str) -> list[str]: ...

    def count(self, key: str) -> int: ...

    def append(self, key: str, value: str, *, cap: int | None = None) -> None: ...

    def append_if_length(self, key: str, value: str, expected: int) -> bool:
        """Append only if the list still has ``expected`` items (compare-and-set)."""
        ...

    def clear(self, key: str) -> None: ...


class StoreError(RuntimeError):
    """The shared store could not be reached; surfaced to the page, never swallowed."""


class UpstashStore:
    """Upstash Redis over its REST API (one HTTPS round trip per call, no extra dependency)."""

    backend = "upstash"

    def __init__(self, url: str, token: str, timeout_s: float = 3.0) -> None:
        self._url = url.rstrip("/")
        self._token = token
        self._timeout = timeout_s

    def _call(self, command: list[Any]) -> Any:
        return self._pipeline([command])[0]

    def _pipeline(self, commands: list[list[Any]]) -> list[Any]:
        body = json.dumps(commands).encode("utf-8")
        req = urllib.request.Request(
            f"{self._url}/pipeline",
            data=body,
            method="POST",
            headers={
                "Authorization": f"Bearer {self._token}",
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:  # noqa: S310
                payload = json.loads(resp.read().decode("utf-8"))
        except (OSError, ValueError) as exc:
            raise StoreError(f"Shared store unreachable: {type(exc).__name__}") from exc
        results: list[Any] = []
        for item in payload:
            if "error" in item:
                raise StoreError(f"Shared store error: {item['error']}")
            results.append(item.get("result"))
        return results

    def read(self, key: str) -> list[str]:
        result = self._call(["LRANGE", key, 0, -1])
        return [str(x) for x in (result or [])]

    def count(self, key: str) -> int:
        return int(self._call(["LLEN", key]) or 0)

    _CAS_SCRIPT = (
        "if redis.call('LLEN', KEYS[1]) == tonumber(ARGV[1]) then "
        "return redis.call('RPUSH', KEYS[1], ARGV[2]) else return -1 end"
    )

    def append_if_length(self, key: str, value: str, expected: int) -> bool:
        result = self._call(["EVAL", self._CAS_SCRIPT, 1, key, expected, value])
        return int(result) != -1

    def append(self, key: str, value: str, *, cap: int | None = None) -> None:
        commands: list[list[Any]] = [["RPUSH", key, value]]
        if cap is not None:
            commands.append(["LTRIM", key, -cap, -1])
        self._pipeline(commands)

    def clear(self, key: str) -> None:
        self._call(["DEL", key])


class FileStore:
    """Local fallback: one JSON list per key under data/runtime/ (gitignored).

    A file lock makes appends safe across uvicorn workers; writes are atomic (temp + rename).
    """

    backend = "local_file"

    def __init__(self, directory: Path = LOCAL_DIR) -> None:
        self._dir = directory

    def _path(self, key: str) -> Path:
        return self._dir / f"{key.replace(':', '_')}.json"

    @contextlib.contextmanager
    def _locked(self):  # noqa: ANN202
        self._dir.mkdir(parents=True, exist_ok=True)
        with (self._dir / ".lock").open("a") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(handle, fcntl.LOCK_UN)

    def _read_unlocked(self, key: str) -> list[str]:
        path = self._path(key)
        if not path.exists():
            return []
        try:
            return [str(x) for x in json.loads(path.read_text(encoding="utf-8"))]
        except ValueError as exc:
            raise StoreError(f"Local event log unreadable: {exc}") from exc

    def _write_unlocked(self, key: str, items: list[str]) -> None:
        fd, tmp = tempfile.mkstemp(dir=self._dir, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(items, f)
        os.replace(tmp, self._path(key))

    def read(self, key: str) -> list[str]:
        with self._locked():
            return self._read_unlocked(key)

    def count(self, key: str) -> int:
        return len(self.read(key))

    def append(self, key: str, value: str, *, cap: int | None = None) -> None:
        with self._locked():
            items = self._read_unlocked(key)
            items.append(value)
            if cap is not None:
                items = items[-cap:]
            self._write_unlocked(key, items)

    def append_if_length(self, key: str, value: str, expected: int) -> bool:
        with self._locked():
            items = self._read_unlocked(key)
            if len(items) != expected:
                return False
            items.append(value)
            self._write_unlocked(key, items)
            return True

    def clear(self, key: str) -> None:
        with self._locked():
            self._write_unlocked(key, [])


def open_store() -> EventStore:
    """Upstash when its REST env vars are set (Vercel or a pulled .env.local), else local file."""
    url = os.environ.get("KV_REST_API_URL") or os.environ.get("UPSTASH_REDIS_REST_URL")
    token = os.environ.get("KV_REST_API_TOKEN") or os.environ.get("UPSTASH_REDIS_REST_TOKEN")
    if url and token and os.environ.get("NORTHSTAR_STORE", "auto") != "local":
        return UpstashStore(url, token)
    return FileStore()
