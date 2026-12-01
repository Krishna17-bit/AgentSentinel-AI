import pytest
from fastapi.testclient import TestClient
from agentsentinel.api import app

def test_health():
    with TestClient(app) as c:assert c.get('/health').json()['status']=='ok'

def test_api_requires_key(monkeypatch):
    monkeypatch.setenv('SENTINEL_API_KEY','test-secret')
    with TestClient(app) as c:
        assert c.post('/api/execute',json={'subject':'bot','action':'crm.read','payload':{'customer_id':'C1'}}).status_code==401
        r=c.post('/api/execute',headers={'X-API-Key':'test-secret'},json={'subject':'bot','action':'crm.read','payload':{'customer_id':'C1'}})
        assert r.status_code==200 and r.json()['status']=='executed'

def test_reviewer_permission(monkeypatch):
    monkeypatch.setenv('SENTINEL_REVIEWER_KEY','admin-secret')
    with TestClient(app) as c:
        assert c.get('/api/audit').status_code==401
        assert c.get('/api/audit',headers={'X-Reviewer-Key':'admin-secret'}).status_code==200


def test_unknown_tool_cannot_execute(monkeypatch):
    monkeypatch.setenv("SENTINEL_API_KEY", "fixture-key")
    headers = {"X-API-Key": "fixture-key"}
    action = {"subject": "demo-bot", "action": "unknown.tool", "payload": {}}
    with TestClient(app) as client:
        evaluated = client.post("/api/evaluate", json=action, headers=headers)
        executed = client.post("/api/execute", json=action, headers=headers)
    assert evaluated.status_code == executed.status_code == 200
    assert evaluated.json()["decision"] == "block"
    assert executed.json()["status"] == "blocked"
