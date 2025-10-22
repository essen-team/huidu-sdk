import asyncio
from typing import Dict, Callable, Any, Optional
from ..return_codes import ErrorCode


class TcpQueue:
    """Queue for managing TCP requests with timeout support."""

    def __init__(self):
        self._queue: Dict[str, Dict[str, Any]] = {}

    def push(self, cmd: str, reject: Callable, resolve: Callable, timeout: float = 2.0) -> None:
        """
        Add a command to the queue with timeout.

        Args:
            cmd: Command identifier
            reject: Function to call on error
            resolve: Function to call on success
            timeout: Timeout in seconds (default: 2.0)
        """
        if cmd in self._queue:
            reject(ErrorCode.REQUEST_PENDING)
            return

        # Create timeout task
        async def timeout_task():
            await asyncio.sleep(timeout)
            self.read(cmd)
            reject(Exception(ErrorCode.RESPONSE_TIMEOUT))

        timeout_handle = asyncio.create_task(timeout_task())

        self._queue[cmd] = {
            "reject": reject,
            "resolve": resolve,
            "timeout": timeout_handle
        }

    def read(self, cmd: str) -> Optional[Dict[str, Any]]:
        """
        Read and remove a command from the queue.

        Args:
            cmd: Command identifier

        Returns:
            Queue entry dict with 'reject' and 'resolve' functions, or None
        """
        if cmd in self._queue:
            entry = self._queue[cmd]
            entry["timeout"].cancel()
            del self._queue[cmd]
            return entry

        return None

    def print(self) -> str:
        """Return JSON string of queue keys."""
        import json
        return json.dumps(list(self._queue.keys()))

    def exist(self, key: str) -> bool:
        """Check if a key exists in the queue."""
        return key in self._queue
