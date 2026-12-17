import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from test_journey import account, request
from backend import coach, main
from backend.db import Record, Session


def setup(client, name):
    account(client, name)
    request(client, "POST", "/job-descriptions", json={
        "company": "Roadmap Labs", "role": "Engineer", "description": "Required: Python, SQL"})


@pytest.mark.parametrize("duration,unit,weeks", [(1, "weeks", 1), (5, "weeks", 5),
                                                (3, "months", 12), (12, "months", 48), (52, "weeks", 52)])
def test_requested_duration_and_progress_persist(duration, unit, weeks):
    with TestClient(main.app) as client:
        setup(client, f"roadmap-{duration}-{unit}")
        plan = request(client, "POST", "/roadmaps/current", json={"duration": duration, "unit": unit})
        assert plan["weeks"] == weeks and plan["duration"] == duration and plan["unit"] == unit
        assert {task["week"] for task in plan["tasks"]} == set(range(1, weeks + 1))
        assert len({task["id"] for task in plan["tasks"]}) == len(plan["tasks"])
        task_id = plan["tasks"][0]["id"]
        checked = request(client, "PATCH", f"/roadmaps/current/tasks/{task_id}", json={"completed": True})
        assert checked["weeks"] == weeks and checked["unit"] == unit
        refreshed = request(client, "POST", "/roadmaps/current")
        assert refreshed["weeks"] == weeks
        assert next(task for task in refreshed["tasks"] if task["id"] == task_id)["completed"]
        assert request(client, "GET", "/roadmaps/current") == refreshed


@pytest.mark.parametrize("payload", [{"duration": 0}, {"duration": 53}, {"duration": -1},
                                    {"duration": 1.5}, {"duration": True},
                                    {"duration": 13, "unit": "months"}, {"duration": 3, "unit": "years"}])
def test_invalid_duration_is_rejected(payload):
    with TestClient(main.app) as client:
        setup(client, "invalid-roadmap-" + str(payload).replace(" ", ""))
        request(client, "POST", "/roadmaps/current", 422, json=payload)
        assert request(client, "GET", "/roadmaps/current") is None


def test_bad_generation_keeps_previous_plan_unchanged(monkeypatch):
    with TestClient(main.app) as client:
        setup(client, "roadmap-validation")
        original = request(client, "POST", "/roadmaps/current")
        run = main.run

        def invalid(operation, payload):
            if operation == "roadmap":
                return {"tasks": [{"topic": "SQL", "week": 1, "activity": "Practice", "outcome": "Learn"}]}
            return run(operation, payload)

        monkeypatch.setattr(main, "run", invalid)
        request(client, "POST", "/roadmaps/current", 503, json={"duration": 3, "unit": "months"})
        assert request(client, "GET", "/roadmaps/current") == original


def test_legacy_plan_preserves_completed_task_on_refresh():
    with TestClient(main.app) as client:
        setup(client, "roadmap-legacy")
        request(client, "POST", "/roadmaps/current")
        with Session.begin() as db:
            record = db.scalar(select(Record).where(Record.kind == "roadmap").order_by(Record.created.desc()))
            tasks = record.data["tasks"]
            tasks[0] = {**tasks[0], "id": "legacy-task-id", "completed": True}
            record.data = {"tasks": tasks}
            first = tasks[0]
        updated = request(client, "POST", "/roadmaps/current")
        assert updated["weeks"] == 4
        assert next(task for task in updated["tasks"] if task["week"] == first["week"]
                    and task["topic"] == first["topic"] and task["activity"] == first["activity"])["completed"]


def test_recommendation_batches_long_plan_without_losing_last_week(monkeypatch):
    calls = []

    def generated(schema, instruction, payload, demo):
        calls.append(payload)
        return schema.model_validate({"tasks": [dict(topic="SQL", week=week, activity="Practice SQL",
                                                    outcome="Explain a query") for week in payload["requested_weeks"]]}).model_dump()

    monkeypatch.setattr(coach, "generate", generated)
    result = coach.recommend({"gaps": [], "weak": ["SQL"], "weeks": 9, "target": {"role": "Engineer"}})
    assert [payload["requested_weeks"] for payload in calls] == [[1, 2, 3, 4], [5, 6, 7, 8], [9]]
    assert {task["week"] for task in result["tasks"]} == set(range(1, 10))
    assert calls[-1]["previous_tasks"] and calls[-1]["total_weeks"] == 9
