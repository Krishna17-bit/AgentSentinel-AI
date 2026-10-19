"""Minimal synchronous Python SDK for an AgentSentinel gateway."""
import uuid
import httpx
class SentinelClient:
    def __init__(self,base_url,api_key):
        self.base_url=base_url.rstrip('/');self.api_key=api_key
    def _post(self,path,data):
        r=httpx.post(self.base_url+path,json=data,headers={'X-API-Key':self.api_key},timeout=10)
        r.raise_for_status();return r.json()
    def evaluate(self,subject,action,payload):
        return self._post('/api/evaluate',{'subject':subject,'action':action,'payload':payload,'request_id':str(uuid.uuid4())})
    def execute(self,subject,action,payload,approval_id=None):
        return self._post('/api/execute',{'subject':subject,'action':action,'payload':payload,'request_id':str(uuid.uuid4()),'approval_id':approval_id})
