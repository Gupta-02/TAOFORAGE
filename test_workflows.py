import secrets
from fastapi.testclient import TestClient


def test_workspace_onboarding_and_evidence(monkeypatch):
    from api import app, catalog
    client=TestClient(app)
    suffix=secrets.token_hex(5)
    def account(prefix):
        name=prefix+suffix
        response=client.post('/api/v1/auth/register',json={'name':name,'password':'long-test-password'})
        assert response.status_code==200
        return name,{'Authorization':'Bearer '+response.json()['token']}
    owner,auth=account('owner')
    viewer,view=account('viewer')
    _,other=account('other')
    space=client.post('/api/v1/workspaces',headers=auth,json={'name':'Test workspace'})
    assert space.status_code==201
    key=space.json()['id']
    scoped={**auth,'X-Workspace-ID':key}
    read={**view,'X-Workspace-ID':key}
    denied={**other,'X-Workspace-ID':key}
    assert client.get('/api/v1/state',headers=denied).status_code==404
    assert client.post(f'/api/v1/workspaces/{key}/members',headers=auth,
        json={'name':viewer,'role':'viewer'}).status_code==201
    assert client.post(f'/api/v1/workspaces/{key}/members',headers=auth,
        json={'name':viewer,'role':'viewer'}).status_code==409
    assert client.get('/api/v1/state',headers=read).status_code==200
    assert client.post('/api/v1/workspaces',headers=view,json={'name':'Separate'}).status_code==201
    assert client.post('/api/v1/run',headers=read,json={}).status_code==403
    async def snapshot():
        return {'network':'finney','observed_at':'2026-12-15T00:00:00Z',
                'subnets':[{'netuid':12,'name':'Local test'}]}
    monkeypatch.setattr(catalog,'get',snapshot)
    assert client.post('/api/v1/subnets',headers=scoped,json={'netuid':12}).status_code==201
    base='/api/v1/subnets/finney/12/validators'
    version={'version':'Local simulation v1'}
    assert client.post(base,headers=scoped,json=version).status_code==201
    assert client.post(base,headers=scoped,json=version).status_code==409
    config={'subnet':'Finney SN 12',**version,'scenario':'Cached response','quality':68}
    assert client.post('/api/v1/run',headers=scoped,json=config).status_code==409
    assert client.post(base+'/validate',headers=scoped,json=version).json()['mode']=='local simulation'
    assert client.post('/api/v1/baseline',headers=scoped,json=config).status_code==200
    draft=client.post('/api/v1/assessments',headers=scoped,json=config).json()['id']
    assert client.get(f'/api/v1/assessments/{draft}',headers=read).json()['status']=='Draft'
    assert client.post(f'/api/v1/assessments/{draft}/run',headers=other).status_code==404
    run=client.post('/api/v1/run',headers=scoped,json=config).json()['id']
    found=client.get('/api/v1/findings',headers=read).json()['items']
    assert len(found)==1 and found[0]['run_id']==run
    finding=found[0]['id']
    assert client.post(f'/api/v1/findings/from-run/{run}',headers=scoped).json()['id']==finding
    assert client.post(f'/api/v1/findings/{finding}/status',headers=read,json={'status':'acknowledged'}).status_code==403
    assert client.post(f'/api/v1/findings/{finding}/status',headers=scoped,json={'status':'acknowledged'}).status_code==200
    assert client.get('/api/v1/findings',headers=other).json()['total']==0
    assert client.post(f'/api/v1/replay/{run}',headers=scoped).json()['match']
    for candidate,expected in [('Local simulation v1','Still reproducible'),
                               ('Quality cap v2','Fixed under tested conditions')]:
        mitigation=client.post('/api/v1/mitigations',headers=scoped,
            json={'run':run,'version':candidate,'note':'Candidate test'}).json()['id']
        assert client.post(f'/api/v1/mitigations/{mitigation}/verify',headers=other).status_code==404
        verification=client.post(f'/api/v1/mitigations/{mitigation}/verify',headers=scoped).json()
        assert verification['status']==expected
    assert client.post(f'/api/v1/fix/{run}',headers=scoped,json={'note':'Quality cap'}).json()['verified']
    report=client.post(f'/api/v1/reports/{run}',headers=scoped).json()['id']
    assert client.get(f'/api/v1/reports/{report}?format=pdf',headers=read).content.startswith(b'%PDF-')
    assert client.get(f'/api/v1/reports/{report}',headers=other).status_code==404
    no_excess=client.post('/api/v1/run',headers=scoped,json={**config,'quality':100}).json()['id']
    assert client.post(f'/api/v1/findings/from-run/{no_excess}',headers=scoped).status_code==400
    assert client.get('/api/v1/findings',headers=scoped).json()['total']==1
    saved_report = client.get(f'/api/v1/reports/{report}',headers=scoped).json()
    context = saved_report['provenance']['chain_context']
    assert context['network'] == 'finney' and context['netuid'] == 12
    assert context['scoring_scope'] == 'Bundled local adapter'
    execution=client.post(f'/api/v1/assessments/{draft}/run',headers=scoped).json()['id']
    assert client.get(f'/api/v1/assessments/{execution}',headers=read).json()['assessment']==draft
    from api import test_catalog
    async def test_snapshot():
        return {'network':'test','observed_at':'2026-12-15T00:00:00Z',
                'subnets':[{'netuid':12,'name':'Test chain subnet'}]}
    monkeypatch.setattr(test_catalog,'get',test_snapshot)
    assert client.post('/api/v1/subnets',headers=scoped,json={'netuid':12,'network':'test'}).status_code==201
    plan={'netuid':12,'hotkey':'5GrwvaEF5zXb26Fz9rcQpDWS57CtERHpNehXCPcNoHGKutQY','max_burn_tao':'1.25'}
    assert client.post('/api/v1/testnet/hotkey-plans',headers=scoped,json=plan).status_code==201
    assert client.post('/api/v1/testnet/hotkey-plans',headers=other,json=plan).status_code==404
    assert client.post('/api/v1/testnet/hotkey-plans',headers=scoped,json={**plan,'hotkey':'bad'}).status_code==422
    assert client.get(f'/api/v1/reports/{report}/base',headers=read).status_code==200
    assert client.get(f'/api/v1/reports/{report}/base',headers=other).status_code==404
    balanced=client.post('/api/v1/run',headers=scoped,json={**config,'dataset':'synthetic-balanced/v1'}).json()['id']
    assert client.post(f'/api/v1/replay/{balanced}',headers=scoped).json()['match']
    assert client.post(f'/api/v1/workspaces/{key}/members/revoke',headers=auth,
        json={'name':viewer}).status_code==200
    assert client.get('/api/v1/state',headers=read).status_code==404
