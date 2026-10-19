"""Fail-closed agent action gateway with SQLite persistence and single-use approvals."""
import hashlib, hmac, json, os, re, secrets, sqlite3, threading, time, uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any

DB_PATH=os.getenv("SENTINEL_DB", "./sentinel.sqlite3")
DB_LOCK=threading.RLock()

def connect():
    conn=sqlite3.connect(DB_PATH, timeout=15, isolation_level=None)
    conn.row_factory=sqlite3.Row
    conn.execute("PRAGMA busy_timeout=15000")
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def initialize():
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    with connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS approvals(
            id TEXT PRIMARY KEY, subject TEXT NOT NULL, action TEXT NOT NULL,
            payload TEXT NOT NULL, fingerprint TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('pending','approved','rejected','expired','consumed')),
            reviewer TEXT, created_at INTEGER NOT NULL, expires_at INTEGER NOT NULL,
            decided_at INTEGER);
        CREATE TABLE IF NOT EXISTS audit(
            id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER NOT NULL, subject TEXT NOT NULL,
            action TEXT NOT NULL, decision TEXT NOT NULL, reason TEXT NOT NULL,
            request_id TEXT NOT NULL, approval_id TEXT, details TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS tool_calls(
            id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER NOT NULL, subject TEXT NOT NULL,
            action TEXT NOT NULL, request_id TEXT NOT NULL UNIQUE, result TEXT NOT NULL);
        """)

def fingerprint(subject,action,payload):
    raw=json.dumps([subject,action,payload],sort_keys=True,separators=(',',':'))
    return hashlib.sha256(raw.encode()).hexdigest()

def authorize(subject, action, payload):
    """Deterministic deny-by-default policy evaluation."""
    if action=='crm.read':
        if isinstance(payload.get('customer_id'),str) and re.fullmatch(r'[A-Za-z0-9_-]{1,64}',payload['customer_id']):
            return 'allow','Allowed CRM read'
        return 'block','A valid customer_id is required'
    if action=='crm.export': return 'block','Bulk contact export prohibited'
    if action=='refund.issue':
        amount=payload.get('amount')
        if type(amount) not in (int,float) or amount<=0 or amount>200 or payload.get('currency')!='USD':
            return 'block','Refund requires positive USD amount <= 200'
        return 'review','Refund requires human approval'
    if action=='email.send':
        if not isinstance(payload.get('to'),str) or not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',payload['to']):
            return 'block','Valid recipient required'
        if not isinstance(payload.get('body'),str) or not 1<=len(payload['body'])<=5000:
            return 'block','Email body must contain 1–5000 characters'
        return 'review','Outbound email requires human approval'
    return 'block','Unknown tool action (default deny)'

def log(c,subject,action,decision,reason,request_id,approval_id=None,details=None):
    c.execute('INSERT INTO audit(ts,subject,action,decision,reason,request_id,approval_id,details) VALUES(?,?,?,?,?,?,?,?)',
       (int(time.time()),subject,action,decision,reason,request_id,approval_id,json.dumps(details or {})))

def evaluate(subject,action,payload,request_id=None):
    request_id=request_id or str(uuid.uuid4())
    decision,reason=authorize(subject,action,payload)
    approval_id=None
    with DB_LOCK, connect() as c:
        c.execute('BEGIN IMMEDIATE')
        if decision=='review':
            approval_id=str(uuid.uuid4()); now=int(time.time())
            c.execute('INSERT INTO approvals VALUES(?,?,?,?,?,?,?,?,?,?)',
                (approval_id,subject,action,json.dumps(payload,sort_keys=True),fingerprint(subject,action,payload),'pending',None,now,now+900,None))
        log(c,subject,action,decision,reason,request_id,approval_id)
        c.execute('COMMIT')
    return {'decision':decision,'reason':reason,'approval_id':approval_id,'request_id':request_id}

def decide(approval_id,reviewer,approve):
    with DB_LOCK,connect() as c:
        c.execute('BEGIN IMMEDIATE')
        a=c.execute('SELECT * FROM approvals WHERE id=?',(approval_id,)).fetchone()
        if not a: c.execute('ROLLBACK'); raise ValueError('Approval not found')
        if a['status']!='pending': c.execute('ROLLBACK'); raise ValueError('Approval no longer pending')
        now=int(time.time())
        status=('approved' if approve else 'rejected') if a['expires_at']>now else 'expired'
        c.execute('UPDATE approvals SET status=?,reviewer=?,decided_at=? WHERE id=?',(status,reviewer,now,approval_id))
        log(c,a['subject'],a['action'],status,'Human decision',str(uuid.uuid4()),approval_id,{'reviewer':reviewer})
        c.execute('COMMIT')
    return {'id':approval_id,'status':status}

# Deliberately limited demonstration adapters. Replace with explicitly configured, authorized production integrations.
def perform(action,payload):
    if action=='crm.read': return {'customer_id':payload['customer_id'],'name':'Synthetic CRM Contact','source':'local synthetic adapter'}
    if action=='email.send': return {'status':'simulated','to':payload['to']}
    if action=='refund.issue': return {'status':'simulated','amount':payload['amount'],'currency':'USD'}
    raise ValueError('No authorised adapter for action')

def execute(subject,action,payload,request_id,approval_id=None):
    """Policy re-evaluated server-side; approvals bound to exact subject/action/payload and consumed atomically."""
    if not request_id or len(request_id)>128: raise ValueError('A valid request_id is required')
    decision,reason=authorize(subject,action,payload)
    with DB_LOCK,connect() as c:
        c.execute('BEGIN IMMEDIATE')
        past=c.execute('SELECT * FROM tool_calls WHERE request_id=?',(request_id,)).fetchone()
        if past:
            c.execute('ROLLBACK');return {'status':'duplicate','original':json.loads(past['result'])}
        if decision=='block':
            log(c,subject,action,'block',reason,request_id)
            c.execute('COMMIT');return {'status':'blocked','reason':reason}
        if decision=='review':
            a=c.execute('SELECT * FROM approvals WHERE id=?',(approval_id,)).fetchone() if approval_id else None
            if not a or a['status']!='approved' or a['expires_at']<=int(time.time()) or not hmac.compare_digest(a['fingerprint'],fingerprint(subject,action,payload)):
                log(c,subject,action,'block','Valid approved request required',request_id,approval_id)
                c.execute('COMMIT');return {'status':'blocked','reason':'Valid approved request required'}
            c.execute("UPDATE approvals SET status='consumed' WHERE id=? AND status='approved'",(approval_id,))
        # For demo adapters only, execution is local and side-effect-free. Real network adapters
        # must use durable outbox/idempotency and cannot execute before transaction commit.
        result=perform(action,payload)
        c.execute('INSERT INTO tool_calls(ts,subject,action,request_id,result) VALUES(?,?,?,?,?)',
                  (int(time.time()),subject,action,request_id,json.dumps(result)))
        log(c,subject,action,'executed','Synthetic adapter executed',request_id,approval_id,{'result':result})
        c.execute('COMMIT')
    return {'status':'executed','result':result}

def pending():
    with connect() as c:
        return [dict(row) for row in c.execute("SELECT id,subject,action,payload,status,created_at,expires_at FROM approvals WHERE status='pending' ORDER BY created_at DESC LIMIT 100")]

def recent_audit():
    with connect() as c:
        return [dict(row) for row in c.execute('SELECT * FROM audit ORDER BY id DESC LIMIT 150')]
