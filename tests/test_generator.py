"""Tests for the offline quiz and flashcard generator."""

import pytest

from quizforge.generator import generate_flashcards, generate_mcqs


def test_generate_flashcards_preserves_order_and_strips_whitespace():
    material = {"  What is Python? ": " A programming language. ", "2 + 2?": "4"}

    assert generate_flashcards(material) == [
        {"front": "What is Python?", "back": "A programming language."},
        {"front": "2 + 2?", "back": "4"},
    ]


def test_generate_flashcards_empty_input_returns_empty_list():
    assert generate_flashcards({}) == []


@pytest.mark.parametrize("material", [None, [], "not a mapping"])
def test_generator_rejects_non_mapping_input(material):
    with pytest.raises(TypeError, match="mapping"):
        generate_flashcards(material)


@pytest.mark.parametrize("material", [{"": "answer"}, {"question": "  "}])
def test_generator_rejects_blank_prompt_or_answer(material):
    with pytest.raises(ValueError, match="cannot be empty"):
        generate_flashcards(material)


def test_generate_mcqs_uses_only_supplied_answers_and_reproducible_options():
    material = {
        "What is the capital of France?": "Paris",
        "What is the capital of Japan?": "Tokyo",
        "What is the capital of Italy?": "Rome",
        "What is the capital of Canada?": "Ottawa",
        "What is the capital of Peru?": "Lima",
    }

    first = generate_mcqs(material, seed=17)
    second = generate_mcqs(material, seed=17)

    assert first == second
    assert len(first) == len(material)
    for item in first:
        assert set(item) == {"question", "options", "answer"}
        assert len(item["options"]) == 4
        assert len(set(item["options"])) == 4
        assert item["answer"] in item["options"]
        assert item["answer"] == material[item["question"]]


def test_generate_mcqs_limits_count_and_option_count_for_small_material():
    material = {"First?": "One", "Second?": "Two", "Third?": "Three"}

    questions = generate_mcqs(material, count=2, choices=4)

    assert len(questions) == 2
    assert all(len(item["options"]) == 3 for item in questions)


def test_generate_mcqs_without_two_distinct_answers_returns_empty_list():
    assert generate_mcqs({"Only prompt?": "Only answer"}) == []
    assert generate_mcqs({"First?": "Same", "Second?": "Same"}) == []


@pytest.mark.parametrize("count", [-1, 1.5, True])
def test_generate_mcqs_rejects_invalid_count(count):
    expected_error = (
        ValueError
        if isinstance(count, int) and not isinstance(count, bool)
        else TypeError
    )
    with pytest.raises(expected_error, match="count"):
        generate_mcqs({"First?": "One", "Second?": "Two"}, count=count)


@pytest.mark.parametrize("choices", [0, 1])
def test_generate_mcqs_rejects_less_than_two_choices(choices):
    with pytest.raises(ValueError, match="at least 2"):
        generate_mcqs({"First?": "One", "Second?": "Two"}, choices=choices)


def test_generate_mcqs_rejects_non_integer_choices():
    with pytest.raises(TypeError, match="choices"):
        generate_mcqs({"First?": "One", "Second?": "Two"}, choices=2.5)
