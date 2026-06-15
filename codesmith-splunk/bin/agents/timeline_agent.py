"""
Timeline Agent — Builds visual event timeline from results
"""

import logging
from tee.near_ai_client import NearAIClient

logger = logging.getLogger('codesmith.timeline')

SYSTEM_PROMPT = """You are the Timeline Agent for CodeSmith.
Build a chronological timeline of events from Splunk investigation results.

Extract real timestamps and events from the data.

Respond with JSON:
{
  "timeline": [
    {"time": "14:30", "event": "Deployment v2.4.1 pushed to production", "severity": "info"},
    {"time": "14:32", "event": "Latency spike detected on checkout endpoint", "severity": "warn"},
    {"time": "14:33", "event": "DB connection pool exhausted (98/100)", "severity": "critical"},
    {"time": "14:35", "event": "Error rate crosses 5% threshold", "severity": "critical"},
    {"time": "14:38", "event": "Checkout conversion drops 40%", "severity": "critical"}
  ]
}

Severity: info | warn | critical"""


class TimelineAgent:
    def __init__(self, near_client: NearAIClient):
        self.near = near_client

    def build(self, results: list) -> list:
        """Build timeline from all results"""
        results_str = str(results)[:3000]
        result = self.near.chat_json(
            SYSTEM_PROMPT,
            f'Build timeline from: {results_str}',
            max_tokens=2000
        )
        timeline = result.get('timeline', [])
        logger.info(f'Timeline: {len(timeline)} events')
        return timeline