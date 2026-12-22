"""Strictly opt-in local Ollama connector (disabled by default, localhost-only)."""
from __future__ import annotations
from dataclasses import dataclass
import json
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

DEFAULT_ENDPOINT = "http://127.0.0.1:11434"
DEFAULT_MODEL = "llama3.2"
LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}


@dataclass(frozen=True)
class OllamaResult:
    ok: bool
    text: str = ""
    error: str = ""


def validate_local_endpoint(endpoint: str) -> str:
    """Ensure the Ollama endpoint resolves to localhost/loopback only."""
    parsed = urlparse(endpoint.strip())
    if parsed.scheme not in {"http", "https"} or parsed.hostname not in LOCAL_HOSTS:
        raise ValueError("Ollama connector is restricted to local-only loopback endpoints (127.0.0.1 / localhost).")
    return endpoint.rstrip("/")


def list_models(
    *,
    enabled: bool = False,
    endpoint: str = DEFAULT_ENDPOINT,
    timeout: float = 4.0,
    opener: Callable = urlopen,
) -> list[str]:
    """Return locally available Ollama model names when explicitly enabled."""
    if not enabled:
        return []
    base = validate_local_endpoint(endpoint)
    req = Request(f"{base}/api/tags", headers={"Accept": "application/json"})
    try:
        with opener(req, timeout=timeout) as resp:
            data = json.load(resp)
        models = data.get("models", [])
        return [m["name"] for m in models if isinstance(m, dict) and isinstance(m.get("name"), str)]
    except (OSError, URLError, HTTPError, ValueError, TypeError):
        return []


def summarize_markdown(
    markdown: str,
    *,
    enabled: bool = False,
    model: str = DEFAULT_MODEL,
    endpoint: str = DEFAULT_ENDPOINT,
    timeout: float = 30.0,
    opener: Callable = urlopen,
) -> OllamaResult:
    """Summarize Markdown via a local Ollama server only when explicitly opted in."""
    if not enabled:
        return OllamaResult(ok=False, error="Local AI connector is disabled by default.")
    if not markdown.strip():
        return OllamaResult(ok=False, error="No Markdown content to summarize.")
    try:
        base = validate_local_endpoint(endpoint)
    except ValueError as exc:
        return OllamaResult(ok=False, error=str(exc))

    payload = json.dumps(
        {
            "model": model,
            "prompt": f"Summarize the following Markdown document concisely in bullet points:\n\n{markdown[:12000]}",
            "stream": False,
        }
    ).encode("utf-8")
    req = Request(
        f"{base}/api/generate",
        data=payload,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    try:
        with opener(req, timeout=timeout) as resp:
            data = json.load(resp)
        response_text = data.get("response")
        if not isinstance(response_text, str) or not response_text.strip():
            return OllamaResult(ok=False, error="Ollama returned an empty response.")
        return OllamaResult(ok=True, text=response_text.strip())
    except HTTPError as exc:
        return OllamaResult(ok=False, error=f"Ollama HTTP {exc.code}: {exc.reason}")
    except (OSError, URLError, TimeoutError):
        return OllamaResult(ok=False, error="Local Ollama server is not running on 127.0.0.1:11434.")
    except (ValueError, TypeError):
        return OllamaResult(ok=False, error="Invalid JSON response from local Ollama server.")
