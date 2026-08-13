"""Small standard-library OpenRouter client used by the thesis probe."""

from __future__ import annotations

import json
import time
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


BASE_URL = "https://openrouter.ai/api/v1"


class OpenRouterClient:
    def __init__(self, api_key: str, *, timeout: float = 120.0) -> None:
        if not api_key:
            raise ValueError("api_key cannot be empty")
        self.api_key = api_key
        self.timeout = timeout

    @property
    def headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-OpenRouter-Title": "Token Ticker Block 0.5 probe",
        }

    def complete(self, model_id: str, prompt: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/chat/completions",
            body={
                "model": model_id,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0,
            },
        )

    def generation(self, generation_id: str) -> dict[str, Any]:
        """Poll the generation record because it can lag the completion."""

        path = f"/generation?{urlencode({'id': generation_id})}"
        for attempt in range(6):
            if attempt:
                time.sleep(1.5 * attempt)
            try:
                payload = self._request("GET", path)
            except HTTPError as exc:
                if exc.code == 404:
                    continue
                raise
            return payload.get("data", payload)
        raise RuntimeError(f"generation record {generation_id!r} did not become available")

    def models(self) -> list[dict[str, Any]]:
        payload = self._request("GET", "/models")
        models = payload.get("data")
        if not isinstance(models, list):
            raise ValueError("OpenRouter models response did not contain a data list")
        return models

    def _request(
        self,
        method: str,
        path: str,
        *,
        body: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        data = None if body is None else json.dumps(body).encode("utf-8")
        request = Request(
            f"{BASE_URL}{path}",
            data=data,
            headers=self.headers,
            method=method,
        )
        with urlopen(request, timeout=self.timeout) as response:
            payload = json.load(response)
        if not isinstance(payload, dict):
            raise ValueError("OpenRouter returned a non-object JSON response")
        return payload
