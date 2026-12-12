"""Regression tests for Case 5 and Case 7 dependency wiring."""

from unittest.mock import Mock

from agrivibe import dependencies


def test_chat_service_enables_both_extensions(monkeypatch):
    settings = dependencies.get_settings()

    model = Mock()
    fieldsat = Mock()

    monkeypatch.setattr(
        dependencies, "create_chat_model", Mock(return_value=model)
    )

    for name in (
        "build_weather_agent",
        "build_farm_context_agent",
        "build_fieldoracle_agent",
        "build_advisory_agent",
        "get_vector_store",
        "get_reranker",
        "get_observability",
        "openai_moderation",
    ):
        monkeypatch.setattr(dependencies, name, Mock())

    for name in (
        "specialist_guardrails",
        "advisory_guardrails",
        "orchestrator_guardrails",
        "prompt_tracing",
    ):
        monkeypatch.setattr(
            dependencies, name, Mock(return_value=[])
        )

    orchestrator_builder = Mock()

    monkeypatch.setattr(
        dependencies,
        "build_orchestrator",
        orchestrator_builder,
    )

    service = dependencies.build_chat_service(
        settings, fieldsat
    )

    # Case 5 must receive the clarification model.
    assert (
        orchestrator_builder.call_args.kwargs.get(
            "clarification_model"
        )
        is model
    )

    # Case 7 must receive the translation model.
    assert service.translation_model is model

    # ChatService must receive the constructed orchestrator.
    assert service.orchestrator is orchestrator_builder.return_value