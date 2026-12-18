from types import SimpleNamespace

import pytest

from backend import main


def record(record_type, created, **data):
    return SimpleNamespace(kind=record_type, created=created, data=data)


@pytest.mark.parametrize("latest_score,status", [(82, "evidenced"), (0, "weak")])
def test_latest_interview_turn_replaces_older_skill_score_including_aliases(monkeypatch, latest_score, status):
    user = SimpleNamespace(resume={}, target={"analysis": {
        "required": ["CSS"], "skill_forms": [{"canonical": "CSS", "aliases": ["Cascading Style Sheets"]}]}})
    interview = record("interview", "2026-12-18", score=None, turns=[
        {"question": {"topic": "CSS"}, "feedback": {"score": 100 - latest_score}},
        {"question": {"topic": "Cascading Style Sheets"}, "feedback": {"score": latest_score}},
        {"question": {"topic": "CSS"}, "feedback": {"score": latest_score}},
    ])
    monkeypatch.setattr(main, "rows", lambda db, user, kind: [interview] if kind == "interview" else [])
    assert main.gaps(None, user) == [{"topic": "CSS", "required": True, "status": status, "score": latest_score}]


def test_report_uses_latest_completed_assessments_and_skill_verification(monkeypatch):
    user = SimpleNamespace(resume={}, target={"analysis": {"required": ["CSS"]}})
    assessments = [record("assessment", "2026-12-18", kind=kind, score=82, topics={})
                   for kind in ("coding", "aptitude", "communication")]
    assessments += [record("assessment", "2026-12-17", kind=kind, score=0, topics={})
                    for kind in ("coding", "aptitude", "communication")]
    interviews = [
        record("interview", "2026-12-20", focus_skill="CSS", score=None, turns=[]),
        record("interview", "2026-12-19", focus_skill="CSS", score=82, turns=[]),
        record("interview", "2026-12-18", score=82, turns=[]),
        record("interview", "2026-12-17", focus_skill="CSS", score=0, turns=[]),
        record("interview", "2026-12-16", score=0, turns=[]),
    ]
    monkeypatch.setattr(main, "rows", lambda db, user, kind: assessments if kind == "assessment" else interviews)
    report = main.readiness(None, user)
    assert {item["kind"]: item["score"] for item in report["components"]} == {
        "coding": 82, "aptitude": 82, "communication": 82, "interview": 82, "skill_coverage": 100}
    assert report["score"] == 84.7
    assert report["gaps"][0]["score"] == 82
