import sys
sys.path.insert(0, '.')
from tee.near_ai_client import NearAIClient
ai = NearAIClient()
result = ai.chat('You are a Splunk expert. Return JSON only: {"queries": [{"purpose": "test", "spl": "index=_internal | head 5"}]}', 'Give me 2 SPL queries for disk space issues')
print('RESULT:', repr(result))