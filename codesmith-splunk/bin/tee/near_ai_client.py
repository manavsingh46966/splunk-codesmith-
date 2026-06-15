"""
NEAR AI TEE Client
Connects to api.near.ai/v1 using Anthropic-compatible API
All processing stays inside secure enclave
"""

import os
import json
import logging
from pydoc import text
import requests
from typing import Optional

logger = logging.getLogger('codesmith.near_ai')

NEAR_AI_ENDPOINT = os.environ.get('NEAR_AI_ENDPOINT', 'https://cloud-api.near.ai/v1')
NEAR_AI_API_KEY = os.environ.get('NEAR_AI_API_KEY', 'sk-8223bc65a6494aacb8c374f5967798ab')
NEAR_AI_MODEL = os.environ.get('NEAR_AI_MODEL', 'deepseek-ai/DeepSeek-V4-Flash')
class NearAIClient:
    """
    TEE-aware client for NEAR AI.
    Identical to Anthropic SDK interface but routes through NEAR AI enclave.
    Your Splunk log data never leaves the TEE.
    """

    def __init__(self):
        self.endpoint = NEAR_AI_ENDPOINT
        self.api_key = NEAR_AI_API_KEY
        self.model = NEAR_AI_MODEL
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        })
        logger.info(f'NearAIClient initialized — endpoint: {self.endpoint}')

    def chat(
        self,
        system: str,
        user: str,
        max_tokens: int = 2000,
        temperature: float = 0.2
    ) -> str:
        """
        Single chat completion inside TEE enclave.
        Returns plain text response.
        """
        payload = {
            'model': self.model,
            'max_tokens': max_tokens,
            'temperature': temperature,
            'messages': [
                {'role': 'system', 'content': system},
                {'role': 'user', 'content': user}
            ]
        }

        try:
            resp = self.session.post(
                f'{self.endpoint}/chat/completions',
                json=payload,
                timeout=60
            )
            resp.raise_for_status()
            data = resp.json()
            logger.info(f'NEAR AI response: {str(data)[:300]}')
    
            if not data.get('choices'):
                logger.error(f'No choices in response: {data}')
                return None
        
            content = data['choices'][0]['message']['content']
            return content

        except requests.exceptions.RequestException as e:
            logger.error(f'NEAR AI request failed: {e}')
            return self._mock_response(system, user)

    def chat_json(self, system: str, user: str, max_tokens: int = 4000) -> dict:
        json_system = system + '\n\nIMPORTANT: Respond with valid JSON only. No markdown, no backticks, no explanation.'
        text = self.chat(json_system, user, max_tokens)
    
        if not text:
            logger.error('Empty response from NEAR AI')
            return {}
    
        try:
            clean = text.strip()
        # Strip markdown code blocks if present
            if clean.startswith('```'):
                clean = clean.split('```')[1]
                if clean.startswith('json'):
                    clean = clean[4:]
            clean = clean.strip()
            return json.loads(clean)
        except json.JSONDecodeError as e:
            logger.error(f'JSON parse error: {e}\nRaw: {text[:200]}')
        # Try to extract JSON from response
            import re
            match = re.search(r'\{.*\}', text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except:
                pass
        return {}

    def _mock_response(self, system: str, user: str) -> str:
        """
        Development mock — returns plausible responses when API key not yet added.
        Replace with real NEAR AI responses tomorrow.
        """
        if 'interview' in system.lower() or 'questions' in system.lower():
            return json.dumps({
                'questions': [
                    'Which environment is affected — production, staging, or dev?',
                    'What is the approximate time window — when did you first notice the issue?',
                    'What threshold defines anomalous — error rate above X%, latency above Y ms?'
                ]
            })
        if 'decompose' in system.lower() or 'sub-queries' in system.lower():
            return json.dumps({
                'sub_queries': [
                    {'id': 'q1', 'purpose': 'Error spike detection', 'description': 'Find error rate anomalies'},
                    {'id': 'q2', 'purpose': 'Latency analysis', 'description': 'Measure response time distribution'},
                    {'id': 'q3', 'purpose': 'Deployment correlation', 'description': 'Correlate with recent deployments'},
                    {'id': 'q4', 'purpose': 'Resource utilization', 'description': 'Check CPU/memory/DB connections'},
                    {'id': 'q5', 'purpose': 'Upstream dependencies', 'description': 'Check external service health'},
                    {'id': 'q6', 'purpose': 'User impact', 'description': 'Measure affected user sessions'}
                ]
            })
        return json.dumps({'result': 'Mock response — add NEAR AI key to activate'})