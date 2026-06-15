"""
Interview Agent — Asks 3 smart clarifying questions
"""

import logging
from tee.near_ai_client import NearAIClient

logger = logging.getLogger('codesmith.interview')

SYSTEM_PROMPT = """You are the Interview Agent for CodeSmith, a Splunk investigation system.
Your job: given a developer's plain English incident description, generate exactly 3 clarifying questions.

Rules:
- Always ask about: environment (prod/staging/dev), time window, anomaly threshold
- Tailor questions to the specific incident type
- Questions must be answerable in one sentence
- Do not ask obvious questions

Respond with JSON: {"questions": ["question1", "question2", "question3"]}"""


class InterviewAgent:
    def __init__(self, near_client: NearAIClient):
        self.near = near_client

    def ask(self, question: str, domain: str) -> list:
        """Generate 3 clarifying questions for the incident"""
        user_prompt = f"""
Incident description: {question}
Detected domain: {domain}

Generate 3 clarifying questions to help investigate this incident.
"""
        result = self.near.chat_json(SYSTEM_PROMPT, user_prompt)
        questions = result.get('questions', [
            'Which environment is affected — production, staging, or dev?',
            'What is the approximate time window when the issue started?',
            'What threshold defines anomalous behavior for this system?'
        ])
        logger.info(f'Interview Agent: {len(questions)} questions generated')
        return questions[:3]