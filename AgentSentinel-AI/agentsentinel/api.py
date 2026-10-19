import hmac, os, uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Header, HTTPException, Depends
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from typing import Any
from . import core

@asynccontextmanager
async def lifespan(app):
    core.initialize(); yield
app=FastAPI(title='AgentSentinel AI',version='0.1.0',lifespan=lifespan)

def api_auth(x_api_key: str|None=Header(default=None)):
    key=os.getenv('SENTINEL_API_KEY','')
    if not key or not x_api_key or not hmac.compare_digest(x_api_key,key):
        raise HTTPException(401,'Valid X-API-Key required; configure SENTINEL_API_KEY')

def reviewer_auth(x_reviewer_key: str|None=Header(default=None)):
    key=os.getenv('SENTINEL_REVIEWER_KEY','')
    if not key or not x_reviewer_key or not hmac.compare_digest(x_reviewer_key,key):
        raise HTTPException(401,'Reviewer key required')

class Action(BaseModel):
    subject:str=Field(min_length=1,max_length=128)
    action:str=Field(min_length=1,max_length=100)
    payload:dict[str,Any]=Field(default_factory=dict)
    request_id:str|None=None
    approval_id:str|None=None
class Review(BaseModel):
    reviewer:str=Field(min_length=1,max_length=100)
    approve:bool

@app.get('/health')
def health():return {'status':'ok','mode':'synthetic adapters only'}
@app.post('/api/evaluate',dependencies=[Depends(api_auth)])
def evaluate(a:Action):return core.evaluate(a.subject,a.action,a.payload,a.request_id)
@app.post('/api/execute',dependencies=[Depends(api_auth)])
def execute(a:Action):
    try:return core.execute(a.subject,a.action,a.payload,a.request_id or str(uuid.uuid4()),a.approval_id)
    except ValueError as e:raise HTTPException(400,str(e))
@app.get('/api/approvals',dependencies=[Depends(reviewer_auth)])
def approvals():return core.pending()
@app.post('/api/approvals/{approval_id}/decision',dependencies=[Depends(reviewer_auth)])
def decision(approval_id:str,r:Review):
    try:return core.decide(approval_id,r.reviewer,r.approve)
    except ValueError as e:raise HTTPException(409,str(e))
@app.get('/api/audit',dependencies=[Depends(reviewer_auth)])
def audit():return core.recent_audit()
@app.get('/',response_class=HTMLResponse)
def dashboard():return open(os.path.join(os.path.dirname(__file__),'dashboard.html'),encoding='utf-8').read()
