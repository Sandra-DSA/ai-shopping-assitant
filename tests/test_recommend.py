#
# # SPDX-License-Identifier: Apache-2.0
# # Copyright (c) 2026 Data Science Academy Pvt. Ltd. (https://www.datascience.one)
# ##
"""
tests/test_recommend.py
-----------------------
Tests for the Recommend Agent.

Note:
- Provider functions are mocked to avoid real API calls.
- Tests cover provider selection, fallback, missing API keys,
  and failure handling.
- Live LLM API integration tests are outside the scope of unit tests.

Run with:
    pytest tests/test_recommend.py -v
"""

import pytest
from agents.recommend import (
    build_prompt,
    get_recommendation
)


# ── Sample data ───────────────────────────────────────────────────────────────

def make_product(name="Test Serum", store="Store A", price=499, score=82.5):
    return {
        "product_name": name,
        "brand": "TestBrand",
        "store": store,
        "price": price,
        "mrp": 599,
        "rating": 4.3,
        "review_count": 1200,
        "key_specs": "Volume: 30ml | Niacinamide 10%",
        "pros": "Effective, affordable",
        "cons": "May cause purging",
        "score": score,
    }


# ── Prompt builder ────────────────────────────────────────────────────────────

def test_build_prompt_contains_query():
    query = "best serum for oily skin"
    products = [make_product()]
    prompt = build_prompt(query, products)
    assert query in prompt, "Prompt should contain the user query"


def test_build_prompt_contains_product_name():
    products = [make_product(name="Minimalist Serum")]
    prompt = build_prompt("serum", products)
    assert "Minimalist Serum" in prompt, "Prompt should contain the product name"


def test_build_prompt_contains_price():
    products = [make_product(price=499)]
    prompt = build_prompt("serum", products)
    assert "499" in prompt, "Prompt should contain the product price"


def test_build_prompt_contains_store():
    products = [make_product(store="Store B")]
    prompt = build_prompt("serum", products)
    assert "Store B" in prompt, "Prompt should contain the store name"


def test_build_prompt_numbers_products():
    products = [make_product(name=f"Product {i}", store=f"Store {s}") for i, s in enumerate(["A","B","C"])]
    prompt = build_prompt("serum", products)
    assert "1." in prompt
    assert "2." in prompt
    assert "3." in prompt


# ── Empty input ───────────────────────────────────────────────────────────────

def test_get_recommendation_returns_message_for_empty_products():
    result = get_recommendation("serum", [])
    assert isinstance(result, str), "Should return a string"
    assert len(result) > 0, "Should return a non-empty message"

def test_get_recommendation_uses_gemini(monkeypatch):
    monkeypatch.setattr("agents.recommend.config.LLM_PROVIDER", "gemini")
    monkeypatch.setattr("agents.recommend.config.GEMINI_API_KEY", "test-gemini-key")
    monkeypatch.setattr("agents.recommend.config.OPENAI_API_KEY", "")
    monkeypatch.setattr("agents.recommend.config.ANTHROPIC_API_KEY", "")
    def mock_gemini(prompt):
        return "Gemini recommendation"

    monkeypatch.setattr(
        "agents.recommend._call_gemini",
        mock_gemini
    )

    result = get_recommendation("best serum", [make_product()])

    assert result == "Gemini recommendation"

def test_get_recommendation_falls_back_to_openai(monkeypatch):
    monkeypatch.setattr("agents.recommend.config.LLM_PROVIDER", "gemini")
    monkeypatch.setattr("agents.recommend.config.GEMINI_API_KEY", "test-gemini-key")
    monkeypatch.setattr("agents.recommend.config.OPENAI_API_KEY", "test-openai-key")
    monkeypatch.setattr("agents.recommend.config.ANTHROPIC_API_KEY", "")

    def mock_gemini(prompt):
        raise RuntimeError("Gemini API failed")

    def mock_openai(prompt):
        return "OpenAI recommendation"

    monkeypatch.setattr("agents.recommend._call_gemini", mock_gemini)
    monkeypatch.setattr("agents.recommend._call_openai", mock_openai)

    result = get_recommendation("best serum", [make_product()])

    assert result == "OpenAI recommendation"


def test_get_recommendation_uses_fallback_when_all_providers_fail(monkeypatch):
    monkeypatch.setattr("agents.recommend.config.LLM_PROVIDER", "gemini")
    monkeypatch.setattr("agents.recommend.config.GEMINI_API_KEY", "test-gemini-key")
    monkeypatch.setattr("agents.recommend.config.OPENAI_API_KEY", "test-openai-key")
    monkeypatch.setattr("agents.recommend.config.ANTHROPIC_API_KEY", "test-anthropic-key")

    def mock_failure(prompt):
        raise RuntimeError("Provider unavailable")

    monkeypatch.setattr("agents.recommend._call_gemini", mock_failure)
    monkeypatch.setattr("agents.recommend._call_openai", mock_failure)
    monkeypatch.setattr("agents.recommend._call_anthropic", mock_failure)

    result = get_recommendation("best serum", [make_product()])

    assert "Pipeline is working correctly" in result
    assert "Test Serum" in result
    assert "Store A" in result
    assert "499" in result


def test_get_recommendation_skips_providers_without_api_keys(monkeypatch):
    monkeypatch.setattr("agents.recommend.config.LLM_PROVIDER", "gemini")
    monkeypatch.setattr("agents.recommend.config.GEMINI_API_KEY", "test-gemini-key")
    monkeypatch.setattr("agents.recommend.config.OPENAI_API_KEY", "")
    monkeypatch.setattr("agents.recommend.config.ANTHROPIC_API_KEY", "")

    def mock_gemini(prompt):
        return "Gemini recommendation"

    def unexpected_provider_call(prompt):
        raise AssertionError("Provider without an API key should not be called")

    monkeypatch.setattr("agents.recommend._call_gemini", mock_gemini)
    monkeypatch.setattr("agents.recommend._call_openai", unexpected_provider_call)
    monkeypatch.setattr("agents.recommend._call_anthropic", unexpected_provider_call)

    result = get_recommendation("best serum", [make_product()])

    assert result == "Gemini recommendation"

def test_get_recommendation_rejects_invalid_provider(monkeypatch):
    monkeypatch.setattr(
        "agents.recommend.config.LLM_PROVIDER",
        "invalid"
    )

    with pytest.raises(ValueError, match="Unknown LLM_PROVIDER"):
        get_recommendation("best serum", [make_product()])


def test_get_recommendation_falls_back_to_anthropic(monkeypatch):
    monkeypatch.setattr("agents.recommend.config.LLM_PROVIDER", "gemini")
    monkeypatch.setattr("agents.recommend.config.GEMINI_API_KEY", "test-gemini-key")
    monkeypatch.setattr("agents.recommend.config.OPENAI_API_KEY", "test-openai-key")
    monkeypatch.setattr("agents.recommend.config.ANTHROPIC_API_KEY", "test-anthropic-key")

    calls = []

    def mock_gemini(prompt):
        calls.append("gemini")
        raise RuntimeError("Gemini unavailable")

    def mock_openai(prompt):
        calls.append("openai")
        raise RuntimeError("OpenAI unavailable")

    def mock_anthropic(prompt):
        calls.append("anthropic")
        return "Anthropic recommendation"

    monkeypatch.setattr("agents.recommend._call_gemini", mock_gemini)
    monkeypatch.setattr("agents.recommend._call_openai", mock_openai)
    monkeypatch.setattr("agents.recommend._call_anthropic", mock_anthropic)

    result = get_recommendation("best serum", [make_product()])

    assert result == "Anthropic recommendation"
    assert calls == ["gemini", "openai", "anthropic"]
