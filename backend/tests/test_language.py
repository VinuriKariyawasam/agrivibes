
from unittest.mock import AsyncMock

import pytest
from langchain_core.messages import AIMessage

from agrivibe.core.language import (
    detect_language,
    load_glossary,
    preserves_critical_values,
    translate_answer,
    translate_input,
)


@pytest.fixture
def anyio_backend():
    return "asyncio"
# Language detection tests

def test_detect_english():
    assert detect_language("Should I spray?") == "en"


def test_detect_sinhala():
    assert detect_language("මම පොහොර යොදන්නද?") == "si"


def test_detect_mixed_language():
    assert detect_language("මගේ Minneriya කුඹුර") == "si"


def test_default_language():
    assert detect_language("12345") == "en"


# Glossary tests

def test_glossary_has_ten_terms():
    glossary = load_glossary()
    assert len(glossary) >= 10


def test_glossary_contains_urea():
    glossary = load_glossary()
    assert glossary["urea"] == "යූරියා"


# Critical value validation tests

def test_preserve_numbers():
    assert preserves_critical_values(
        "95.0 mm in 7 days",
        "දින 7කදී 95.0 mm",
    )


def test_reject_changed_number():
    assert not preserves_critical_values(
        "Apply 50 kg",
        "150 kg යොදන්න",
    )


def test_preserve_field_id():
    assert preserves_critical_values(
        "Field SL-PADDY-MINNERIYA",
        "SL-PADDY-MINNERIYA කුඹුර",
    )


def test_reject_changed_field_id():
    assert not preserves_critical_values(
        "SL-PADDY-MINNERIYA",
        "SL-PADDY-KALA-WEWA",
    )


def test_reject_missing_number():
    assert not preserves_critical_values(
        "50 kg in 7 days",
        "50 kg යොදන්න",
    )


def test_reject_added_number():
    assert not preserves_critical_values(
        "Apply 50 kg",
        "50 kg දින 7කදී යොදන්න",
    )


def test_reject_missing_repeated_number():
    assert not preserves_critical_values(
        "50 kg and 50 mm",
        "50 kg",
    )


# Translation tests using a fake LLM

@pytest.mark.anyio
async def test_translate_sinhala_input():
    model = AsyncMock()

    model.ainvoke.return_value = AIMessage(
        content="Should I apply fertiliser?"
    )

    result = await translate_input(
        model,
        "මම පොහොර යොදන්නද?",
    )

    assert result == "Should I apply fertiliser?"


@pytest.mark.anyio
async def test_reject_invalid_input_translation():
    model = AsyncMock()

    model.ainvoke.return_value = AIMessage(
        content="Should I apply 150 kg?"
    )

    with pytest.raises(ValueError):
        await translate_input(
            model,
            "මම 50 kg යොදන්නද?",
        )


@pytest.mark.anyio
async def test_translate_english_answer():
    model = AsyncMock()

    model.ainvoke.return_value = AIMessage(
        content="දින 7කදී 95.0 mm වර්ෂාපතනයක් ලැබී ඇත."
    )

    result = await translate_answer(
        model,
        "95.0 mm of rain was received in 7 days.",
    )

    assert detect_language(result) == "si"
    assert "95.0" in result
    assert "7" in result


@pytest.mark.anyio
async def test_fallback_when_number_changes():
    model = AsyncMock()

    model.ainvoke.return_value = AIMessage(
        content="150 kg යොදන්න"
    )

    original = "Apply 50 kg"

    result = await translate_answer(
        model,
        original,
    )

    assert result.startswith(original)
    assert "could not be verified" in result


@pytest.mark.anyio
async def test_fallback_when_field_id_changes():
    model = AsyncMock()

    model.ainvoke.return_value = AIMessage(
        content="SL-PADDY-KALA-WEWA කුඹුර"
    )

    original = "Field SL-PADDY-MINNERIYA"

    result = await translate_answer(
        model,
        original,
    )

    assert result.startswith(original)
    assert "could not be verified" in result


@pytest.mark.anyio
async def test_fallback_when_translation_fails():
    model = AsyncMock()

    model.ainvoke.side_effect = RuntimeError(
        "Translation service unavailable"
    )

    original = "Rainfall was 95.0 mm."

    result = await translate_answer(
        model,
        original,
    )

    assert result.startswith(original)
    assert "could not be verified" in result


@pytest.mark.anyio
async def test_fallback_when_answer_remains_english():
    model = AsyncMock()

    original = "Rainfall was 95.0 mm."

    model.ainvoke.return_value = AIMessage(
        content=original
    )

    result = await translate_answer(
        model,
        original,
    )

    assert result.startswith(original)
    assert "could not be verified" in result
