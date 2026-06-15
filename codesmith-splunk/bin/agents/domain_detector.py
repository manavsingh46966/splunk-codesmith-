"""
Domain Detector — Classifies incident into: deployment / performance / security / error_spike
"""

import logging
from tee.near_ai_client import NearAIClient

logger = logging.getLogger('codesmith.domain')

SYSTEM_PROMPT = """You are the Domain Detector for CodeSmith.
Classify the incident into exactly one domain.

Domains:
- deployment: issues after a code push, release, or config change
- performance: latency, slowness, timeout, resource exhaustion
- security: unauthorized access, anomalous behavior, auth failures
- error_spike: sudden increase in errors, exceptions, 5xx responses
- unknown: cannot determine

Respond with JSON: {"domain": "deployment", "confidence": 0.9, "reasoning": "brief reason"}"""


class DomainDetector:
    def __init__(self, near_client: NearAIClient):
        self.near = near_client

    def detect(self, question: str) -> str:
        """Detect the incident domain"""
        result = self.near.chat_json(SYSTEM_PROMPT, f'Incident: {question}')
        domain = result.get('domain', 'unknown')
        confidence = result.get('confidence', 0.0)
        logger.info(f'Domain: {domain} (confidence: {confidence})')
        return domain