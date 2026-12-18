from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from test_journey import account, request
from backend import coding_practice, main
from backend.db import Experience, Session


def target(client, company="Adaptive Labs"):
    return request(client, "POST", "/job-descriptions", json={
        "company": company, "role": "Engineer", "description": "Required: Python, SQL"})


def question_candidate(task="Find the largest value in an integer array.", source_id=None, index=None):
    return dict(topic="Arrays", subtopic="Finding Maximum and Minimum", source_id=source_id,
                source_question_index=index,
                prompt=f"Task:\n{task}\nFunction signature:\nUse the requested language.\nConstraints:\nThe input is nonempty.\nExample 1:\nInput: [1, 3]\nOutput: 3\nExample 2:\nInput: [-5]\nOutput: -5\nComplexity requirement:\nLinear time.")


def test_coding_syllabus_is_authenticated_and_matches_generation_topics():
    with TestClient(main.app) as client:
        request(client, "GET", "/coding/syllabus", 401)
        account(client, "coding-syllabus-view")
        sections = request(client, "GET", "/coding/syllabus")
        assert len(sections) == 26
        assert sum(len(section["topics"]) for section in sections) == 370
        assert {section["section"]: section["topics"] for section in sections} == coding_practice.SYLLABUS


@pytest.mark.parametrize("current,score,expected", [
    ("medium", 80, "hard"), ("medium", 79, "medium"), ("medium", 50, "medium"),
    ("medium", 49, "easy"), ("easy", 0, "easy"), ("hard", 100, "hard")])
def test_difficulty_boundaries(current, score, expected):
    assert coding_practice.next_difficulty(current, score) == expected


def test_inline_and_markdown_headings_are_normalized_without_rewriting_code():
    prompt = "**Task:** Return an array maximum. **Function signature:** `max_value(nums)` **Constraints:** Nonempty input. Example 1: Input: [1] Output: 1 Example 2: Input: [3] Output: 3 Complexity requirement: Linear time."
    formatted = coding_practice.format_question(prompt)
    for heading in coding_practice.HEADINGS:
        assert heading + ':\n' in formatted
    code = '```python\nprint("Task: keep this literal")\n```'
    assert code in coding_practice.format_question("Task: Explain this code. " + code)
    assert '`Task: literal`' in coding_practice.format_question("Task: Explain `Task: literal`.")


def test_coding_sections_reject_empty_duplicate_and_code_only_headings():
    prompt = question_candidate()["prompt"]
    assert coding_practice.complete_sections(prompt)
    assert not coding_practice.complete_sections(prompt.replace("The input is nonempty.", ""))
    assert not coding_practice.complete_sections(prompt + "\nTask:\nAnother task")
    assert not coding_practice.complete_sections("```text\n" + prompt + "\n```")
    assert coding_practice.complete_sections(prompt.replace("Use the requested language.", "```python\ndef solve(nums):\n    pass\n```"))


def test_live_style_single_paragraph_problem_is_accepted(monkeypatch):
    with TestClient(main.app) as client:
        account(client, "adaptive-inline-headings")
        target(client)
        calls = []

        def generated(schema, instruction, payload, demo):
            calls.append(payload)
            result = question_candidate()
            result['prompt'] = ' '.join(result['prompt'].splitlines())
            return result

        monkeypatch.setattr(coding_practice, "generate", generated)
        test = request(client, "POST", "/tests", 201, json={
            "kind": "coding", "count": 2, "adaptive_coding": True})
        assert len(calls) == 1
        assert '\n\nFunction signature:\n' in test['questions'][0]['prompt']


def test_adaptive_test_scores_then_advances_and_summarizes_once(monkeypatch):
    with TestClient(main.app) as client:
        account(client, "adaptive-coding")
        target(client)
        test = request(client, "POST", "/tests", 201, json={
            "kind": "coding", "count": 3, "language": "Java", "adaptive_coding": True})
        assert test["total_count"] == 3 and len(test["questions"]) == 1
        assert test["questions"][0]["difficulty"] == "medium" and not test["complete"]
        assert request(client, "POST", f"/tests/{test['id']}/next") == test
        original = main.run
        scores = iter([85, 40, 55])
        grading_calls = []

        def grade(operation, payload):
            if operation == "coding":
                grading_calls.append(payload)
                return dict(score=next(scores), explanation="Static assessment.", strengths=[], improvements=[])
            return original(operation, payload)

        monkeypatch.setattr(main, "run", grade)
        for index, expected in enumerate(["medium", "hard", "medium"]):
            question = test["questions"][-1]
            assert question["difficulty"] == expected
            path = f"/tests/{test['id']}/questions/{question['id']}/submit"
            answer = {"answer": "return 1;", "language": "Java"}
            result = request(client, "POST", path, json=answer)
            assert request(client, "POST", path, json=answer) == result
            assert len(grading_calls) == index + 1
            assert result["results"][question["id"]]["submitted_answer"] == "return 1;"
            summaries = request(client, "GET", "/assessments/history")
            assert len(summaries) == (1 if index == 2 else 0)
            test = request(client, "POST", f"/tests/{test['id']}/next")
            assert request(client, "POST", f"/tests/{test['id']}/next") == test
            if index != 2:
                assert len(test["questions"]) == index + 2
        assert test["complete"] and not test["needs_next"]
        assert summaries[0]["score"] == 60
        assert request(client, "POST", f"/tests/{test['id']}/next") == test


def test_failed_next_question_preserves_grade_and_retry_does_not_regrade(monkeypatch):
    with TestClient(main.app) as client:
        account(client, "adaptive-generation-failure")
        target(client)
        test = request(client, "POST", "/tests", 201, json={
            "kind": "coding", "count": 2, "adaptive_coding": True})
        qid = test["questions"][0]["id"]
        path = f"/tests/{test['id']}/questions/{qid}/submit"
        request(client, "POST", path, 422, json={"answer": "return 1", "language": "Java"})
        saved = request(client, "POST", path, json={"answer": "return 1", "language": "Python"})
        assert saved["needs_next"]
        original = coding_practice.generate_question

        def unavailable(*args):
            raise HTTPException(503, "Generation temporarily unavailable.")

        monkeypatch.setattr(coding_practice, "generate_question", unavailable)
        request(client, "POST", f"/tests/{test['id']}/next", 503)
        assert next(t for t in request(client, "GET", "/tests") if t["id"] == test["id"]) == saved
        monkeypatch.setattr(coding_practice, "generate_question", original)
        advanced = request(client, "POST", f"/tests/{test['id']}/next")
        assert len(advanced["questions"]) == 2 and advanced["results"] == saved["results"]
        request(client, "POST", "/auth/logout", 204)
        account(client, "adaptive-other-user")
        target(client)
        request(client, "POST", f"/tests/{test['id']}/next", 404)


def test_senior_candidates_are_approved_and_company_role_matched():
    with TestClient(main.app) as client:
        account(client, "adaptive-source-filter")
        selected = target(client)
        ids = []
        with Session.begin() as db:
            for status, company, role in [("approved", "Adaptive Labs", "Engineer"),
                                           ("pending", "Adaptive Labs", "Engineer"),
                                           ("rejected", "Adaptive Labs", "Engineer"),
                                           ("approved", "Other", "Engineer"),
                                           ("approved", "Adaptive Labs", "Other")]:
                identifier = uuid4().hex
                ids.append(identifier)
                db.add(Experience(id=identifier, company=company, role=role, status=status,
                                  content={"title": "Reported task", "questions": ["Find an array maximum."], "topics": ["Arrays"]}))
        with Session() as db:
            sources = coding_practice.senior_questions(db, selected)
            assert [item["id"] for item in sources] == ids[:1]


def test_senior_adaptation_receives_language_and_validates_provenance(monkeypatch):
    with TestClient(main.app) as client:
        account(client, "adaptive-senior")
        target(client)
        source_id = uuid4().hex
        with Session.begin() as db:
            db.add(Experience(id=source_id, company="Adaptive Labs", role="Engineer", status="approved",
                              content={"title": "Coding round", "questions": ["Find an array maximum."], "topics": ["Arrays"]}))
        captured = []

        def generated(schema, instruction, payload, demo):
            captured.append(payload)
            assert "Preserve its original algorithmic" in instruction
            return question_candidate(source_id=source_id, index=0)

        monkeypatch.setattr(coding_practice, "generate", generated)
        test = request(client, "POST", "/tests", 201, json={
            "kind": "coding", "count": 1, "language": "C++", "adaptive_coding": True})
        question = test["questions"][0]
        assert captured[0]["language"] == "C++" and captured[0]["difficulty"] == "medium"
        assert question["origin"] == "senior" and question["source"]["id"] == source_id
        assert question["source"]["reported_question"] == "Find an array maximum."


def test_invalid_source_and_outside_syllabus_are_retried(monkeypatch):
    with TestClient(main.app) as client:
        account(client, "adaptive-syllabus-validation")
        target(client, "Syllabus Validation Labs")
        calls = []

        def generated(schema, instruction, payload, demo):
            calls.append(payload)
            if len(calls) == 1:
                return question_candidate(source_id="fabricated", index=0)
            if len(calls) == 2:
                return {**question_candidate(), "topic": "Unlisted topic", "subtopic": "Unlisted subtopic"}
            return question_candidate("Reverse an array in place while preserving every element.")

        monkeypatch.setattr(coding_practice, "generate", generated)
        test = request(client, "POST", "/tests", 201, json={
            "kind": "coding", "count": 1, "adaptive_coding": True})
        assert len(calls) == 3
        assert test["questions"][0]["origin"] == "syllabus"
        assert len(calls[0]["syllabus"]) == 1
        assert calls[0]["generation_mode"] == "syllabus_only"
        assert calls[0]["senior_candidates"] == []
        assert len({call["requested_topic"]["section"] for call in calls}) == 3
        assert len(calls[-1]["validation_feedback"]) == 2


def test_no_senior_data_generates_from_a_planned_syllabus_topic(monkeypatch):
    with TestClient(main.app) as client:
        account(client, "adaptive-without-seniors")
        target(client, "No Senior Data Labs")

        def generated(schema, instruction, payload, demo):
            assert payload["senior_candidates"] == []
            assert payload["generation_mode"] == "syllabus_only"
            selected = payload["requested_topic"]
            assert payload["syllabus"] == {selected["section"]: [selected["subtopic"]]}
            return {**question_candidate(), "topic": selected["section"].lower(),
                    "subtopic": selected["subtopic"].lower()}

        monkeypatch.setattr(coding_practice, "generate", generated)
        test = request(client, "POST", "/tests", 201, json={
            "kind": "coding", "count": 1, "adaptive_coding": True})
        question = test["questions"][0]
        assert question["origin"] == "syllabus" and question["source"] is None
        assert question["subtopic"] in coding_practice.SYLLABUS[question["topic"]]


def test_repeat_coding_questions_rejected_across_tests(monkeypatch):
    with TestClient(main.app) as client:
        account(client, "adaptive-duplicates")
        target(client)
        calls = []

        def generated(schema, instruction, payload, demo):
            calls.append(payload)
            return question_candidate()

        monkeypatch.setattr(coding_practice, "generate", generated)
        request(client, "POST", "/tests", 201, json={"kind": "coding", "count": 1, "adaptive_coding": True})
        request(client, "POST", "/tests", 503, json={"kind": "coding", "count": 1, "adaptive_coding": True})
        assert len(calls) == 4
        assert len(request(client, "GET", "/tests")) == 1


def test_concurrent_next_requests_save_only_one_question(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    with TestClient(main.app) as client:
        account(client, "adaptive-concurrent-next")
        target(client)
        test = request(client, "POST", "/tests", 201, json={
            "kind": "coding", "count": 3, "adaptive_coding": True})
        qid = test["questions"][0]["id"]
        request(client, "POST", f"/tests/{test['id']}/questions/{qid}/submit",
                json={"answer": "return 1", "language": "Python"})
        barrier = Barrier(2)
        original = coding_practice.generate_question

        def synchronized(*args):
            barrier.wait(timeout=10)
            return original(*args)

        monkeypatch.setattr(coding_practice, "generate_question", synchronized)
        token = client.cookies[main.COOKIE]

        def advance(_index):
            with TestClient(main.app) as other:
                other.cookies.set(main.COOKIE, token)
                return other.post(f"/api/tests/{test['id']}/next")

        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = list(pool.map(advance, range(2)))
        assert sorted(response.status_code for response in responses) == [200, 409]
        saved = next(t for t in request(client, "GET", "/tests") if t["id"] == test["id"])
        assert len(saved["questions"]) == 2 and len(saved["results"]) == 1
