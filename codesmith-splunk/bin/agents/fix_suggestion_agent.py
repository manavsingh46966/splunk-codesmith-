"""
Fix Suggestion Agent — Recommends specific, actionable fixes
"""

import logging
from tee.near_ai_client import NearAIClient

logger = logging.getLogger('codesmith.fix')

SYSTEM_PROMPT = """You are the Fix Suggestion Agent for CodeSmith.
Based on investigation results, provide specific actionable fixes.

Rules:
- Be specific: include exact config values, commands, or code changes
- Prioritize by impact: most critical fix first
- Include immediate fix AND preventive measure

Respond with JSON:
{
  "fixes": [
    "Immediate: Increase DB connection pool size from 100 to 250 in database.yml (pool: 250)",
    "Immediate: Add connection timeout of 30s to prevent pool exhaustion (timeout: 30000)",
    "Rollback: If issue persists, rollback v2.4.1 with: kubectl rollout undo deployment/checkout",
    "Preventive: Add DB connection pool monitoring alert when > 80% utilized",
    "Preventive: Load test deployment with pool size before pushing to production"
  ]
}"""


class FixSuggestionAgent:
    def __init__(self, near_client: NearAIClient):
        self.near = near_client

    def suggest(self, results: list) -> list:
        """Generate fix suggestions"""
        results_str = str(results)[:3000]
        result = self.near.chat_json(
            SYSTEM_PROMPT,
            f'Investigation results: {results_str}',
            max_tokens=2000
        )
        fixes = result.get('fixes', ['Investigation complete — see correlation results for details'])
        logger.info(f'Fix Agent: {len(fixes)} suggestions generated')
        return fixes