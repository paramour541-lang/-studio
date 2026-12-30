"""Server-only Supabase PostgREST adapter."""
import os, json, urllib.request, urllib.parse

ALLOWED_TABLES = {
    'nodes', 'edges', 'evidence', 'edge_evidence', 'hypotheses', 'research_log',
    'video_metrics', 'rule_change_proposals', 'studio_projects', 'studio_events', 'studio_problem_bank'
}

def configuration_status():
    """Safe diagnostic: categories only, never raw URL, token or hostname."""
    raw_url=os.environ.get('SUPABASE_URL')
    raw_key=os.environ.get('SUPABASE_SERVICE_KEY') or os.environ.get('SUPABASE_SERVICE_ROLE_KEY')
    if not raw_url: return 'url_missing_or_empty'
    if raw_url != raw_url.strip(): return 'url_has_whitespace'
    if raw_url[:1] in ("'", '"') or raw_url[-1:] in ("'", '"'): return 'url_has_quotes'
    try: u=urllib.parse.urlparse(raw_url)
    except ValueError: return 'url_parse_error'
    if u.scheme!='https': return 'url_scheme_not_https'
    if u.username or u.password: return 'url_contains_credentials'
    if not u.hostname: return 'url_has_no_hostname'
    if not u.hostname.endswith('.supabase.co'): return 'url_host_not_supabase_project'
    if u.path not in ('','/') or u.query or u.fragment: return 'url_contains_path_or_query'
    if not raw_key: return 'service_key_missing_or_empty'
    if raw_key!=raw_key.strip() or raw_key[:1] in ("'", '"'): return 'service_key_has_whitespace_or_quotes'
    return 'configuration_looks_valid'

class Supabase:
    def __init__(self, url=None, key=None):
        self.url = (url or os.environ['SUPABASE_URL']).rstrip('/')
        self.key = key or os.environ.get('SUPABASE_SERVICE_KEY') or os.environ['SUPABASE_SERVICE_ROLE_KEY']
        u = urllib.parse.urlparse(self.url)
        if u.scheme != 'https' or not u.hostname or not u.hostname.endswith('.supabase.co') or u.path or u.query or u.fragment or u.username:
            raise ValueError('Invalid Supabase project URL')

    def request(self, table, query=None, rows=None, method=None, prefer=None):
        if table not in ALLOWED_TABLES:
            raise ValueError('Unknown table')
        method = method or ('POST' if rows is not None else 'GET')
        url = self.url + '/rest/v1/' + table + '?' + urllib.parse.urlencode(query or {}, doseq=True)
        headers = {'apikey': self.key, 'Accept': 'application/json'}
        if not self.key.startswith('sb_secret_'):
            headers['Authorization'] = 'Bearer ' + self.key
        body = None
        if rows is not None:
            headers['Content-Type'] = 'application/json'
            body = json.dumps(rows, ensure_ascii=False).encode('utf-8')
        if prefer:
            headers['Prefer'] = prefer
        elif method == 'POST':
            headers['Prefer'] = 'resolution=ignore-duplicates,return=minimal'
        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        with urllib.request.urlopen(req, timeout=30) as response:
            raw = response.read()
            return json.loads(raw) if raw else None

    def all(self, table, limit=1000):
        out=[]; offset=0
        order = 'edge_id,evidence_id' if table == 'edge_evidence' else 'measured_at.desc' if table == 'video_metrics' else 'created_at.desc' if table in ('rule_change_proposals','studio_events') else 'updated_at.desc' if table == 'studio_projects' else 'id'
        while offset < limit:
            rows = self.request(table, {'select':'*','order':order,'limit':min(500,limit-offset),'offset':offset}) or []
            if not rows: break
            out.extend(rows); offset += len(rows)
            if len(rows) < min(500,limit-(offset-len(rows))): break
        return out

    def graph(self):
        nodes=[dict(r['properties'],id=r['id'],kind=r['type'],label=r['label'],status=r['status']) for r in self.all('nodes')]
        edges=[dict(r['properties'],id=r['id'],source=r['source_id'],target=r['target_id'],relation=r['relation'],status=r['status']) for r in self.all('edges')]
        ids={n['id'] for n in nodes}
        if any(e['source'] not in ids or e['target'] not in ids for e in edges):
            raise ValueError('Inconsistent graph snapshot; retry')
        return {'nodes':nodes,'edges':edges}

    def add(self, table, rows):
        for i in range(0,len(rows),100):
            self.request(table, rows=rows[i:i+100])

    def update(self, table, values, filters):
        self.request(table, query=filters, rows=values, method='PATCH', prefer='return=representation')

    def add_graph(self,nodes,edges):
        self.add('nodes',[dict(id=n['id'],type=n['kind'],label=n['label'],properties=n,status='hypothesis') for n in nodes])
        self.add('edges',[dict(id=e['id'],source_id=e['source'],target_id=e['target'],relation=e['relation'],properties=e,status='hypothesis') for e in edges])

if __name__ == '__main__':
    db=Supabase();g=db.graph();print(json.dumps({'nodes':len(g['nodes']),'edges':len(g['edges']),'evidence':len(db.all('evidence')),'edge_evidence':len(db.all('edge_evidence')),'hypotheses':len(db.all('hypotheses'))}))
