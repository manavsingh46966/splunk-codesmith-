"""
Data Exposure Agent — Flags PII, passwords, API keys in query results
"""

import re
import logging
from tee.near_ai_client import NearAIClient

logger = logging.getLogger('codesmith.shield.data')

# Patterns to detect sensitive data in SPL
SENSITIVE_PATTERNS = [
    (r'password', 'Password field detected'),
    (r'api[_-]?key', 'API key field detected'),
    (r'secret', 'Secret field detected'),
    (r'token', 'Token field detected'),
    (r'ssn|social.security', 'SSN pattern detected'),
    (r'credit.card|cvv', 'Payment data pattern detected'),
    (r'\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b', 'Credit card number pattern'),
    (r'email\s*=|email\s*like', 'Email field exposed'),
]


class DataExposureAgent:
    def __init__(self, near_client: NearAIClient):
        self.near = near_client

    def scan(self, spl: str) -> dict:
        """Scan SPL for potential data exposure"""
        spl_lower = spl.lower()
        findings = []

        for pattern, description in SENSITIVE_PATTERNS:
            if re.search(pattern, spl_lower):
                findings.append(description)

        if findings:
            return {
                'pass': False,
                'warn': True,
                'detail': f'Potential exposure: {"; ".join(findings)}',
                'findings': findings
            }

        return {
            'pass': True,
            'warn': False,
            'detail': 'No sensitive data patterns detected',
            'findings': []
        }