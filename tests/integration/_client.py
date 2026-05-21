# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
"""Thin HTTP client wrapper for talking to the local Corrino server.

Uses ``urllib`` (stdlib) deliberately — integration tests must not pull in
new runtime deps that the production image doesn't already ship.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any


class CorrinoClient:
    """Minimal client for the endpoints we exercise in integration tests."""

    def __init__(self, host: str | None = None, token: str | None = None):
        self.host = (host or os.environ.get("CORRINO_HOST", "http://127.0.0.1:8000")).rstrip("/")
        token = token or os.environ.get("CORRINO_TOKEN", "")
        if not token:
            raise RuntimeError(
                "CORRINO_TOKEN env var is required. Generate one with `./manage.py drf_create_token <username>`."
            )
        self._headers = {
            "Authorization": f"Token {token}",
            "Content-Type": "application/json",
        }

    def _request(self, method: str, path: str, body: Any = None, timeout: float = 30):
        url = f"{self.host}{path}"
        data = json.dumps(body).encode() if body is not None else None
        # Integration-test HTTP client; only http(s) URLs are passed by the caller.
        req = urllib.request.Request(url, data=data, headers=self._headers, method=method)  # noqa: S310
        try:
            resp = urllib.request.urlopen(req, timeout=timeout)  # noqa: S310
            return resp.status, resp.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    def validate(self, recipe: dict) -> tuple[int, dict]:
        """POST /validate/ — returns (status_code, parsed_body)."""
        code, body = self._request("POST", "/validate/", recipe)
        try:
            parsed = json.loads(body) if body else {}
        except json.JSONDecodeError:
            parsed = {"raw": body}
        return code, parsed

    def list_deployment_groups(self) -> list[dict]:
        code, body = self._request("GET", "/deployment_groups/")
        if code != 200:
            raise RuntimeError(f"GET /deployment_groups/ returned {code}: {body[:200]}")
        return json.loads(body)

    def list_deployments(self) -> list[dict]:
        code, body = self._request("GET", "/deployment/")
        if code != 200:
            raise RuntimeError(f"GET /deployment/ returned {code}: {body[:200]}")
        return json.loads(body)

    def archive(self, deployment_uuid: str) -> int:
        code, _ = self._request("POST", "/archive/", {"deployment_uuid": deployment_uuid})
        return code
