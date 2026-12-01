import asyncio
import sys
from types import SimpleNamespace
from pathlib import Path

import pytest

AI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AI))
from service import gemini_vision


@pytest.mark.parametrize(
    ("api_key", "expected_provider", "expected_kwargs"),
    [
        ("AQ.test-key", "gemini_api", {"api_key": "AQ.test-key"}),
        ("AIza-test-key", "gemini_api", {"api_key": "AIza-test-key"}),
    ],
)
def test_create_client_selects_key_mode_without_project_or_location(
    monkeypatch, api_key, expected_provider, expected_kwargs
):
    calls = []

    def fake_client(**kwargs):
        calls.append(kwargs)
        return object()

    monkeypatch.setattr(gemini_vision.genai, "Client", fake_client)
    client, provider = gemini_vision.create_client(api_key)

    assert client is not None
    assert provider == expected_provider
    assert calls == [expected_kwargs]


def test_create_client_with_vertex_flag(monkeypatch):
    calls = []

    def fake_client(**kwargs):
        calls.append(kwargs)
        return object()

    monkeypatch.setenv("GEMINI_USE_VERTEX", "true")
    monkeypatch.setattr(gemini_vision.genai, "Client", fake_client)
    client, provider = gemini_vision.create_client("AQ.test-key")

    assert client is not None
    assert provider == "vertex_ai_express"
    assert calls == [{"vertexai": True, "api_key": "AQ.test-key"}]


@pytest.mark.parametrize("api_key", ["", "invalid-key"])
def test_create_client_rejects_missing_or_unsupported_key(api_key):
    with pytest.raises(gemini_vision.GeminiConfigurationError):
        gemini_vision.create_client(api_key)


def test_analyze_image_uses_structured_json_and_validates_response():
    response_text = (
        '{"is_food":true,"food_name":"Nasi Kuning","confidence":91,'
        '"description":"Nasi kuning dengan lauk merah terlihat.",'
        '"estimated_calories":"450 - 550 kkal"}'
    )
    calls = {}

    class Models:
        async def generate_content(self, **kwargs):
            calls.update(kwargs)
            return SimpleNamespace(text=response_text)

    client = SimpleNamespace(aio=SimpleNamespace(models=Models()))
    result = asyncio.run(
        gemini_vision.analyze_image(client, b"image bytes", "image/jpeg")
    )

    assert result.food_name == "Nasi Kuning"
    assert result.confidence == 91
    assert calls["model"] == gemini_vision.get_model_name()
    assert calls["config"].response_mime_type == "application/json"
    assert calls["config"].response_schema is gemini_vision.FoodAnalysis


def test_analyze_image_maps_provider_rate_limit_to_localized_error(monkeypatch):
    class FakeAPIError(Exception):
        code = 429

    class Models:
        async def generate_content(self, **_kwargs):
            raise FakeAPIError("rate limited")

    monkeypatch.setattr(gemini_vision.errors, "APIError", FakeAPIError)
    client = SimpleNamespace(aio=SimpleNamespace(models=Models()))

    with pytest.raises(gemini_vision.GeminiRateLimitError, match="Kuota Gemini"):
        asyncio.run(
            gemini_vision.analyze_image(client, b"image bytes", "image/jpeg")
        )


def test_analyze_image_preserves_provider_403_without_exposing_key(monkeypatch):
    class FakeAPIError(Exception):
        code = 403
        message = "Vertex AI API disabled for project 123456; AQ.unit-test-secret rejected."

    class Models:
        async def generate_content(self, **_kwargs):
            raise FakeAPIError()

    monkeypatch.setenv("GEMINI_API_KEY", "AQ.unit-test-secret")
    monkeypatch.setattr(gemini_vision.errors, "APIError", FakeAPIError)
    client = SimpleNamespace(aio=SimpleNamespace(models=Models()))

    with pytest.raises(gemini_vision.GeminiProviderError) as exc_info:
        asyncio.run(
            gemini_vision.analyze_image(client, b"image bytes", "image/jpeg")
        )

    message = str(exc_info.value)
    assert "HTTP 403" in message
    assert "Vertex AI API disabled" in message
    assert "[configured project]" in message
    assert "[REDACTED]" in message
    assert "AQ.unit-test-secret" not in message
