"""
SPL Generator Agent — Converts sub-query descriptions into actual SPL
Uses Skill Learner context for your specific index/field names
"""

import logging
import concurrent.futures
from tee.near_ai_client import NearAIClient
from utils.skill_store import SkillStore

logger = logging.getLogger('codesmith.spl_generator')

SYSTEM_PROMPT = """You are the SPL Generator for CodeSmith.
Generate optimized Splunk SPL queries based on sub-query descriptions.

Rules:
- Use real index names and sourcetypes from the skill context
- Always include time bounds using earliest/latest
- Use fields from skill context when available
- Optimize for performance — avoid wildcard-heavy searches on large indexes
- Include comments in SPL using backtick notation

Respond with JSON:
{
  "id": "q1",
  "purpose": "purpose text",
  "spl": "index=main sourcetype=access_combined | ...",
  "estimated_events": 10000,
  "time_range": "last 2 hours"
}"""


class SPLGeneratorAgent:
    def __init__(self, near_client: NearAIClient, skill_store: SkillStore):
        self.near = near_client
        self.skill_store = skill_store

    def generate_all(self, sub_queries: list, skill_context: dict) -> list:
        """Generate SPL for all sub-queries in parallel"""
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as executor:
            futures = {
                executor.submit(self._generate_one, sq, skill_context): sq
                for sq in sub_queries
            }
            results = []
            for future in concurrent.futures.as_completed(futures):
                try:
                    results.append(future.result())
                except Exception as e:
                    logger.error(f'SPL generation error: {e}')

        results.sort(key=lambda x: x.get('priority', 99))
        return results

    def _generate_one(self, sub_query: dict, skill_context: dict) -> dict:
        """Generate SPL for a single sub-query"""
        context_str = self._format_context(skill_context)
        user_prompt = f"""
Sub-query to implement:
ID: {sub_query.get('id')}
Purpose: {sub_query.get('purpose')}
Description: {sub_query.get('description')}

Your Splunk environment context:
{context_str}

Generate the SPL query for this sub-query.
"""
        result = self.near.chat_json(SYSTEM_PROMPT, user_prompt)
        merged = {**sub_query, **result}
        logger.info(f'SPL generated for {sub_query.get("id")}: {str(result.get("spl",""))[:60]}...')
        return merged

    def _format_context(self, ctx: dict) -> str:
        lines = []
        if ctx.get('indexes'): lines.append(f'Indexes: {", ".join(ctx["indexes"])}')
        if ctx.get('sourcetypes'): lines.append(f'Sourcetypes: {", ".join(ctx["sourcetypes"])}')
        if ctx.get('fields'): lines.append(f'Key fields: {", ".join(ctx["fields"][:10])}')
        return '\n'.join(lines) if lines else 'No context yet — use standard Splunk defaults'