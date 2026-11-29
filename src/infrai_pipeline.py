"""Small, envelope-aware clients for the OCR and vector steps."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from typing import Any

from openai import OpenAI


class InfraiError(RuntimeError):
    """A business response represented by an unsuccessful Infrai envelope."""

    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiPipeline:
    def __init__(self, api_key: str | None = None, base_url: str = "https://api.infrai.cc") -> None:
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url.rstrip("/")
        self.embedding_client = OpenAI(api_key=self.api_key, base_url="https://api.infrai.cc/v1")

    def _request(self, method: str, path: str, body: dict[str, Any]) -> Any:
        payload = json.dumps(body).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}{path}",
            data=payload,
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            method=method,
        )
        for attempt in range(3):
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    status = response.status
                    raw = response.read().decode("utf-8")
                    retry_after = response.headers.get("Retry-After")
            except urllib.error.HTTPError as error:
                status = error.code
                raw = error.read().decode("utf-8")
                retry_after = error.headers.get("Retry-After")
            except urllib.error.URLError as error:
                raise RuntimeError(f"Infrai transport error: {error.reason}") from error
            envelope = json.loads(raw)
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(str(error.get("code", "business response")), error, status)
            if status == 429 and attempt < 2:
                delay = float(retry_after) if retry_after else 2**attempt
                time.sleep(delay)
                continue
            return envelope.get("data")
        raise RuntimeError("Infrai request retry limit reached")

    def ocr(self, pdf: str, lang: str = "eng", quality: str = "balanced") -> Any:
        return self._request("POST", "/v1/pdf/ocr", {"pdf": pdf, "lang": lang, "quality": quality})

    def embed(self, text: str) -> list[float]:
        result = self.embedding_client.embeddings.create(input=text, model="text-embedding-3-small")
        return list(result.data[0].embedding)

    def upsert(self, collection: str, vector: list[float], record_id: str, text: str) -> Any:
        return self._request(
            "POST",
            "/v1/vector/upsert",
            {"collection": collection, "vectors": [{"id": record_id, "values": vector, "metadata": {"text": text}}]},
        )

    def query(self, collection: str, vector: list[float], top_k: int = 3) -> Any:
        return self._request(
            "POST",
            "/v1/vector/query",
            {"collection": collection, "embedding": vector, "top_k": top_k, "filter": {}, "include_metadata": True},
        )
