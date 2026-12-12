import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

from langchain_core.messages import HumanMessage

from agrivibe.agents.orchestrator import clarification
from agrivibe.agents.orchestrator.clarification import (
    AskFirstMiddleware,
)

from agrivibe.agents.orchestrator.clarification import (
    ClarificationAssessment,
    missing_information,
    clarification_question,
    MAX_CLARIFICATIONS,
)


def test_decision_missing_field_and_problem():
    assessment = ClarificationAssessment(
        question_type="decision"
    )

    assert missing_information(assessment) == [
        "field", "problem"
    ]


def test_knowledge_requires_no_clarification():
    assessment = ClarificationAssessment(
        question_type="knowledge"
    )

    assert missing_information(assessment) == []


def test_field_state_requires_field():
    assessment = ClarificationAssessment(
        question_type="field_state"
    )

    assert missing_information(assessment) == ["field"]


def test_decision_with_field_missing_problem():
    assessment = ClarificationAssessment(
        question_type="decision",
        field="Minneriya",
    )

    assert missing_information(assessment) == ["problem"]


def test_complete_decision():
    assessment = ClarificationAssessment(
        question_type="decision",
        field="Minneriya",
        problem="leaf blast",
    )

    assert missing_information(assessment) == []


def test_saved_field_is_used():
    assessment = ClarificationAssessment(
        question_type="decision",
        problem="first top dressing",
    )

    assert missing_information(
        assessment,
        saved_field="SL-PADDY-MINNERIYA",
    ) == []


def test_saved_field_missing_problem():
    assessment = ClarificationAssessment(
        question_type="decision"
    )

    assert missing_information(
        assessment,
        saved_field="SL-PADDY-MINNERIYA",
    ) == ["problem"]


def test_field_clarification_question():
    assert clarification_question("field") == (
        "Which field are you asking about?"
    )


def test_problem_clarification_question():
    assert clarification_question("problem") == (
        "What problem are you trying to address?"
    )


def test_maximum_clarifications_setting():
    assert MAX_CLARIFICATIONS == 2


def make_runtime():
    return SimpleNamespace(
        store=None,
        context=SimpleNamespace(
            user_id="test-farmer"
        ),
    )

def test_middleware_stops_incomplete_request(monkeypatch):
    classifier = AsyncMock(
        return_value=ClarificationAssessment(
            question_type="decision"
        )
    )

    monkeypatch.setattr(  #monkeypatch temporarily replaces our real LLM classification function with a simulated one during testing.
        clarification,
        "assess_question",
        classifier,
    )

    middleware = AskFirstMiddleware(model=None)

    state = {
        "messages": [
            HumanMessage(content="Should I spray?")
        ]
    }

    result = asyncio.run(
        middleware.abefore_agent(
            state,
            make_runtime(),
        )
    )

    assert result["clarification_status"] == (
        "needs_clarification"
    )
    assert result["clarification_count"] == 1
    assert result["jump_to"] == "end"
    assert result["pending_request"] is not None

def test_middleware_continues_after_clarification(monkeypatch):
    classifier = AsyncMock(
        side_effect=[
            ClarificationAssessment(
                question_type="decision"
            ),
            ClarificationAssessment(
                question_type="decision",
                field="Minneriya",
            ),
            ClarificationAssessment(
                question_type="decision",
                field="Minneriya",
                problem="leaf blast",
            ),
        ]
    )

    monkeypatch.setattr(
        clarification,
        "assess_question",
        classifier,
    )

    middleware = AskFirstMiddleware(model=None)
    runtime = make_runtime()
    state = {}

    for message in [
        "Should I spray?",
        "Minneriya",
        "Leaf blast",
    ]:
        state["messages"] = [
            HumanMessage(content=message)
        ]

        result = asyncio.run(
            middleware.abefore_agent(state, runtime)
        )

        if message != "Leaf blast":
            assert result["clarification_status"] == (
                "needs_clarification"
            )
            assert result["jump_to"] == "end"

        state.update(result)

    assert result["clarification_status"] == "answered"
    assert result["clarification_count"] == 0
    assert result["pending_request"] is None
    assert "jump_to" not in result

    second_request = classifier.call_args_list[1].args[1]
    third_request = classifier.call_args_list[2].args[1]

    assert "Should I spray?" in second_request
    assert "Minneriya" in third_request

def test_middleware_enforces_clarification_limit(monkeypatch):
    classifier = AsyncMock(
        return_value=ClarificationAssessment(
            question_type="decision"
        )
    )

    monkeypatch.setattr(
        clarification,
        "assess_question",
        classifier,
    )

    middleware = AskFirstMiddleware(model=None)
    runtime = make_runtime()
    state = {}

    for attempt in range(3):
        state["messages"] = [
            HumanMessage(content="I don't know")
        ]

        result = asyncio.run(
            middleware.abefore_agent(state, runtime)
        )

        if attempt < 2:
            assert result["clarification_status"] == (
                "needs_clarification"
            )
            assert result["clarification_count"] == attempt + 1

        state.update(result)

    assert result["clarification_status"] == "answered"
    assert result["clarification_count"] == 0
    assert result["pending_request"] is None
    assert result["jump_to"] == "end"
    assert "not have enough information" in (
        result["messages"][0].text
    )