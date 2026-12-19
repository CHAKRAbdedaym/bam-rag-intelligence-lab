import json
from types import SimpleNamespace

import httpx
import httpx2
import pytest
from fastapi.testclient import TestClient
from google.genai.errors import ClientError

from app import db, main, services
from app.gemini_errors import EmptyGenerationError, generation_failure, report_generation_failure


def provider_error(code, status, details=None):
    return ClientError(
        code,
        {
            "error": {
                "code": code,
                "status": status,
                "message": "secret-key PROMPT CONFIDENTIEL",
                "details": details or [],
            }
        },
    )


@pytest.mark.parametrize(
    "exc,expected",
    [
        (provider_error(401, "UNAUTHENTICATED"), "GEMINI_AUTHENTICATION"),
        (
            provider_error(400, "INVALID_ARGUMENT", [{"reason": "API_KEY_INVALID"}]),
            "GEMINI_AUTHENTICATION",
        ),
        (provider_error(403, "PERMISSION_DENIED"), "GEMINI_PERMISSION_DENIED"),
        (provider_error(404, "NOT_FOUND"), "GEMINI_MODEL_UNAVAILABLE"),
        (provider_error(429, "RESOURCE_EXHAUSTED"), "GEMINI_QUOTA_EXHAUSTED"),
        (provider_error(400, "INVALID_ARGUMENT"), "GEMINI_INVALID_REQUEST"),
        (provider_error(503, "UNAVAILABLE"), "GEMINI_UNAVAILABLE"),
        (provider_error(504, "DEADLINE_EXCEEDED"), "GEMINI_TIMEOUT"),
        (httpx.ReadTimeout("secret-key"), "GEMINI_TIMEOUT"),
        (httpx2.ReadTimeout("secret-key"), "GEMINI_TIMEOUT"),
        (httpx2.ConnectError("secret-key"), "GEMINI_NETWORK_ERROR"),
        (httpx2.ProxyError("secret-key"), "GEMINI_PROXY_ERROR"),
        (httpx.ConnectError("secret-key"), "GEMINI_NETWORK_ERROR"),
        (httpx.ProxyError("secret-key"), "GEMINI_PROXY_ERROR"),
        (EmptyGenerationError(), "GEMINI_EMPTY_RESPONSE"),
        (RuntimeError("secret-key"), "GEMINI_STREAM_ERROR"),
    ],
)
def test_diagnostic_code_and_secret_redaction(exc, expected, caplog):
    result = report_generation_failure(exc)
    assert result["error_code"] == expected
    assert "secret-key" not in json.dumps(result) + caplog.text
    assert "PROMPT" not in json.dumps(result) + caplog.text
    assert expected in caplog.text


def test_chat_partial_failure_preserves_sources_without_persisting_answer(monkeypatch):
    conv = {"method": "fixed", "messages": []}
    saves = []
    monkeypatch.setenv("GEMINI_API_KEY", "fake-test-key")
    monkeypatch.setattr(db, "get", lambda _: conv)
    monkeypatch.setattr(db, "save", lambda *args: saves.append(args))
    monkeypatch.setattr(
        main,
        "search",
        lambda _: {
            "hits": [
                {
                    "id": "source-test",
                    "tokens": 5,
                    "source_text": "Texte source.",
                    "pdf_page_start": 21,
                }
            ],
            "latency_ms": 1,
        },
    )

    def interrupted(*args):
        yield SimpleNamespace(text="Début partiel")
        raise provider_error(429, "RESOURCE_EXHAUSTED")

    monkeypatch.setattr(services, "generate", interrupted)
    main.app.dependency_overrides[main.conversation_guard] = lambda: None
    try:
        response = TestClient(main.app).post(
            "/api/v1/conversations/test/messages", json={"question": "Question de contrôle"}
        )
    finally:
        main.app.dependency_overrides.clear()
    events = [json.loads(line) for line in response.text.splitlines()]
    assert events[0]["sources"]["hits"][0]["id"] == "source-test"
    assert events[1]["text"] == "Début partiel"
    assert events[2]["error_code"] == "GEMINI_QUOTA_EXHAUSTED"
    assert events[2]["provider_http_status"] == 429
    assert not any(e.get("done") for e in events)
    assert not saves and not conv["messages"]
    assert response.headers["cache-control"] == "no-store"


def test_comparison_keeps_retrieval_when_model_refused(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "fake-test-key")
    monkeypatch.setattr(
        services,
        "search",
        lambda *args: {"hits": [], "index": {"document_id": "d", "pages": 1268, "model": "e5"}},
    )
    monkeypatch.setattr(
        services, "answer", lambda *args: (_ for _ in ()).throw(provider_error(404, "NOT_FOUND"))
    )
    monkeypatch.setattr(db, "save", lambda *args: None)
    # Les scores annexes ne doivent pas solliciter PostgreSQL dans ce test fournisseur.
    monkeypatch.setattr(db, "listing", lambda kind: [])
    monkeypatch.setattr(db, "get", lambda key: None)
    response = TestClient(main.app).post(
        "/api/v1/comparisons", json={"question": "Question commune", "generate": True}
    )
    assert response.status_code == 200
    assert len(response.json()["results"]) == 4
    for result in response.json()["results"].values():
        assert result["generation_failure"]["error_code"] == "GEMINI_MODEL_UNAVAILABLE"
        assert result["hits"] == []


def test_generator_closes_client_on_provider_error(monkeypatch):
    from google import genai

    closed = []
    monkeypatch.setenv("GEMINI_API_KEY", "fake-test-key")
    monkeypatch.setattr(
        genai,
        "Client",
        lambda **kwargs: SimpleNamespace(
            models=SimpleNamespace(
                generate_content_stream=lambda **kw: (_ for _ in ()).throw(
                    provider_error(404, "NOT_FOUND")
                )
            ),
            close=lambda: closed.append(True),
        ),
    )
    with pytest.raises(ClientError):
        list(
            services.generate(
                "Question", [{"tokens": 5, "source_text": "Texte source.", "pdf_page_start": 21}]
            )
        )
    assert closed == [True]


def test_empty_generation_is_not_a_success(monkeypatch):
    from google import genai

    monkeypatch.setenv("GEMINI_API_KEY", "fake-test-key")
    monkeypatch.setattr(
        genai,
        "Client",
        lambda **kwargs: SimpleNamespace(
            models=SimpleNamespace(
                generate_content_stream=lambda **kw: iter([SimpleNamespace(text=None)])
            )
        ),
    )
    with pytest.raises(EmptyGenerationError):
        list(
            services.generate(
                "Question", [{"tokens": 5, "source_text": "Texte source.", "pdf_page_start": 21}]
            )
        )
    assert generation_failure(EmptyGenerationError()).error_code == "GEMINI_EMPTY_RESPONSE"
