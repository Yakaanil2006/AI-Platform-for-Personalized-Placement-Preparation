import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from backend import coach


def feedback(score=100):
    return dict(score=score, domain="SQL", strengths=[], improvements=[], explanation="Assessment.",
                steps=["Check query semantics.", "Check grouping.", "Check NULL behavior."], sample_answer="",
                sample_sections=[{"title": "Key idea", "content": "Group rows before aggregation."},
                                 {"title": "Example", "content": "Use COUNT(*) to count rows."}],
                rubric=[dict(criterion="Query correctness", max_marks=70, awarded_marks=min(score, 70),
                             rationale="Query semantics assessed against the question."),
                        dict(criterion="Required NULL handling", max_marks=30, awarded_marks=max(0, score-70),
                             rationale="NULL behavior assessed against the question.")])


@pytest.mark.parametrize("score", [0, 45, 85, 100])
def test_accepts_zero_partial_and_full_marks(score):
    result = coach.InterviewFeedback.model_validate(feedback(score))
    assert result.score == sum(item.awarded_marks for item in result.rubric)
    assert sum(item.max_marks for item in result.rubric) == 100


@pytest.mark.parametrize("problem", ["total", "award", "score", "duplicate", "missing", "fraction"])
def test_rejects_inconsistent_rubrics(problem):
    result = feedback()
    if problem == "total":
        result["rubric"][1]["max_marks"] = 29
    elif problem == "award":
        result["rubric"][0]["awarded_marks"] = 71
    elif problem == "score":
        result["score"] = 99
    elif problem == "duplicate":
        result["rubric"][1]["criterion"] = " QUERY CORRECTNESS "
    elif problem == "missing":
        del result["rubric"]
    else:
        result["rubric"][0]["awarded_marks"] = 69.5
    with pytest.raises(ValidationError):
        coach.InterviewFeedback.model_validate(result)


def test_invalid_live_rubric_is_rejected_without_silently_changing_score(monkeypatch):
    class Model:
        def with_structured_output(self, schema, **_kwargs):
            assert schema is coach.InterviewFeedback
            return self

        def invoke(self, messages):
            assert "same underlying mistake" in messages[0][1]
            result = feedback()
            result["score"] = 65
            return result

    monkeypatch.setattr(coach, "DEMO", False)
    monkeypatch.setattr(coach, "model", Model)
    with pytest.raises(HTTPException) as failure:
        coach.feedback("interview", {"prompt": "Explain COUNT(*)", "answer": "Counts rows."})
    assert failure.value.status_code == 503


def test_invalid_interview_feedback_retries_once_and_validates_again(monkeypatch):
    calls = []

    class Model:
        def with_structured_output(self, schema, **_kwargs):
            return self

        def invoke(self, messages):
            calls.append(messages[0][1])
            result = feedback()
            if len(calls) == 1:
                result["score"] = 65
            return result

    monkeypatch.setattr(coach, "DEMO", False)
    monkeypatch.setattr(coach, "model", Model)
    result = coach.feedback("interview", {"prompt": "Explain COUNT(*)", "answer": "Counts rows."})
    assert result["score"] == 100
    assert len(calls) == 2
    assert "previous response failed validation" in calls[1]


@pytest.mark.parametrize("kind", ["coding", "communication"])
def test_other_feedback_formats_do_not_require_rubrics(kind):
    result = coach.feedback(kind, {"answer": "Explain the task and measured result."})
    assert "rubric" not in result and "domain" not in result
