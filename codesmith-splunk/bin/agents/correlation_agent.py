"""
Correlation Agent — Reads all 6 results together, finds root cause
"""

import logging
import json
from tee.near_ai_client import NearAIClient

logger = logging.getLogger('codesmith.correlation')

SYSTEM_PROMPT = """You are the Correlation Agent for CodeSmith.
You receive results from 6 parallel Splunk queries. Your job: find connections, identify root cause.

Respond with JSON:
{
  "root_cause": "one sentence root cause",
  "confidence": 0.85,
  "evidence": ["evidence point 1", "evidence point 2"],
  "causal_chain": ["first event", "second event", "third event"]
}"""


class CorrelationAgent:
    def __init__(self, near_client: NearAIClient):
        self.near = near_client

    def correlate(self, results: list) -> dict:
        """Correlate all query results to find root cause"""
        results_summary = self._summarize_results(results)
        user_prompt = f"""
Here are the results from 6 parallel Splunk queries:

{results_summary}

Analyze these results together. Find the causal chain. Identify the root cause.
"""
        result = self.near.chat_json(SYSTEM_PROMPT, user_prompt, max_tokens=2000)
        logger.info(f'Correlation: root cause = {result.get("root_cause", "unknown")}')
        return result

    def _summarize_results(self, results: list) -> str:
        lines = []
        for r in results:
            query = r.get('query', {})
            result_data = r.get('result', {})
            events = result_data.get('results', [])[:5]  # First 5 events
            lines.append(f'Query {query.get("id","?")} ({query.get("purpose","?")}):')
            lines.append(f'  Events: {json.dumps(events, indent=2)[:500]}')
        return '\n'.join(lines)