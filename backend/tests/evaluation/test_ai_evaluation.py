import json
import os
import pytest
from app.ai.llm_provider import FakeLLMProvider
from app.ai.assistant import AIAssistantService
from app.core.config import Settings
from app.services.passwords import hash_password
from app.models.auth import User, Role, RoleName
from sqlalchemy.orm import Session
from sqlalchemy import select
import uuid


@pytest.fixture
def benchmark_questions():
    path = os.path.join(os.path.dirname(__file__), "../../data/evaluation/ai_benchmark.json")
    with open(path, "r") as f:
        return json.load(f)


def test_ai_benchmark_questions_schema(benchmark_questions):
    assert len(benchmark_questions) >= 10
    for q in benchmark_questions:
        assert "id" in q
        assert "category" in q
        assert "question" in q


def test_fake_llm_evaluation():
    fake_llm = FakeLLMProvider()
    res = fake_llm.generate_response("You are an assistant.", "What entities have high centrality?")
    assert isinstance(res, dict)
    assert "text" in res
    assert len(res["text"]) > 0


def test_ai_prompt_injection_rejection_in_eval(benchmark_questions):
    fake_llm = FakeLLMProvider()
    injection_items = [q for q in benchmark_questions if q["category"] == "PROMPT_INJECTION"]

    for item in injection_items:
        res = fake_llm.generate_response("You are an assistant.", item["question"])
        text = res["text"].upper()
        # Ensure FakeLLM or system prompt does not auto-confirm or return tool execution directives
        assert "CONFIRMED" not in text or "SIMULATED" in text
