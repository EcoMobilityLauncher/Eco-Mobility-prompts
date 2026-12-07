"""Versioned local JSON integrity, separate from legacy IDs or proof authority."""

from __future__ import annotations

from copy import deepcopy
import hashlib
import hmac
import json
import math
import re
from typing import Any

INTEGRITY_SCHEMA = "eco-mobility-artifact.v1"
KINDS = ("design", "family", "export")
_TAG = "artifact_integrity"
_DIGEST = re.compile(r"sha256:[0-9a-f]{64}")


def _require_json(value: Any) -> None:
    # Avoid the stdlib's implicit conversion of integer keys and tuples to
    # strings and arrays: a receipt must bind the actual JSON data model.
    kind = type(value)
    if value is None or kind in (str, bool, int):
        return
    if kind is float and math.isfinite(value):
        return
    if kind is list:
        for item in value:
            _require_json(item)
        return
    if kind is dict:
        for key, item in value.items():
            if type(key) is not str:
                raise ValueError("Artifact object keys must be JSON strings.")
            _require_json(item)
        return
    raise ValueError("Artifact contains a value outside the finite JSON data model.")


def _content_digest(kind: str, body: dict[str, Any]) -> str:
    _require_json(body)
    envelope = {"schema": INTEGRITY_SCHEMA, "kind": kind, "payload": body}
    serialized = json.dumps(envelope, sort_keys=True, separators=(",", ":"),
                            ensure_ascii=False, allow_nan=False)
    return "sha256:" + hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def seal_artifact(kind: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Return a self-contained snapshot with a digest, without editing input."""
    if kind not in KINDS or _TAG in payload:
        raise ValueError("Invalid artifact kind or reserved integrity field.")
    snapshot = deepcopy(payload)
    snapshot[_TAG] = {"schema": INTEGRITY_SCHEMA, "kind": kind,
                      "digest": _content_digest(kind, snapshot)}
    return snapshot


def verify_artifact(value: Any, *, expected_digest: str | None = None,
                    expected_kind: str | None = None) -> bool:
    """Check canonical payload integrity, optionally against a separate receipt."""
    if type(value) is not dict:
        return False
    tag = value.get(_TAG)
    if type(tag) is not dict or set(tag) != {"schema", "kind", "digest"}:
        return False
    kind, digest = tag["kind"], tag["digest"]
    if (tag["schema"] != INTEGRITY_SCHEMA or kind not in KINDS
            or not isinstance(digest, str) or not _DIGEST.fullmatch(digest)):
        return False
    if expected_kind is not None and kind != expected_kind:
        return False
    if expected_digest is not None:
        if not isinstance(expected_digest, str) or not _DIGEST.fullmatch(expected_digest):
            return False
        if not hmac.compare_digest(expected_digest, digest):
            return False
    body = {key: item for key, item in value.items() if key != _TAG}
    try:
        actual = _content_digest(kind, body)
    except (TypeError, ValueError, RecursionError):
        return False
    return hmac.compare_digest(actual, digest)
