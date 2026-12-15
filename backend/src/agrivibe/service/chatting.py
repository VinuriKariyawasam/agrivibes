
from collections.abc import Awaitable, Callable
from uuid import uuid4

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage

from agrivibe.agents.orchestrator.memory import FarmerContext
from agrivibe.core.guardrails import (
    REFUSAL,
    record,
    redact_phones,
    start_recording,
)
from agrivibe.core.language import (
    detect_language,
    translate_answer,
    translate_input,
)
from agrivibe.core.tracing import Observability, run_config
from agrivibe.models.chat import ChatResponse
from agrivibe.service.answering import current_turn


def tools_called(messages: list[BaseMessage]) -> list[str]:
    """Lists the tools the orchestrator called, in order.

    Args:
        messages: The orchestrator's messages for one turn.

    Returns:
        The tool names. A specialist's own tool calls are not here:
        they stay inside the specialist's run.
    """

    return [
        call["name"]
        for message in messages
        if isinstance(message, AIMessage)
        for call in message.tool_calls
    ]


class ChatService:
    """Runs the farmer's messages through the orchestrator."""

    def __init__(
        self,
        orchestrator,
        tracer: BaseCallbackHandler | None = None,
        observability: Observability | None = None,
        tags: list[str] | None = None,
        translation_model: BaseChatModel | None = None,
        moderate: Callable[[str], Awaitable[bool]] | None = None,
    ):
        """Initializes the service.

        Args:
            orchestrator: The agent built by build_orchestrator.
            tracer: A callback handler used for tracing.
            observability: Langfuse per-turn tracing.
            tags: Tags attached to every trace.
            translation_model: LLM used for language translation.
            moderate: Moderation function used before translation.
        """

        self.orchestrator = orchestrator
        self.tracer = tracer
        self.observability = observability
        self.tags = tags or []
        self.translation_model = translation_model
        self.moderate = moderate

    async def chat(
        self,
        message: str,
        user_id: str,
        thread_id: str | None = None,
    ) -> ChatResponse:
        """Sends one message to the orchestrator and returns its reply."""

        thread_id = thread_id or str(uuid4())
        trace_id, tracer = None, self.tracer

        if self.observability is not None:
            trace_id, tracer = self.observability.new_trace()

        events = start_recording()

        # Case 7: Detect the language of the current message.
        language = detect_language(message)

        config = run_config(
            "chat",
            thread_id,
            tracer,
            user_id,
            self.tags,
        )

        agent_message = message

        # Case 7: Translate Sinhala input before agent routing.
        if language == "si":
            failure = None

            # Protect personal information before translation.
            agent_message = redact_phones(message)

            try:
                # Check the original input before calling the LLM.
                if (
                    self.moderate is not None
                    and await self.moderate(agent_message)
                ):
                    record(
                        "input_flagged",
                        "Sinhala input flagged before translation",
                    )
                    failure = REFUSAL

                if failure is None:
                    if self.translation_model is None:
                        raise ValueError(
                            "Translation model unavailable"
                        )

                    agent_message = await translate_input(
                        self.translation_model,
                        agent_message,
                        config=config,
                    )

                    agent_message = redact_phones(agent_message)

            except Exception:  # noqa: BLE001 - fail safely on translation or moderation errors
                record(
                    "translation_input_failed",
                    "Unable to process Sinhala input safely",
                )

                failure = (
                    "Unable to translate your message safely. "
                    "Please try again or ask in English."
                )

            # Stop the request if input translation or moderation fails.
            if failure is not None:
                if (
                    self.observability is not None
                    and trace_id is not None
                ):
                    self.observability.record_events(
                        trace_id,
                        events,
                    )

                return ChatResponse(
                    message=message,
                    user_id=user_id,
                    thread_id=thread_id,
                    answer=failure,
                    status="answered",
                    language=language,
                    tools_called=[],
                    requirements=None,
                    findings={},
                    trace_id=trace_id,
                    guardrails=sorted(
                        {name for name, _ in events}
                    ),
                )

        # Existing orchestrator workflow, including Case 5.
        result = await self.orchestrator.ainvoke(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": agent_message,
                    }
                ],
                "findings": {},
                "clarification_status": "answered",
            },
            config,
            context=FarmerContext(user_id=user_id),
        )

        answer = result["messages"][-1].text

        # Case 7: Translate the final answer or clarification.
        if (
            language == "si"
            and self.translation_model is not None
            and not any(
                name == "input_flagged"
                for name, _ in events
            )
        ):
            answer = await translate_answer(
                self.translation_model,
                redact_phones(answer),
                config=config,
            )

            answer = redact_phones(answer)

        # Record guardrail and translation events.
        if self.observability is not None and trace_id is not None:
            self.observability.record_events(
                trace_id,
                events,
            )

        return ChatResponse(
            message=message,
            user_id=user_id,
            thread_id=thread_id,
            answer=answer,
            status=result.get(
                "clarification_status",
                "answered",
            ),
            language=language,
            tools_called=tools_called(
                current_turn(result["messages"])
            ),
            requirements=result.get("requirements"),
            findings=result.get("findings") or {},
            trace_id=trace_id,
            guardrails=sorted(
                {name for name, _ in events}
            ),
        )
