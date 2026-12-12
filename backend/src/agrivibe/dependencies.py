
"""Wiring. Each function builds one object; FastAPI injects them into routes.

Everything is created once and reused (lru_cache). Tests replace these
functions with fakes through app.dependency_overrides.
"""

from functools import lru_cache

from fastapi import Request
from langchain_pinecone import PineconeVectorStore
from langfuse.langchain import CallbackHandler
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore

from agrivibe.agents.advisory import build_advisory_agent
from agrivibe.agents.advisory.prompts import SYSTEM_PROMPT as ADVISORY_PROMPT
from agrivibe.agents.farm_context import build_farm_context_agent
from agrivibe.agents.farm_context.prompts import SYSTEM_PROMPT as FARM_PROMPT
from agrivibe.agents.fieldoracle import build_fieldoracle_agent
from agrivibe.agents.fieldoracle.prompts import SYSTEM_PROMPT as KNOWLEDGE_PROMPT
from agrivibe.agents.orchestrator import build_orchestrator
from agrivibe.agents.orchestrator.prompts import SYSTEM_PROMPT as ORCHESTRATOR_PROMPT
from agrivibe.agents.weather import build_weather_agent
from agrivibe.agents.weather.prompts import SYSTEM_PROMPT as WEATHER_PROMPT
from agrivibe.config import Settings
from agrivibe.core.guardrails import (
    advisory_guardrails,
    openai_moderation,
    orchestrator_guardrails,
    specialist_guardrails,
)
from agrivibe.core.llm import create_chat_model
from agrivibe.core.mcp import FieldSat
from agrivibe.core.reranker import Reranker
from agrivibe.core.tracing import (
    Observability,
    create_observability,
    create_tracer,
    prompt_tracing,
)
from agrivibe.db.vectorstore import create_vector_store
from agrivibe.service.answering import AnswerService
from agrivibe.service.chatting import ChatService
from agrivibe.service.knowledge import KnowledgeService


@lru_cache
def get_settings() -> Settings:
    """Returns the application settings, loaded once."""

    return Settings()  # pyright: ignore[reportCallIssue]


@lru_cache
def get_vector_store() -> PineconeVectorStore:
    """Returns the shared Pinecone vector store."""

    return create_vector_store(get_settings())


@lru_cache
def get_reranker() -> Reranker | None:
    """Returns the shared cross-encoder or None."""

    settings = get_settings()

    if settings.reranker == "none":
        return None

    return Reranker(settings)


@lru_cache
def get_tracer() -> CallbackHandler | None:
    """Returns the shared Langfuse handler."""

    return create_tracer(get_settings())


@lru_cache
def get_observability() -> Observability | None:
    """Returns the shared Langfuse helper."""

    return create_observability(get_settings())


@lru_cache
def get_knowledge_service() -> KnowledgeService:
    """Returns the shared service that indexes and searches PDFs."""

    settings = get_settings()

    return KnowledgeService(
        get_vector_store(),
        settings.chunk_size,
        settings.chunk_overlap,
        get_reranker(),
    )


@lru_cache
def get_answer_service() -> AnswerService:
    """Returns the shared service that answers questions with RAG."""

    settings = get_settings()

    rag_agent = build_fieldoracle_agent(
        create_chat_model(settings),
        get_vector_store(),
        k=settings.search_k,
        checkpointer=InMemorySaver(),
        reranker=get_reranker(),
        middleware=prompt_tracing(
            settings,
            "agrivibe-knowledge",
            KNOWLEDGE_PROMPT,
        ),
    )

    return AnswerService(
        rag_agent,
        get_tracer(),
    )


def build_chat_service(
    settings: Settings,
    fieldsat: FieldSat,
) -> ChatService:
    """Builds the specialists and the orchestrator that calls them.

    Called once from the lifespan in main.py.
    """

    model = create_chat_model(settings)

    # Create one moderation function shared by the
    # orchestrator and the Case 7 language layer.
    moderate = (
        openai_moderation(
            settings.openai_api_key.get_secret_value(),
            settings.moderation_model,
        )
        if settings.guardrails and settings.moderation
        else None
    )

    # Existing specialist guardrails.
    specialist_guards = specialist_guardrails(settings)

    weather_agent = build_weather_agent(
        model,
        fieldsat,
        [
            *specialist_guards,
            *prompt_tracing(
                settings,
                "agrivibe-weather",
                fieldsat.prompt(WEATHER_PROMPT),
            ),
        ],
    )

    farm_context_agent = build_farm_context_agent(
        model,
        fieldsat,
        [
            *specialist_guards,
            *prompt_tracing(
                settings,
                "agrivibe-farm-context",
                fieldsat.prompt(FARM_PROMPT),
            ),
        ],
    )

    # Knowledge specialist starts fresh on each call.
    knowledge_agent = build_fieldoracle_agent(
        model,
        get_vector_store(),
        k=settings.search_k,
        reranker=get_reranker(),
        middleware=prompt_tracing(
            settings,
            "agrivibe-knowledge",
            KNOWLEDGE_PROMPT,
        ),
    )

    advisory_agent = build_advisory_agent(
        model,
        [
            *advisory_guardrails(settings),
            *prompt_tracing(
                settings,
                "agrivibe-advisory",
                ADVISORY_PROMPT,
            ),
        ],
    )

    # Existing orchestrator and in-memory conversation storage.
    orchestrator = build_orchestrator(
        model,
        fieldsat,
        weather_agent,
        farm_context_agent,
        knowledge_agent,
        advisory_agent,
        checkpointer=InMemorySaver(),
        store=InMemoryStore(),
        clarification_model=model,
        guardrails=[
            *orchestrator_guardrails(
                settings,
                moderate,
            ),
            *prompt_tracing(
                settings,
                "agrivibe-orchestrator",
                fieldsat.prompt(ORCHESTRATOR_PROMPT),
            ),
        ],
    )

    tags = [
        f"guardrails:{'on' if settings.guardrails else 'off'}"
    ]

    # Case 7: Inject the existing LLM and moderation function.
    return ChatService(
        orchestrator,
        observability=get_observability(),
        tags=tags,
        translation_model=model,
        moderate=moderate,
    )


def get_chat_service(request: Request) -> ChatService:
    """Returns the chat service the lifespan built at startup."""

    return request.app.state.chat_service
