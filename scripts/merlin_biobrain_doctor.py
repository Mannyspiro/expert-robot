#!/usr/bin/env python3
"""Read-only, sanitized Merlin Studio status diagnostic.

Run on the same host as Studio: python3 merlin_biobrain_doctor.py --port 18771.
The only live request is GET http://127.0.0.1:<port>/api/status. No model probe,
chat, private conversation, runner, credential file, restart or mutation is used.
Raw status may contain a session token: only explicit diagnostic categories and
booleans leave this script. Do not replace this output with a raw status dump.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from http.client import HTTPConnection, HTTPException
import json
from pathlib import Path
import sys

MAX_STATUS_BYTES = 1024 * 1024


class DiagnosticError(RuntimeError):
    """Only fixed non-secret diagnostic categories are returned to the caller."""


def _boolean(value):
    return value if type(value) is bool else None


def summarize_status(status):
    """Project status onto a fixed schema, never echo arbitrary string fields.

    Binary-unavailable interpretation is grounded in the hosted engine's
    _start_core implementation at Expert Robot revision
    7c4854d574dcf875e495cd32a16c4be62ff41fb6. It is a startup observation;
    this function does not establish the host's current file state.
    """
    if not isinstance(status, dict):
        raise DiagnosticError("invalid_status_shape")
    core = status.get("core_runtime")
    model = status.get("model")
    core = core if isinstance(core, dict) else {}
    model = model if isinstance(model, dict) else {}
    available = _boolean(core.get("available"))
    healthy = _boolean(core.get("healthy"))
    error = core.get("error")
    error = error[:300].lower() if isinstance(error, str) else ""
    if healthy is True:
        category = "core_protocol_healthy_at_startup"
    elif available is False:
        category = "core_binary_unavailable_at_startup"
    elif available is True:
        if any(term in error for term in ("timed out", "timeout", "deadline")):
            category = "core_startup_timeout"
        elif any(term in error for term in ("permission denied", "access is denied", "not executable")):
            category = "core_execution_permission_error"
        elif any(term in error for term in ("exec format", "bad cpu type", "wrong architecture")):
            category = "core_executable_format_error"
        elif "core reference response differs" in error:
            category = "core_protocol_response_mismatch"
        elif any(term in error for term in ("no module named", "importerror")):
            category = "core_python_dependency_missing"
        elif any(term in error for term in ("no such file or directory", "cannot find the file")):
            category = "core_execution_dependency_missing"
        else:
            category = "core_startup_failure_unspecified"
    else:
        category = "core_detail_not_exposed"
    return {
        "schema": "merlin-readonly-health/1",
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "status_only_no_mutation",
        "studio_ready": _boolean(status.get("ready", status.get("studio_ready"))),
        "text_chat_available": _boolean(status.get("plugin_text_chat", status.get("text_chat_available"))),
        "core_available_at_startup": available,
        "core_healthy_at_startup": healthy,
        "core_category": category,
        "model_configured": _boolean(model.get("configured", status.get("model_configured"))),
        "model_reachable_last_probe": _boolean(model.get("reachable", status.get("model_reachable_last_studio_probe"))),
        "model_probe_age": "not_exposed_by_this_status_schema",
        "live_inference_tested": False,
        "current_binary_filesystem_checked": False,
        "titan_qualification_assessed": False,
    }


def read_status(port, *, timeout=5, connection_factory=HTTPConnection):
    if type(port) is not int or not 1 <= port <= 65535:
        raise DiagnosticError("invalid_loopback_port")
    if type(timeout) not in (int, float) or not 0 < timeout <= 10:
        raise DiagnosticError("invalid_timeout")
    connection = connection_factory("127.0.0.1", port, timeout=timeout)
    try:
        connection.request("GET", "/api/status", headers={"Accept": "application/json"})
        response = connection.getresponse()
        if response.status != 200:
            # No redirects, response bodies, Location headers, or error text.
            raise DiagnosticError("studio_status_http_error")
        content = response.read(MAX_STATUS_BYTES + 1)
        if len(content) > MAX_STATUS_BYTES:
            raise DiagnosticError("studio_status_exceeds_byte_limit")
        try:
            value = json.loads(content)
        except (ValueError, UnicodeError, RecursionError):
            raise DiagnosticError("studio_status_invalid_json") from None
        return summarize_status(value)
    except DiagnosticError:
        raise
    except (OSError, HTTPException, ValueError):
        raise DiagnosticError("studio_loopback_unreachable_or_unusable") from None
    finally:
        connection.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=18771,
                        help="Existing loopback Studio port; default 18771")
    parser.add_argument("--status-json", type=Path,
                        help="Classify a bounded local synthetic status fixture instead of making a request")
    args = parser.parse_args(argv)
    try:
        if args.status_json is not None:
            # Fixture input is bounded and never echoed. For real diagnostics,
            # prefer direct loopback reads rather than saving raw token-bearing status.
            with args.status_json.open("rb") as stream:
                data = stream.read(MAX_STATUS_BYTES + 1)
            if len(data) > MAX_STATUS_BYTES:
                raise DiagnosticError("status_fixture_exceeds_byte_limit")
            try:
                value = json.loads(data)
            except (ValueError, UnicodeError, RecursionError):
                raise DiagnosticError("status_fixture_invalid_json") from None
            result = summarize_status(value)
        else:
            result = read_status(args.port)
    except (DiagnosticError, OSError):
        # Catch only controlled classes; never print exception or path text.
        result = {"schema": "merlin-readonly-health/1", "scope": "status_only_no_mutation",
                  "diagnostic": "status_unavailable_or_invalid", "live_inference_tested": False}
        print(json.dumps(result, indent=2))
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
