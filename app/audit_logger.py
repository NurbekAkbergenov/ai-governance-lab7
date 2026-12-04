"""Append allowlisted governance events without accepting free-text log fields."""

import json
import os
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from threading import Lock
from uuid import UUID


class Event(str, Enum):
    RECEIVED = "user_request_received"
    MASKED = "pii_masked"
    REVIEW = "human_review_requested"
    AI_REPLY = "ai_response_generated"
    DEMO_REPLY = "demo_response_generated"
    CONTROL = "governance_control_triggered"
    MODEL_ERROR = "model_error"


class Control(str, Enum):
    INPUT = "input_masking"
    HISTORY = "history_masking"
    OUTPUT = "output_masking"
    REVIEW = "human_review"


class AuditUnavailable(Exception):
    """The turn cannot be released because the audit trail is unavailable."""


_WRITE_LOCK = Lock()


def _open_private(path: str, flags: int) -> int:
    return os.open(path, flags, 0o600)


class AuditLogger:
    def __init__(self, path: Path):
        self.path = path

    def record(self, event: Event, request_id: UUID, control: Control | None = None) -> None:
        if not isinstance(event, Event) or not isinstance(request_id, UUID):
            raise TypeError("Expected an event and a UUID.")
        if control is not None and not isinstance(control, Control):
            raise TypeError("Expected an allowlisted control.")
        data = {
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "request_id": str(request_id),
            "event_type": event.value,
        }
        if control is not None:
            data["control"] = control.value

        line = json.dumps(data) + "\n"
        try:
            with _WRITE_LOCK:
                self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                with open(self.path, "a", encoding="utf-8", opener=_open_private) as log:
                    log.write(line)
        except OSError:
            raise AuditUnavailable() from None
