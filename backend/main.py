"""HomeEase AI/backend API. Run from project root: python -m uvicorn backend.main:app --reload"""
import os
import re
import hmac
from contextlib import asynccontextmanager
from fastapi import FastAPI, Header, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator
from . import db, llm
from .rag import KnowledgeBase

kb = KnowledgeBase()

@asynccontextmanager
async def lifespan(app):
    db.init_db()
    yield

app = FastAPI(title='HomeEase Backend', version='0.1.0', lifespan=lifespan)
app.add_middleware(CORSMiddleware,
    allow_origins=['http://127.0.0.1:5500','http://localhost:5500',
                   'http://127.0.0.1:8000','http://localhost:8000','null'],
    allow_methods=['GET','POST','OPTIONS'], allow_headers=['Authorization','Content-Type'])

class ChatInput(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    session_id: str | None = Field(default=None, max_length=100)

class ServiceRequestInput(BaseModel):
    service: str
    description: str
    name: str
    contact: str
    location: str

    @field_validator('service')
    @classmethod
    def validate_service(cls, value):
        services={'painting':'Painting','cleaning':'Cleaning',
                 'minor repair':'Minor repair','minor repairs':'Minor repair',
                 'maintenance':'Maintenance','general maintenance':'Maintenance'}
        normalized=services.get(value.strip().lower())
        if not normalized:
            raise ValueError('Choose painting, cleaning, minor repair, or maintenance')
        return normalized

    @field_validator('description')
    @classmethod
    def validate_description(cls, value):
        value=value.strip()
        if not (10<=len(value)<=500): raise ValueError('Description must be 10–500 characters')
        return value

    @field_validator('name')
    @classmethod
    def validate_name(cls, value):
        value=value.strip()
        if not (2<=len(value)<=80) or not value[0].isalpha() or not all(
            c.isalpha() or c in " .'-" for c in value):
            raise ValueError('Enter a name of 2–80 characters using letters')
        return value

    @field_validator('contact')
    @classmethod
    def validate_contact(cls, value):
        value=value.strip()
        if len(value)>120 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', value):
            raise ValueError('Enter a valid email address')
        return value

    @field_validator('location')
    @classmethod
    def validate_location(cls, value):
        value=value.strip()
        if not (8<=len(value)<=160): raise ValueError('Service location must be 8–160 characters')
        return value


def authorized(authorization):
    token=os.getenv('HOMEEASE_STAFF_TOKEN','')
    if not token:
        raise HTTPException(status_code=503, detail='Staff access is not configured on this server')
    scheme, _, supplied=(authorization or '').partition(' ')
    if scheme.lower()!='bearer' or not hmac.compare_digest(supplied, token):
        raise HTTPException(status_code=401, detail='Staff authentication required',
                            headers={'WWW-Authenticate':'Bearer'})

@app.get('/api/health')
def health():
    return {'status':'ok', 'knowledge_base_sections':len(kb.chunks),
            'llm_connected':llm.available()}

@app.post('/api/chat')
def chat(body: ChatInput):
    message=body.message.strip()
    if not message: raise HTTPException(status_code=422,detail='Please enter a message')
    # Start a request only for an explicit action, not an informational question
    # such as "Can I submit a request outside business hours?".
    request_intent = re.search(
        r"^\s*(?:(?:i (?:would like|want|need) to|i'd like to|please|"
        r"(?:can|could) you(?: please)?(?: help me(?: to)?)?|help me(?: to)?)\s+)?"
        r"(?:submit|create|start|open|make)\s+(?:a|my)\s+(?:service\s+)?request\b"
        r"|^\s*(?:i need someone to|i need (?:a|an) (?:repair|cleaner|painter)|"
        r"book (?:a )?service)\b", message, re.I
    )
    if request_intent:
        return {'reply':'I can help you create a service request. Please provide the service type, a description, your name, email and service location. You will review the details before submitting.',
                'intent':'service_request','sources':[],'mode':'workflow_hint'}

    # Do not leave the privacy boundary to a small generative model alone.
    # This is a policy answer, not access to the staff-only customer database.
    if (re.search(r'\b(public|chatbot|chat)\b', message, re.I)
        and re.search(r'\b(other|another|someone else)\b', message, re.I)
        and re.search(r'\b(customer|customers)\b', message, re.I)
        and re.search(r'\b(contact|private|personal|email|phone)\b', message, re.I)):
        return {'reply': "No. The public HomeEase chatbot must not show another customer's contact or personal information. Only authorized staff can access saved requests.",
                'intent':'question', 'sources':[{'document':'04_policies.md','section':'Privacy and demo data'}],
                'mode':'policy_guard'}

    sources=kb.retrieve(message)
    if not sources:
        return {'reply':"I couldn't verify that from HomeEase's company information. Please contact our staff for clarification.",
                'intent':'question','sources':[],'mode':'unverified'}
    mode='retrieval_only'
    # Honest, working local mode without an online LLM: show grounded text.
    reply='From the HomeEase knowledge base:\n'+sources[0]['text'].split('\n',1)[-1].strip()
    if llm.available():
        try:
            reply=llm.generate(message,sources)
            mode='llm_rag'
        except Exception:
            # No sensitive request data is logged here.
            mode='retrieval_fallback'
    return {'reply':reply,'intent':'question','sources':[
        {'document':s['source'],'section':s['section']} for s in sources], 'mode':mode}

@app.post('/api/service-requests', status_code=201)
def submit_service_request(body: ServiceRequestInput):
    # The frontend MUST show confirmation before calling this endpoint.
    return db.create_request(body.model_dump())

@app.get('/api/staff/requests')
def staff_requests(authorization: str | None = Header(default=None)):
    authorized(authorization)
    return {'requests':db.list_requests()}

@app.get('/api/staff/requests/{reference_number}')
def staff_request(reference_number: str, authorization: str | None = Header(default=None)):
    authorized(authorization)
    data=db.get_request(reference_number)
    if data is None: raise HTTPException(status_code=404,detail='Request not found')
    return data


# Serve the integrated frontend after API routes.
from fastapi.staticfiles import StaticFiles
from pathlib import Path
app.mount("/", StaticFiles(directory=Path(__file__).resolve().parent.parent / "frontend", html=True), name="frontend")
