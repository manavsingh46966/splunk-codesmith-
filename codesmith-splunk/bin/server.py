import sys, json, logging, os
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path

sys.path.insert(0, '.')                           # FIRST

from tee.near_ai_client import NearAIClient
from mcp.splunk_mcp_client import SplunkMCPClient
from agents.skill_learner import SkillLearner     # AFTER
from utils.skill_store import SkillStore

logging.basicConfig(level=logging.INFO)
ai = NearAIClient()
splunk = SplunkMCPClient()
skill_store = SkillStore()
skill_learner = SkillLearner(ai, skill_store)

# --- Stats tracking ---
STATS_FILE = Path(__file__).parent.parent / 'lookups' / 'codesmith_stats.json'

def load_stats():
    try:
        if STATS_FILE.exists():
            return json.loads(STATS_FILE.read_text())
    except:
        pass
    return {'investigations': 0, 'queries_run': 0, 'indexes': [], 'sourcetypes': [], 'patterns': []}

def save_stats(s):
    try:
        STATS_FILE.parent.mkdir(parents=True, exist_ok=True)
        STATS_FILE.write_text(json.dumps(s, indent=2))
    except Exception as e:
        logging.error(f'Stats save error: {e}')

# --- SPL Shield logic (AI-powered, no extra imports needed) ---
def shield_scan(spl):
    spl_lower = spl.lower()
    results = {}

    # SYNTAX — pure AI, needs language understanding
    try:
        r = ai.chat_json(
            'You are a Splunk SPL syntax validator. Check for syntax errors: unclosed quotes, invalid commands, wrong pipe usage, invalid field names. Return ONLY JSON: {"pass": true/false, "warn": false, "detail": "error description or OK"}',
            f'SPL query: {spl}',
            max_tokens=150
        )
        results['syntax'] = r if r else {'pass': True, 'warn': False, 'detail': 'OK'}
    except:
        results['syntax'] = {'pass': True, 'warn': False, 'detail': 'OK'}

    # DATA EXPOSURE — rules catch known patterns, AI catches complex/novel ones
    credential_fields = ['password', 'passwd', 'secret', 'token', 'api_key', 'apikey',
                         'private_key', 'access_key', 'ssn', 'credit_card', 'cvv', 'auth_token']
    rule_hits = [f for f in credential_fields if f in spl_lower]

    try:
        ai_data = ai.chat_json(
            '''You are a strict data security auditor for Splunk. Analyze if this SPL query could expose sensitive data.
Look for: credential fields, PII, encoded secrets, obfuscated sensitive field names, indirect data exposure through joins or lookups, base64 encoded values, env variables containing secrets.
Return ONLY JSON: {"pass": true/false, "warn": true/false, "detail": "specific risk or OK"}''',
            f'SPL query: {spl}',
            max_tokens=200
        )
    except:
        ai_data = None

    if rule_hits:
        detail = f'Rule: sensitive fields detected ({", ".join(rule_hits)})'
        if ai_data and not ai_data.get('pass'):
            detail += f' | AI: {ai_data.get("detail", "")}'
        results['data'] = {'pass': False, 'warn': False, 'detail': detail}
    elif ai_data and not ai_data.get('pass'):
        results['data'] = {'pass': False, 'warn': False, 'detail': f'AI: {ai_data.get("detail", "")}'}
    elif ai_data and ai_data.get('warn'):
        results['data'] = {'pass': True, 'warn': True, 'detail': f'AI warning: {ai_data.get("detail", "")}'}
    else:
        results['data'] = {'pass': True, 'warn': False, 'detail': 'Rule + AI: No sensitive data exposure detected'}

    # RESOURCE — rules catch obvious ones, AI catches complex pipeline issues
    rule_resource_fail = (
        ('index=*' in spl_lower and 'earliest' not in spl_lower) or
        ('index=*' in spl_lower and 'earliest=-90d' in spl_lower) or
        ('index=*' in spl_lower and 'earliest=-30d' in spl_lower) or
        ('transaction' in spl_lower and ('maxspan=90d' in spl_lower or 'maxspan=30d' in spl_lower)) or
        (spl_lower.count('join') >= 2) or
        ('transaction' in spl_lower and 'index=*' in spl_lower)
    )
    rule_resource_warn = (
        not rule_resource_fail and (
            'index=*' in spl_lower or
            ('earliest' not in spl_lower and 'index=main' in spl_lower) or
            'transaction' in spl_lower or
            spl_lower.count('join') >= 1
        )
    )

    try:
        ai_resource = ai.chat_json(
            '''You are a Splunk performance auditor. Analyze this query for resource/performance risks.
Look for: wildcard indexes, missing time filters, unbounded joins/stats/transactions, expensive regex on large indexes, cartesian product risk, recursive lookups, missing limits on large result sets.
Return ONLY JSON: {"pass": true/false, "warn": true/false, "detail": "specific concern or OK"}''',
            f'SPL query: {spl}',
            max_tokens=200
        )
    except:
        ai_resource = None

    if rule_resource_fail:
        detail = 'Rule: wildcard index with no time filter'
        if ai_resource and not ai_resource.get('pass'):
            detail += f' | AI: {ai_resource.get("detail", "")}'
        results['resource'] = {'pass': False, 'warn': False, 'detail': detail}
    elif ai_resource and not ai_resource.get('pass'):
        results['resource'] = {'pass': False, 'warn': False, 'detail': f'AI: {ai_resource.get("detail", "")}'}
    elif rule_resource_warn or (ai_resource and ai_resource.get('warn')):
        detail = []
        if rule_resource_warn:
            detail.append('Rule: missing time filter')
        if ai_resource and ai_resource.get('warn'):
            detail.append(f'AI: {ai_resource.get("detail", "")}')
        results['resource'] = {'pass': True, 'warn': True, 'detail': ' | '.join(detail)}
    else:
        results['resource'] = {'pass': True, 'warn': False, 'detail': 'Rule + AI: No resource concerns'}

    # RBAC — rules catch known restricted indexes, AI catches context-based access violations
    blocked = ['_audit', '_introspection', '_metrics', '_telemetry']
    warned = ['_internal', 'history']
    rule_blocked = [i for i in blocked if i in spl_lower]
    rule_warned = [i for i in warned if i in spl_lower]

    try:
        ai_rbac = ai.chat_json(
            '''You are a Splunk RBAC auditor. Analyze this query for access control violations.
Look for: restricted index access, privilege escalation patterns, accessing other users search history, admin-only indexes, queries that bypass role-based field filters, sensitive lookup table access.
Return ONLY JSON: {"pass": true/false, "warn": true/false, "detail": "specific violation or OK"}''',
            f'SPL query: {spl}',
            max_tokens=200
        )
    except:
        ai_rbac = None

    if rule_blocked:
        detail = f'Rule: restricted index ({", ".join(rule_blocked)})'
        if ai_rbac and not ai_rbac.get('pass'):
            detail += f' | AI: {ai_rbac.get("detail", "")}'
        results['rbac'] = {'pass': False, 'warn': False, 'detail': detail}
    elif ai_rbac and not ai_rbac.get('pass'):
        results['rbac'] = {'pass': False, 'warn': False, 'detail': f'AI: {ai_rbac.get("detail", "")}'}
    elif rule_warned or (ai_rbac and ai_rbac.get('warn')):
        detail = []
        if rule_warned:
            detail.append(f'Rule: elevated privilege index ({", ".join(rule_warned)})')
        if ai_rbac and ai_rbac.get('warn'):
            detail.append(f'AI: {ai_rbac.get("detail", "")}')
        results['rbac'] = {'pass': True, 'warn': True, 'detail': ' | '.join(detail)}
    else:
        results['rbac'] = {'pass': True, 'warn': False, 'detail': 'Rule + AI: No access violations'}

    results['overall_pass'] = all(results[k].get('pass', True) for k in ['syntax', 'data', 'resource', 'rbac'])
    return results


class Handler(BaseHTTPRequestHandler):
    def send_cors(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_cors()
        self.end_headers()

    def do_GET(self):
        path = self.path.split('?')[0]
        if path == '/stats':
            stats = load_stats()
            # Also fetch live Splunk index info
            try:
                r = splunk._get('/services/data/indexes', params={'output_mode': 'json', 'count': 50})
                entries = r.json().get('entry', [])
                live_indexes = [e['name'] for e in entries if not e['name'].startswith('_')]
                stats['live_indexes'] = live_indexes
                stats['indexes_count'] = len(live_indexes)
            except:
                stats['live_indexes'] = stats.get('indexes', [])
                stats['indexes_count'] = len(stats.get('indexes', []))
            # Sourcetypes from main index
            try:
                res = splunk.execute_query({'id': 'st', 'spl': 'index=main | stats count by sourcetype | head 10', 'earliest': '-7d'})
                sts = [row.get('sourcetype', '') for row in res.get('results', [])]
                stats['live_sourcetypes'] = sts
                stats['sourcetypes_count'] = len(sts)
            except:
                stats['sourcetypes_count'] = len(stats.get('sourcetypes', []))
                stats['live_sourcetypes'] = stats.get('sourcetypes', [])
            result = stats
        else:
            result = {'status': 'CodeSmith backend running'}

        resp = json.dumps(result).encode()
        self.send_response(200)
        self.send_cors()
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', len(resp))
        self.end_headers()
        self.wfile.write(resp)

    def do_POST(self):
        length = int(self.headers.get('Content-Length', 0))
        body = json.loads(self.rfile.read(length))
        path = self.path

        try:
            if path == '/interview':
                stats = load_stats()
                stats['investigations'] = stats.get('investigations', 0) + 1
                save_stats(stats)
                result = ai.chat_json(
                    'You are an expert Splunk incident investigator. Ask exactly 3 clarifying questions to better understand the incident. Return JSON only: {"questions": ["q1", "q2", "q3"]}',
                    f'Incident: {body.get("question", "")}'
                )

            elif path == '/decompose':
                result = ai.chat_json(
        'Splunk SPL expert. Return JSON only: {"queries": [{"purpose": "name", "spl": "index=main | ..."}, ...]} — exactly 6 queries.',
        f'Incident: {body.get("question")}\nContext: {body.get("answers")}',
        max_tokens=4000
    )

            elif path == '/execute':
                queries = body.get('queries', [])
                results = {}
                stats = load_stats()
                for i, q in enumerate(queries):
                    query_obj = {'id': f'q{i+1}', 'spl': q.get('spl', ''), 'earliest': '-24h'}
                    res = splunk.execute_query(query_obj)
                    results[f'q{i+1}'] = {
                        'purpose': q.get('purpose', ''),
                        'spl': q.get('spl', ''),
                        'result_count': len(res.get('results', [])),
                        'sample': res.get('results', [])[:3]
                    }
                    spl = q.get('spl', '')
                    if 'index=' in spl:
                        idx = spl.split('index=')[1].split()[0].strip()
                        if idx not in stats.get('indexes', []):
                            stats.setdefault('indexes', []).append(idx)
                stats['queries_run'] = stats.get('queries_run', 0) + len(queries)
                save_stats(stats)
                result = {'executed': len(queries), 'results': results}

            elif path == '/correlate':
                result = ai.chat_json(
                    'You are a senior SRE. Analyze this incident and query results. Provide root cause, timeline, and fixes. Return JSON only: {"root_cause": "...", "timeline": [{"time": "HH:MM", "event": "..."}], "fixes": ["fix1", "fix2", "fix3"]}',
                    f'Incident: {body.get("question")}\nQuery results: {json.dumps(body.get("results", {}))[:2000]}',
                    max_tokens=4000
                )
                skill_learner.learn_async(
                    body.get('question', ''),
                    list(body.get('results', {}).values())
                )



            elif path == '/shield':
                spl = body.get('spl', '')
                result = shield_scan(spl)

            else:
                result = {"error": "unknown endpoint"}

        except Exception as e:
            logging.error(f'Error on {path}: {e}')
            result = {"error": str(e)}

        resp = json.dumps(result).encode()
        self.send_response(200)
        self.send_cors()
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', len(resp))
        self.end_headers()
        self.wfile.write(resp)

    def log_message(self, format, *args):
        logging.info(f'{self.path} {args}')

print('CodeSmith backend running on http://localhost:5001')
HTTPServer(('0.0.0.0', 5001), Handler).serve_forever()
