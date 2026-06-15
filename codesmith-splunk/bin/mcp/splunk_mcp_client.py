import os, json, logging, requests, time, urllib3
urllib3.disable_warnings()

logger = logging.getLogger('codesmith.mcp')

SPLUNK_HOST = os.environ.get('SPLUNK_HOST', 'localhost')
SPLUNK_PORT = os.environ.get('SPLUNK_PORT', '8089')
SPLUNK_USER = os.environ.get('SPLUNK_USER', 'Manavjeet')
SPLUNK_PASS = os.environ.get('SPLUNK_PASS', 'M@hi2005')

class SplunkMCPClient:
    def __init__(self):
        self.base = f'https://{SPLUNK_HOST}:{SPLUNK_PORT}'
        self.auth = (SPLUNK_USER, SPLUNK_PASS)
        logger.info(f'SplunkMCPClient initialized — {self.base}')

    def _get(self, path, params=None):
        return requests.get(f'{self.base}{path}', auth=self.auth, verify=False, params=params)

    def _post(self, path, data=None):
        return requests.post(f'{self.base}{path}', auth=self.auth, verify=False, data=data)

    def execute_query(self, query, timeout=120):
        spl = query.get('spl', '')
        query_id = query.get('id', 'unknown')
        logger.info(f'Executing {query_id}: {spl[:80]}')
        try:
            spl_search = spl if spl.startswith('|') else f'search {spl}'
            job_resp = self._post('/services/search/jobs', data={
                'search': spl_search,
                'output_mode': 'json',
                'exec_mode': 'normal',
                'earliest_time': query.get('earliest', '-24h'),
                'latest_time': query.get('latest', 'now')
            })
            job_resp.raise_for_status()
            sid = job_resp.json()['sid']
            return self._poll_job(sid, timeout)
        except Exception as e:
            logger.error(f'MCP execute error for {query_id}: {e}')
            return {'results': [], 'error': str(e)}

    def _poll_job(self, sid, timeout):
        elapsed = 0
        while elapsed < timeout:
            r = self._get(f'/services/search/jobs/{sid}', params={'output_mode': 'json'})
            state = r.json()['entry'][0]['content']['dispatchState']
            if state == 'DONE':
                return self._fetch_results(sid)
            elif state == 'FAILED':
                raise Exception(f'Job {sid} failed')
            time.sleep(2)
            elapsed += 2
        raise Exception(f'Timeout after {timeout}s')

    def _fetch_results(self, sid):
        r = self._get(f'/services/search/jobs/{sid}/results', params={'output_mode': 'json', 'count': 100})
        return r.json()