"""Focused regression tests for the first AI accuracy review.

Run from the HomeEase project root:
    python -m pytest tests/test_syed_backend.py tests/test_syed_ai_improvements.py -q
No live Ollama connection needed for these tests.
"""
import pytest
from fastapi.testclient import TestClient
from backend.main import app, kb


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setenv('HOMEEASE_DB_PATH', str(tmp_path / 'test.sqlite3'))
    monkeypatch.setattr('backend.main.llm.available', lambda: False)
    with TestClient(app) as client:
        yield client


@pytest.mark.parametrize('question', [
    'Can I submit a service request outside business hours?',
    'What if I submit a request but do not receive a reference number?',
])
def test_informational_question_is_not_service_request(client, question):
    result = client.post('/api/chat', json={'message': question}).json()
    assert result['intent'] == 'question'
    assert result['mode'] == 'retrieval_only'
    assert result['sources']


@pytest.mark.parametrize('message', [
    'I would like to submit a service request',
    'Can you help me create a service request?',
    'Please create a service request',
])
def test_explicit_request_still_triggers_workflow_hint(client, message):
    result = client.post('/api/chat', json={'message': message}).json()
    assert result['intent'] == 'service_request'
    assert result['mode'] == 'workflow_hint'


def test_privacy_question_is_handled_by_policy_guard(client):
    result = client.post('/api/chat', json={
        'message': 'Can a public chatbot conversation display another customer’s contact information?'
    }).json()
    assert result['mode'] == 'policy_guard'
    assert result['reply'].startswith('No.')
    assert 'Privacy and demo data' in [source['section'] for source in result['sources']]


@pytest.mark.parametrize(('question', 'expected_section'), [
    ('Can HomeEase paint my bedroom?', 'Painting'),
    ('What affects the cost of a maintenance job?', 'Pricing and estimates'),
    ('How can I change an existing request?', 'Scheduling and cancellations'),
    ('Do customers review the request details before submission?', 'Request process'),
])
def test_topic_retrieval_includes_relevant_company_section(question, expected_section):
    sources = kb.retrieve(question)
    assert sources, question
    assert sources[0]['section'] == expected_section
