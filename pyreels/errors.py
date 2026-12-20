"""Structured exit codes and machine-readable CLI envelopes for PyReels 1.1."""
from __future__ import annotations

import json
import sys
from typing import Any

API_VERSION = "1.1"
SCHEMA_VERSION = "1.1"

EXIT_OK = 0
EXIT_INTERNAL = 1
EXIT_VALIDATION = 2
EXIT_IO = 3
EXIT_ENV = 4
EXIT_LINT = 5
EXIT_RENDER = 6

EXIT_CODES = {
    "OK": EXIT_OK,
    "INTERNAL": EXIT_INTERNAL,
    "VALIDATION": EXIT_VALIDATION,
    "IO": EXIT_IO,
    "ENV": EXIT_ENV,
    "LINT": EXIT_LINT,
    "RENDER": EXIT_RENDER,
}


class PyReelsError(Exception):
    """Base structured error that never leaks raw tracebacks to CLI users."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "INTERNAL_ERROR",
        exit_code: int = EXIT_INTERNAL,
        hint: str | None = None,
        details: Any = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.exit_code = exit_code
        self.hint = hint
        self.details = details

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "code": self.code,
            "message": self.message,
        }
        if self.hint:
            payload["hint"] = self.hint
        if self.details is not None:
            payload["details"] = self.details
        return payload


def envelope_ok(command: str, data: dict[str, Any]) -> dict[str, Any]:
    return {
        "tool": "pyreels",
        "api_version": API_VERSION,
        "schema_version": SCHEMA_VERSION,
        "command": command,
        "ok": True,
        **data,
    }


def envelope_error(command: str, err: PyReelsError) -> dict[str, Any]:
    return {
        "tool": "pyreels",
        "api_version": API_VERSION,
        "schema_version": SCHEMA_VERSION,
        "command": command,
        "ok": False,
        "exit_code": err.exit_code,
        "error": err.to_dict(),
    }


def emit_json(payload: dict[str, Any], *, stream=None) -> None:
    out = stream if stream is not None else sys.stdout
    out.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    out.flush()


def emit_error(command: str, err: PyReelsError, *, as_json: bool = True) -> int:
    if as_json:
        emit_json(envelope_error(command, err), stream=sys.stderr)
    else:
        sys.stderr.write(f"[{err.code}] {err.message}\n")
        if err.hint:
            sys.stderr.write(f"Hint: {err.hint}\n")
        sys.stderr.flush()
    return err.exit_code
