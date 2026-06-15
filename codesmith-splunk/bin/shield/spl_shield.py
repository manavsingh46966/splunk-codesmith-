"""
SPL Shield — Runs 4 security agents in parallel on all queries
"""

import logging
import concurrent.futures
from tee.near_ai_client import NearAIClient
from shield.data_exposure_agent import DataExposureAgent
from shield.resource_agent import ResourceAgent
from shield.rbac_agent import RBACAgent
from shield.syntax_agent import SyntaxAgent

logger = logging.getLogger('codesmith.shield')


class SPLShield:
    """Orchestrates 4 shield agents in parallel"""

    def __init__(self, near_client: NearAIClient):
        self.data_agent = DataExposureAgent(near_client)
        self.resource_agent = ResourceAgent(near_client)
        self.rbac_agent = RBACAgent(near_client)
        self.syntax_agent = SyntaxAgent(near_client)

    def scan_all(self, queries: list) -> dict:
        """Scan all queries with all 4 agents simultaneously"""
        all_spl = [q.get('spl', '') for q in queries]
        combined_spl = '\n\n'.join(all_spl)

        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            f_data = executor.submit(self.data_agent.scan, combined_spl)
            f_resource = executor.submit(self.resource_agent.scan, queries)
            f_rbac = executor.submit(self.rbac_agent.scan, queries)
            f_syntax = executor.submit(self.syntax_agent.scan, all_spl)

        results = {
            'data': f_data.result(),
            'resource': f_resource.result(),
            'rbac': f_rbac.result(),
            'syntax': f_syntax.result(),
            'overall_pass': True
        }

        results['overall_pass'] = all(
            results[k].get('pass', True)
            for k in ['data', 'resource', 'rbac', 'syntax']
        )

        logger.info(f'Shield scan complete — overall: {"PASS" if results["overall_pass"] else "FAIL"}')
        return results

    def scan_single(self, query_spl: str) -> dict:
        """Scan a single query — used by SPL Shield panel"""
        return self.scan_all([{'spl': query_spl, 'id': 'single'}])