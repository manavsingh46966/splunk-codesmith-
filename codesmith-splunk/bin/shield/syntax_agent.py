"""
Syntax Agent — Validates SPL syntax before execution
"""

import re
import logging
from tee.near_ai_client import NearAIClient

logger = logging.getLogger('codesmith.shield.syntax')

REQUIRED_ELEMENTS = ['index=', 'sourcetype=', '|']
DANGEROUS_COMMANDS = ['delete', 'drop', 'truncate']


class SyntaxAgent:
    def __init__(self, near_client: NearAIClient):
        self.near = near_client

    def scan(self, spl_list: list) -> dict:
        """Validate syntax for all SPL queries"""
        errors = []
        warnings = []

        for i, spl in enumerate(spl_list):
            spl_lower = spl.lower().strip()

            # Check for dangerous commands
            for cmd in DANGEROUS_COMMANDS:
                if f'| {cmd}' in spl_lower or spl_lower.startswith(cmd):
                    errors.append(f'Query {i+1}: dangerous command "{cmd}" detected — blocked')

            # Check basic structure
            if not spl_lower:
                errors.append(f'Query {i+1}: empty query')
                continue

            if '|' not in spl_lower:
                warnings.append(f'Query {i+1}: no pipe commands — results may be unformatted')

            # Check unclosed brackets
            if spl_lower.count('[') != spl_lower.count(']'):
                errors.append(f'Query {i+1}: unbalanced brackets')

            if spl_lower.count('"') % 2 != 0:
                errors.append(f'Query {i+1}: unclosed quote')

        if errors:
            return {
                'pass': False,
                'warn': False,
                'detail': '; '.join(errors[:3]),
                'errors': errors,
                'warnings': warnings
            }

        if warnings:
            return {
                'pass': True,
                'warn': True,
                'detail': '; '.join(warnings[:2]),
                'errors': [],
                'warnings': warnings
            }

        return {
            'pass': True,
            'warn': False,
            'detail': f'All {len(spl_list)} queries syntax valid',
            'errors': [],
            'warnings': []
        }