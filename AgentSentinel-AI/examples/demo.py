import os,uuid
from agentsentinel import core
core.initialize()
for action,payload in [('crm.read',{'customer_id':'C42'}),('crm.export',{'all_contacts':True}),('email.send',{'to':'demo@example.test','body':'Hello'}),('refund.issue',{'amount':2500,'currency':'USD'})]:
    ev=core.evaluate('demo-bot',action,payload)
    print('EVALUATE',action,ev)
    if ev['decision']=='review':
        core.decide(ev['approval_id'],'demo-reviewer',True)
    out=core.execute('demo-bot',action,payload,str(uuid.uuid4()),ev['approval_id'])
    print('EXECUTE',out)
print('Audit events:',len(core.recent_audit()))
