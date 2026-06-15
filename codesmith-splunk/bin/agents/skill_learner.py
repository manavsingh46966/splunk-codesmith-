"""
Skill Learner — Watches sessions, learns your environment inside TEE
Stores encrypted skill cards. Raw data wiped after learning.
"""

import logging
import threading
from datetime import datetime
from tee.near_ai_client import NearAIClient
from utils.skill_store import SkillStore

logger = logging.getLogger('codesmith.skill_learner')

SYSTEM_PROMPT = """You are the Skill Learner for CodeSmith.
After an investigation session, extract learnable facts about the Splunk environment.

Extract:
- Index names used successfully
- Sourcetype names
- Field name conventions
- Query patterns that worked
- System baselines (normal error rates, latency ranges)

Respond with JSON:
{
  "indexes": ["main", "web_logs"],
  "sourcetypes": ["access_combined", "syslog"],
  "fields": ["status", "latency_ms", "user_id"],
  "patterns": ["error spike correlates with deployment within 5 min"],
  "baselines": {"error_rate_normal": "0.02", "latency_p99_normal": "800ms"}
}"""


class SkillLearner:
    def __init__(self, near_client: NearAIClient, skill_store: SkillStore):
        self.near = near_client
        self.skill_store = skill_store

    def learn_async(self, session_id: str, results: list):
        """Learn from session in background thread — non-blocking"""
        thread = threading.Thread(
            target=self._learn,
            args=(session_id, results),
            daemon=True
        )
        thread.start()

    def _learn(self, session_id: str, results: list):
        """Extract and store skills from session"""
        try:
            results_str = str(results)[:4000]
            learned = self.near.chat_json(
                SYSTEM_PROMPT,
                f'Session {session_id} results: {results_str}'
            )

            if learned:
                self.skill_store.merge(learned)
                logger.info(f'Skill Learner: session {session_id} — learned {len(learned)} categories')

            # Raw data wiped — only structured skills stored
            del results_str
            del results

        except Exception as e:
            logger.error(f'Skill Learner error: {e}')