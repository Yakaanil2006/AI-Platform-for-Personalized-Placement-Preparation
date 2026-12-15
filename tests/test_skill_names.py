from backend.skill_names import demo_skills, normalize, skill_index


def test_dynamic_aliases_and_unknown_skills_are_document_scoped():
    document = {"skills": ["Kubernetes"], "skill_forms": [
        {"canonical": "Kubernetes", "aliases": ["K8s"]}]}
    assert skill_index(document)["k8s"] == "kubernetes"
    assert skill_index({"skills": ["K8s"]}) == {}
    assert demo_skills("Skills: NewTool, AnotherTool and SQL") == ["NewTool", "AnotherTool", "SQL"]


def test_ambiguous_aliases_and_unlisted_canonical_names_are_not_merged():
    document = {"skills": ["Skill One", "Skill Two"], "skill_forms": [
        {"canonical": "Skill One", "aliases": ["SO", "Skill Two"]},
        {"canonical": "Skill Two", "aliases": ["SO"]},
        {"canonical": "Invented", "aliases": ["Other"]}]}
    index = skill_index(document)
    assert "so" not in index and "other" not in index
    assert "skill two" not in index  # conflicting canonical name is left unchanged
    assert normalize(" C++ ") != normalize("C#")


def test_skill_gap_matches_generated_aliases_and_preserves_assessment_score():
    from backend.coach import skill_gaps
    resume = {"skills": ["K8s"]}
    job = {"required": ["Kubernetes"], "skill_forms": [
        {"canonical": "Kubernetes", "aliases": ["K8s"]}]}
    result = skill_gaps(resume, job, [{"topics": {"K8s": 60}}])
    assert result == [{"topic": "Kubernetes", "required": True, "status": "weak", "score": 60}]


def test_existing_documents_without_metadata_still_match_exact_names():
    from backend.coach import skill_gaps
    result = skill_gaps({"skills": [" Python "]}, {"required": ["PYTHON"]}, [])
    assert result[0]["status"] == "evidenced"


def test_live_extraction_requests_aliases_in_the_same_model_call(monkeypatch):
    from backend import coach
    calls = []

    class Model:
        def with_structured_output(self, schema, **_kwargs):
            self.schema = schema
            return self

        def invoke(self, messages):
            calls.append(messages)
            return self.schema(skills=["Kubernetes"], education=[], projects=[],
                               experience=[], certifications=[], skill_forms=[
                                   {"canonical": "Kubernetes", "aliases": ["K8s"]}])

    monkeypatch.setattr(coach, "DEMO", False)
    monkeypatch.setattr(coach, "model", Model)
    result = coach.extract_resume("Skills: K8s")
    assert result["skill_forms"][0]["aliases"] == ["K8s"]
    assert len(calls) == 1
    assert "Do not invent abbreviations" in calls[0][0][1]
