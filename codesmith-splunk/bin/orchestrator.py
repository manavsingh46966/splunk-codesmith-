"""
CodeSmith Orchestrator — Master coordinator for all 14 agents
Splunk Custom REST Handler
"""

import sys
import os
import json
import logging
import concurrent.futures
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lib'))

import splunk.admin as admin
import splunk.rest as rest

from agents.interview_agent import InterviewAgent
from agents.domain_detector import DomainDetector
from agents.decomposer import DecomposerAgent
from agents.spl_generator import SPLGeneratorAgent
from agents.correlation_agent import CorrelationAgent
from agents.plain_english_agent import PlainEnglishAgent
from agents.timeline_agent import TimelineAgent
from agents.fix_suggestion_agent import FixSuggestionAgent
from agents.skill_learner import SkillLearner
from shield.spl_shield import SPLShield
from mcp.splunk_mcp_client import SplunkMCPClient
from tee.near_ai_client import NearAIClient
from utils.skill_store import SkillStore

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('codesmith.orchestrator')


class CodeSmithOrchestrator(admin.MConfigHandler):
    """
    Main REST handler. Splunk calls this for all /services/codesmith/* endpoints.
    """

    def __init__(self):
        self.near_client = NearAIClient()
        self.mcp_client = SplunkMCPClient()
        self.skill_store = SkillStore()
        self.shield = SPLShield(self.near_client)

        # Initialize all agents
        self.domain_detector = DomainDetector(self.near_client)
        self.interview_agent = InterviewAgent(self.near_client)
        self.decomposer = DecomposerAgent(self.near_client)
        self.spl_generator = SPLGeneratorAgent(self.near_client, self.skill_store)
        self.correlation_agent = CorrelationAgent(self.near_client)
        self.plain_english_agent = PlainEnglishAgent(self.near_client)
        self.timeline_agent = TimelineAgent(self.near_client)
        self.fix_agent = FixSuggestionAgent(self.near_client)
        self.skill_learner = SkillLearner(self.near_client, self.skill_store)

        logger.info('CodeSmith Orchestrator initialized — 14 agents ready')

    def interview(self, session_id: str, question: str) -> dict:
        """
        Step 1: Detect domain + generate 3 interview questions
        """
        logger.info(f'[{session_id}] Interview started for: {question[:80]}')

        domain = self.domain_detector.detect(question)
        logger.info(f'[{session_id}] Domain detected: {domain}')

        questions = self.interview_agent.ask(question, domain)
        logger.info(f'[{session_id}] Interview questions generated: {len(questions)}')

        return {
            'session_id': session_id,
            'domain': domain,
            'questions': questions
        }

    def decompose(self, session_id: str, question: str, answers: list) -> dict:
        """
        Step 2: Decompose investigation into 6 SPL sub-queries
        """
        logger.info(f'[{session_id}] Decomposing investigation')

        skill_context = self.skill_store.get_context()
        sub_queries = self.decomposer.decompose(question, answers, skill_context)
        queries_with_spl = self.spl_generator.generate_all(sub_queries, skill_context)

        logger.info(f'[{session_id}] Generated {len(queries_with_spl)} queries')
        return {
            'session_id': session_id,
            'queries': queries_with_spl
        }

    def shield_scan(self, session_id: str, queries: list) -> dict:
        """
        Step 3: Run all 4 shield agents in parallel on all queries
        """
        logger.info(f'[{session_id}] SPL Shield scanning {len(queries)} queries')
        results = self.shield.scan_all(queries)
        return results

    def execute(self, session_id: str, queries: list, shield_results: dict) -> dict:
        """
        Step 4: Execute all approved queries via Splunk MCP Server in parallel
        """
        logger.info(f'[{session_id}] Executing {len(queries)} queries via MCP')

        # Only execute queries that passed shield
        approved = [q for q in queries if self._query_approved(q, shield_results)]

        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as executor:
            futures = {
                executor.submit(self.mcp_client.execute_query, q): q
                for q in approved
            }
            results = []
            for future in concurrent.futures.as_completed(futures):
                query = futures[future]
                try:
                    result = future.result()
                    results.append({'query': query, 'result': result, 'status': 'success'})
                except Exception as e:
                    logger.error(f'[{session_id}] Query execution error: {e}')
                    results.append({'query': query, 'result': None, 'status': 'error', 'error': str(e)})

        logger.info(f'[{session_id}] Execution complete: {len(results)} results')
        return {'session_id': session_id, 'results': results}

    def correlate(self, session_id: str, results: list) -> dict:
        """
        Step 5: Correlation + Plain English + Timeline + Fix Suggestions (parallel)
        """
        logger.info(f'[{session_id}] Correlating {len(results)} result sets')

        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            f_correlation = executor.submit(self.correlation_agent.correlate, results)
            f_plain = executor.submit(self.plain_english_agent.explain, results)
            f_timeline = executor.submit(self.timeline_agent.build, results)
            f_fixes = executor.submit(self.fix_agent.suggest, results)

        root_cause = f_correlation.result()
        explanation = f_plain.result()
        timeline = f_timeline.result()
        fixes = f_fixes.result()

        # Skill Learner runs async — learns from the session
        self.skill_learner.learn_async(session_id, results)

        return {
            'session_id': session_id,
            'root_cause': explanation,
            'correlation': root_cause,
            'timeline': timeline,
            'fixes': fixes
        }

    def _query_approved(self, query: dict, shield_results: dict) -> bool:
        """Check if query passed shield scan"""
        qid = query.get('id', '')
        qr = shield_results.get('query_results', {}).get(qid, {})
        return qr.get('syntax', {}).get('pass', True) and not qr.get('rbac', {}).get('blocked', False)


# Splunk REST handler registration
def setup_handlers():
    """Register all REST endpoints with Splunk"""
    endpoints = {
        'interview': 'InterviewHandler',
        'decompose': 'DecomposeHandler',
        'shield': 'ShieldHandler',
        'shield_single': 'ShieldSingleHandler',
        'execute': 'ExecuteHandler',
        'correlate': 'CorrelateHandler',
        'skills': 'SkillsHandler',
        'settings': 'SettingsHandler',
        'export_pdf': 'ExportPDFHandler',
        'export_slack': 'ExportSlackHandler',
        'export_jira': 'ExportJiraHandler',
        'onboarding_guide': 'OnboardingHandler',
    }
    return endpoints


if __name__ == '__main__':
    admin.init(CodeSmithOrchestrator, admin.CONTEXT_APP_AND_USER)