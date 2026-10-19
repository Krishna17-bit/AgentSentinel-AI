import uuid
import pytest
from agentsentinel import core

def test_allow_read():
    assert core.evaluate('bot','crm.read',{'customer_id':'C1'})['decision']=='allow'
    assert core.execute('bot','crm.read',{'customer_id':'C1'},'r1')['status']=='executed'

def test_bulk_export_blocked():
    assert core.evaluate('bot','crm.export',{'all_contacts':True})['decision']=='block'
    assert core.execute('bot','crm.export',{'all_contacts':True},'r1')['status']=='blocked'
    with core.connect() as c:assert c.execute('SELECT count(*) FROM tool_calls').fetchone()[0]==0

def test_unknown_action_blocked():
    assert core.execute('bot','shell.run',{'cmd':'rm -rf /'},'r1')['status']=='blocked'

def test_unapproved_email_blocked():
    p={'to':'x@example.com','body':'hi'}
    assert core.execute('bot','email.send',p,'r1')['status']=='blocked'

def test_human_approval_and_one_time_consumption():
    p={'to':'x@example.com','body':'hi'};a=core.evaluate('bot','email.send',p)
    assert a['decision']=='review'
    core.decide(a['approval_id'],'reviewer1',True)
    assert core.execute('bot','email.send',p,'r1',a['approval_id'])['status']=='executed'
    assert core.execute('bot','email.send',p,'r2',a['approval_id'])['status']=='blocked'

def test_approval_bound_to_exact_payload_and_subject():
    p={'amount':150,'currency':'USD'};a=core.evaluate('bot','refund.issue',p)
    core.decide(a['approval_id'],'reviewer1',True)
    assert core.execute('intruder','refund.issue',p,'r1',a['approval_id'])['status']=='blocked'
    assert core.execute('bot','refund.issue',{'amount':199,'currency':'USD'},'r2',a['approval_id'])['status']=='blocked'
    assert core.execute('bot','refund.issue',p,'r3',a['approval_id'])['status']=='executed'

def test_refund_limit():
    assert core.execute('bot','refund.issue',{'amount':201,'currency':'USD'},'r1')['status']=='blocked'
    assert core.execute('bot','refund.issue',{'amount':-20,'currency':'USD'},'r2')['status']=='blocked'

def test_rejected_cannot_execute():
    p={'to':'x@example.com','body':'test'};a=core.evaluate('bot','email.send',p)
    core.decide(a['approval_id'],'reviewer1',False)
    assert core.execute('bot','email.send',p,'r1',a['approval_id'])['status']=='blocked'

def test_request_id_idempotency():
    p={'customer_id':'C1'}
    assert core.execute('bot','crm.read',p,'same')['status']=='executed'
    assert core.execute('bot','crm.read',p,'same')['status']=='duplicate'
    with core.connect() as c: assert c.execute('SELECT count(*) FROM tool_calls').fetchone()[0]==1

def test_expired_approval():
    p={'to':'x@example.com','body':'hi'};a=core.evaluate('bot','email.send',p)
    with core.connect() as c:c.execute('UPDATE approvals SET expires_at=0 WHERE id=?',(a['approval_id'],))
    assert core.decide(a['approval_id'],'human',True)['status']=='expired'
    assert core.execute('bot','email.send',p,'r1',a['approval_id'])['status']=='blocked'

def test_audit_has_decisions():
    core.evaluate('bot','crm.export',{})
    assert core.recent_audit()[0]['decision']=='block'
