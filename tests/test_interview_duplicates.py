import pytest

from backend.interview_duplicates import repeated_question


@pytest.mark.parametrize("candidate", [
    "EXPLAIN   how a hash map handles collisions!",
    "Explain how a hash map handles collisions?",
    "Question:\nExplain how a hash map handles collisions?\nContext:\nA different company.",
])
def test_rejects_normalized_repeated_core_questions(candidate):
    assert repeated_question(candidate, ["Explain how a hash map handles collisions."])


def test_rejects_number_changes_and_near_copies():
    assert repeated_question("Find two numbers totaling 20", ["Find two numbers totaling 10"])
    assert repeated_question("Explain how a hash map handles collisions and discuss performance",
                             ["Explain how a hash map handles collisions and describe performance"])


def test_accepts_different_subconcept_of_same_skill():
    assert not repeated_question("Design a benchmark for memory consumption under concurrent writes.",
                                 ["Explain how a hash map handles collisions."])
