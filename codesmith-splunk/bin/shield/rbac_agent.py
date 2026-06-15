"""
RBAC Agent — Checks user has permission to access queried indexes
"""

import logging
from tee.near_ai_client import NearAIClient

logger = logging.getLogger('codesmith.shield.rbac')

# Restricted indexes — queries against these require elevated permissions
RESTRICTED_INDEXES = [
    '_internal', '_audit', '_introspection', 'security', 'pci', 'hipaa'
]


class RBACAgent:
    def __init__(self, near_client: NearAIClient):
        self.near = near_client

    def scan(self, queries: list, user_role: str = 'user') -> dict:
        """Check RBAC permissions for all queried indexes"""
        violations = []

        for q in queries:
            spl = q.get('spl', '').lower()
            for restricted in RESTRICTED_INDEXES:
                if f'index={restricted}' in spl or f'index = {restricted}' in spl:
                    violations.append(
                        f'Query {q.get("id","?")}: accesses restricted index "{restricted}"'
                    )

        if violations:
            return {
                'pass': False,
                'warn': False,
                'blocked': True,
                'detail': f'RBAC violation: {"; ".join(violations)}',
                'violations': violations
            }

        return {
            'pass': True,
            'warn': False,
            'blocked': False,
            'detail': 'All indexes within user permissions',
            'violations': []
        }