"""
Decomposer Agent — Breaks investigation into 6 coordinated sub-queries
"""

import logging
from tee.near_ai_client import NearAIClient

logger = logging.getLogger('codesmith.decomposer')

SYSTEM_PROMPT = """You are the Investigation Decomposer for CodeSmith.
Given an incident description and clarifying answers, decompose the investigation into exactly 6 coordinated Splunk sub-queries.

Each sub-query must:
- Investigate a different angle of the incident
- Together form a complete investigation
- Build toward root cause identification

Respond with JSON:
{
  "sub_queries": [
    {"id": "q1", "purpose": "short name", "description": "what this query investigates", "priority": 1},
    ... (6 total)
  ]
}"""


class DecomposerAgent:
    def __init__(self, near_client: NearAIClient):
        self.near = near_client

    def decompose(self, question: str, answers: list, skill_context: dict) -> list:
        """Decompose investigation into 6 sub-queries"""
        answers_text = '\n'.join([f'- {a}' for a in answers if a])
        indexes = skill_context.get('indexes', ['main'])
        sourcetypes = skill_context.get('sourcetypes', ['access_combined'])

        user_prompt = f"""
Incident: {question}

Clarifying answers:
{answers_text}

Known indexes: {', '.join(indexes)}
Known sourcetypes: {', '.join(sourcetypes)}

Decompose this into 6 coordinated investigation sub-queries.
"""
        result = self.near.chat_json(SYSTEM_PROMPT, user_prompt, max_tokens=3000)
        sub_queries = result.get('sub_queries', [])
        logger.info(f'Decomposer: {len(sub_queries)} sub-queries created')
        return sub_queries