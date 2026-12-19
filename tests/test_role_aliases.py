import pytest
from uuid import uuid4
from fastapi.testclient import TestClient
from test_journey import main, Session
from backend import coach
from backend.db import Experience, Chunk
from backend.coding_practice import senior_questions


@pytest.mark.parametrize('stored', ['DSE', 'Digital Specialist Engineer', 'Digital Specialist Engineer (DSE)'])
def test_dse_role_forms_share_retrieval_and_coding_sources(monkeypatch, stored):
    company = 'Alias Test ' + uuid4().hex
    with TestClient(main.app), Session.begin() as db:
        exp = Experience(company=company, role=stored, status='approved',
                         content={'title':'Reported interview', 'questions':['Explain SQL joins.']})
        db.add(exp)
        db.flush()
        db.add(Chunk(experience_id=exp.id, text='Explain SQL joins.', embedding=[1.0]+[0.0]*383))
        db.flush()
        monkeypatch.setattr(coach,'embed',lambda texts:[[1.0]+[0.0]*383 for _ in texts])
        for role in ['DSE','Digital Specialist Engineer','Digital Specialist Engineer (DSE)']:
            assert [s['id'] for s in coach.retrieve(db,company,role,'SQL')] == [exp.id]
            assert [s['id'] for s in senior_questions(db,{'company':company,'role':role})] == [exp.id]
        assert coach.retrieve(db,'No Such Alias Company','DSE','SQL') == []


@pytest.mark.parametrize('role',['Senior Digital Specialist Engineer','Digital Specialist Engineer II','DSE II','SDE','Machine Learning Engineer'])
def test_dse_does_not_merge_unrelated_roles_or_levels(role):
    assert coach.normalized_role(role) != coach.normalized_role('Digital Specialist Engineer (DSE)')


def test_live_roles_are_resolved_by_ai_without_a_role_dictionary(monkeypatch):
    coach.matching_roles.cache_clear()
    monkeypatch.setattr(coach,'DEMO',False)
    calls=[]
    def generated(schema,instruction,data,demo):
        calls.append(data)
        return {'roles':['Site Reliability Engineer (SRE)']}
    monkeypatch.setattr(coach,'generate',generated)
    assert coach.matching_roles('Example AI','SRE',('Site Reliability Engineer (SRE)',)) == ('Site Reliability Engineer (SRE)',)
    assert calls[0]['requested']=='SRE'
    coach.matching_roles.cache_clear()


def test_ai_cannot_introduce_a_role_outside_supplied_candidates(monkeypatch):
    coach.matching_roles.cache_clear()
    monkeypatch.setattr(coach,'DEMO',False)
    monkeypatch.setattr(coach,'generate',lambda *args:{'roles':['Invented role']})
    assert coach.matching_roles('Example AI','XYZ',('A Different Role',)) == ()
    coach.matching_roles.cache_clear()
