"""Tests of Syed's backend only; not end-to-end frontend or live LLM tests."""
import pytest
from fastapi.testclient import TestClient
from backend.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv('HOMEEASE_DB_PATH', str(tmp_path / 'test_homeease.sqlite3'))
    monkeypatch.setenv('HOMEEASE_STAFF_TOKEN','test-staff-token-local-only')
    monkeypatch.delenv('OPENAI_API_KEY',raising=False)
    monkeypatch.delenv('OPENAI_MODEL',raising=False)
    monkeypatch.delenv('HOMEEASE_LLM_PROVIDER',raising=False)
    monkeypatch.delenv('OLLAMA_MODEL',raising=False)
    with TestClient(app) as client:
        yield client


@pytest.fixture
def request_body():
    return {'service':'cleaning',
            'description':'Deep clean the kitchen and living room',
            'name':'Demo Customer',
            'contact':'demo.customer@example.com',
            'location':'123 Example Street, Pickering, Ontario'}


def test_health(client):
    response=client.get('/api/health')
    assert response.status_code==200
    assert response.json()['knowledge_base_sections']>0
    assert response.json()['llm_connected'] is False


def test_grounded_company_answer(client):
    resp=client.post('/api/chat', json={'message':'What services do you offer?'})
    data=resp.json()
    assert resp.status_code==200
    assert data['mode']=='retrieval_only'
    assert data['sources']
    assert any(w in data['reply'].lower() for w in ('cleaning','painting'))


def test_hours_answer(client):
    data=client.post('/api/chat',json={'message':'What are your business hours?'}).json()
    assert data['sources']
    assert 'monday' in data['reply'].lower()


def test_unsupported_fallback(client):
    data=client.post('/api/chat',json={'message':'Tell me about quantum teleportation entropy'}).json()
    assert data['mode']=='unverified'
    assert data['sources']==[]


def test_service_request_intent_is_only_hint(client):
    data=client.post('/api/chat',json={'message':'I would like to submit a service request'}).json()
    assert data['intent']=='service_request'
    assert data['mode']=='workflow_hint'
    assert 'reference_number' not in data


def test_invalid_chat_message(client):
    resp=client.post('/api/chat', json={'message':' '})
    assert resp.status_code==422


def test_request_creates_real_reference_and_record(client,request_body):
    resp=client.post('/api/service-requests',json=request_body)
    assert resp.status_code==201
    ref=resp.json()['reference_number']
    assert ref.startswith('HE-')
    info=client.get('/api/staff/requests/'+ref,headers={'Authorization':'Bearer test-staff-token-local-only'})
    assert info.status_code==200
    assert info.json()['name']=='Demo Customer'
    assert info.json()['status']=='New'


def test_reference_numbers_unique(client,request_body):
    refs=[client.post('/api/service-requests',json=request_body).json()['reference_number'] for _ in range(4)]
    assert len(refs)==len(set(refs))


@pytest.mark.parametrize('change',[
    {'service':'roof replacement'},
    {'description':'short'},
    {'name':'1'},
    {'contact':'wrong email'},
    {'location':'x'},
])
def test_invalid_request_rejected(client, request_body, change):
    body={**request_body,**change}
    resp=client.post('/api/service-requests',json=body)
    assert resp.status_code==422
    resp=client.get('/api/staff/requests',headers={'Authorization':'Bearer test-staff-token-local-only'})
    assert resp.json()['requests']==[]


def test_staff_access_denied_without_token(client):
    resp=client.get('/api/staff/requests')
    assert resp.status_code==401


def test_staff_access_denied_with_wrong_token(client):
    resp=client.get('/api/staff/requests', headers={'Authorization':'Bearer not-the-token'})
    assert resp.status_code==401


def test_staff_access_denied_when_token_not_configured(client,monkeypatch):
    monkeypatch.delenv('HOMEEASE_STAFF_TOKEN')
    resp=client.get('/api/staff/requests')
    assert resp.status_code==503


def test_staff_list_saved_requests(client,request_body):
    client.post('/api/service-requests',json=request_body)
    resp=client.get('/api/staff/requests',headers={'Authorization':'Bearer test-staff-token-local-only'})
    assert resp.status_code==200
    assert len(resp.json()['requests'])==1
    assert resp.json()['requests'][0]['email']==request_body['contact']


def test_unknown_reference_returns_404(client):
    resp=client.get('/api/staff/requests/HE-NOTFOUND',headers={'Authorization':'Bearer test-staff-token-local-only'})
    assert resp.status_code==404


def test_live_llm_mode_with_mock_only(client,monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY','fake-key-only-for-test')
    monkeypatch.setenv('OPENAI_MODEL','fake-model-only-for-test')
    monkeypatch.setattr('backend.main.llm.generate',lambda question,sources:'Mocked grounded response')
    resp=client.post('/api/chat',json={'message':'What are your hours?'})
    assert resp.json()['mode']=='llm_rag'
    assert resp.json()['reply']=='Mocked grounded response'


def test_llm_failure_falls_back_to_retrieval(client,monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY','fake-key-only-for-test')
    monkeypatch.setenv('OPENAI_MODEL','fake-model-only-for-test')
    def fail(question,sources):raise RuntimeError('simulated provider failure')
    monkeypatch.setattr('backend.main.llm.generate',fail)
    resp=client.post('/api/chat',json={'message':'What services do you offer?'})
    assert resp.json()['mode']=='retrieval_fallback'
    assert resp.json()['sources']


# Local Ollama tests are mocked so the suite can run even on machines without Ollama.
def test_ollama_local_response_with_mock(client, monkeypatch):
    import json
    from urllib.request import Request

    monkeypatch.setenv('HOMEEASE_LLM_PROVIDER', 'ollama')
    monkeypatch.setenv('OLLAMA_MODEL', 'qwen2.5:3b')

    class Response:
        def __init__(self, obj): self.body = json.dumps(obj).encode('utf-8')
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def read(self, *args): return self.body

    def local_urlopen(req, timeout=0):
        url = req.full_url if isinstance(req, Request) else req
        if url.endswith('/api/tags'):
            return Response({'models': [{'name': 'qwen2.5:3b'}]})
        assert url.endswith('/api/chat')
        payload = json.loads(req.data)
        assert payload['stream'] is False
        assert payload['model'] == 'qwen2.5:3b'
        assert 'painting' in payload['messages'][1]['content'].lower()
        return Response({'message': {'role': 'assistant', 'content': 'HomeEase offers painting and cleaning.'}})

    monkeypatch.setattr('backend.llm.urlopen', local_urlopen)
    assert client.get('/api/health').json()['llm_connected'] is True
    resp = client.post('/api/chat', json={'message': 'What services does HomeEase offer?'})
    assert resp.status_code == 200
    assert resp.json()['mode'] == 'llm_rag'
    assert 'painting' in resp.json()['reply'].lower()


def test_ollama_not_running_uses_retrieval(client, monkeypatch):
    from urllib.error import URLError
    monkeypatch.setenv('HOMEEASE_LLM_PROVIDER', 'ollama')
    monkeypatch.setattr('backend.llm.urlopen', lambda *a, **kw: (_ for _ in ()).throw(URLError('unavailable')))
    assert client.get('/api/health').json()['llm_connected'] is False
    resp = client.post('/api/chat', json={'message': 'What services do you offer?'})
    assert resp.status_code == 200
    assert resp.json()['mode'] == 'retrieval_only'


def test_ollama_generation_failure_falls_back(client, monkeypatch):
    monkeypatch.setenv('HOMEEASE_LLM_PROVIDER', 'ollama')
    monkeypatch.setattr('backend.llm.available', lambda: True)
    def error(*args, **kwargs): raise OSError('Simulated Ollama failure')
    monkeypatch.setattr('backend.llm.generate', error)
    resp = client.post('/api/chat', json={'message': 'What services do you offer?'})
    assert resp.status_code == 200
    assert resp.json()['mode'] == 'retrieval_fallback'
