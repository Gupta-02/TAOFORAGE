"""Fresh databases only. No real wallet, provider or validator input."""
import time
import pytest
from sqlalchemy import create_engine,insert,select
from fastapi.testclient import TestClient


@pytest.fixture
def local(tmp_path,monkeypatch):
    monkeypatch.setenv('DATABASE_URL','sqlite:///'+(tmp_path/'temp.db').as_posix())
    import api,assessment_worker
    from database_migrations import migrate
    db=create_engine('sqlite:///'+(tmp_path/'accept.db').as_posix())
    migrate(db,api.meta)
    monkeypatch.setattr(api,'db',db)
    monkeypatch.setattr(assessment_worker,'db',db)
    with TestClient(api.app) as client:
        yield api,client
    db.dispose()


def test_wallet_namespace_exclusive(local):
    a,c=local
    address='wallet.0x'+'ab'*20
    for name in [address,'0x'+'ab'*20,'bittensor.5'+'A'*47]:
        for op in ('login','register'):
            assert c.post('/api/v1/auth/'+op,json={'name':name,'password':'example-test-password'}).status_code==422
    with a.db.begin() as conn:
        conn.execute(insert(a.users).values(name=address,password='ambiguous',role='owner'))
        token=a.issue(conn,address)['token']
    assert c.get('/api/v1/state',headers={'Authorization':token}).status_code==401


def test_worker_retry_renewal_and_timeout(local,monkeypatch):
    a,c=local
    import assessment_worker as w
    h={'Authorization':c.post('/api/v1/guest').json()['token']}
    def draft():
        config=dict(subnet='SN 01',version='Local simulation v1',scenario='Cached response',quality=68)
        key=c.post('/api/v1/assessments',headers=h,json=config).raise_for_status().json()['id']
        c.post(f'/api/v1/assessments/{key}/queue',headers=h).raise_for_status()
        return key
    key=draft()
    def unavailable(config,owned): raise OSError('unavailable')
    monkeypatch.setattr(w,'run_bundled',unavailable)
    for expected in ('Queued','Queued','Failed'):
        assert w.work_once(supervise=True)
        assert c.get(f'/api/v1/assessments/{key}/job',headers=h).json()['status']==expected
    key=draft()
    def timeout(config,owned):
        with monkeypatch.context() as sub:
            start=time.monotonic()
            sub.setattr(w.time,'monotonic',lambda:start+45)
            assert owned()
        with a.db.connect() as conn:
            assert conn.execute(select(a.assessment_jobs.c.lease_until).where(a.assessment_jobs.c.draft_id==key)).scalar()>1000
        raise TimeoutError()
    monkeypatch.setattr(w,'run_bundled',timeout)
    assert w.work_once(now=100,supervise=True)
    assert c.get(f'/api/v1/assessments/{key}/job',headers=h).json()['error']=='Assessment timed out'


def test_offline_auth_and_contract(local,monkeypatch,tmp_path):
    import json,offline_jobs,validator_sandbox
    from scoring_artifacts import digest
    a,c=local
    manifest=dict(name='Example',version='1',image='sha256:'+'a'*64,source_sha256='b'*64,
                  contract='bounded-score/v1',provenance='controlled test')
    path=tmp_path/'catalog.json'
    path.write_text(json.dumps([manifest]))
    monkeypatch.setenv('TAOFORGE_VALIDATOR_REGISTRY',str(path))
    url='/api/v1/offline-evaluations'
    pin={'sha256':digest(manifest)}
    batch=dict(pin,request_id='request123456',observations=[dict(miner=0,expected_query='q',answered_query='q',quality=42,submitted_metric=41)])
    assert c.post(url,json=batch).status_code==401
    assert c.post(url,json=batch,headers={'Authorization':c.post('/api/v1/guest').json()['token']}).status_code==403
    with a.db.begin() as conn:
        def account(suffix):
            name='wallet.0x'+suffix*40
            conn.execute(insert(a.users).values(name=name,role='owner'))
            return {'Authorization':a.issue(conn,name)['token']}
        owner,other=account('a'),account('b')
    assert c.post(url,json=batch,headers=owner).status_code==409
    assert c.post('/api/v1/external-adapters/pin',headers=owner,json=pin).status_code==200
    key=c.post(url,json=batch,headers=owner).json()['id']
    assert c.post(url,json=batch,headers=owner).json()['id']==key
    assert c.get(url,headers=other).json()==[]
    assert c.post(url+'/'+key+'/cancel',headers=other).status_code==409
    monkeypatch.setattr(validator_sandbox,'execute',lambda *a,**kw:{'scores':[1000]})
    assert offline_jobs.work_once()
    assert c.get(url,headers=owner).json()[0]['status']=='Failed'
    monkeypatch.setattr(validator_sandbox,'execute',lambda *a,**kw:{'scores':[41]})
    key=c.post(url,json={**batch,'request_id':'request123457'},headers=owner).json()['id']
    assert offline_jobs.work_once()
    assert c.post(url+'/'+key+'/replay',headers=owner,json={'request_id':'request123458'}).status_code==202
    assert offline_jobs.work_once()
    assert c.get(url,headers=owner).json()[0]['result']['match']
    path.write_text('[]')
    assert c.post(url+'/'+key+'/replay',headers=owner,json={'request_id':'request123459'}).status_code==409


def test_upgrade_checksums(local,tmp_path):
    from database_migrations import MIGRATIONS,migrate
    from sqlalchemy import text
    import json
    a,_=local
    db=create_engine('sqlite:///'+(tmp_path/'upgrade.db').as_posix())
    with db.begin() as conn:
        for statement in json.loads((MIGRATIONS/'0001_initial.json').read_bytes())['sqlite']:
            conn.exec_driver_sql(statement)
        conn.execute(insert(a.users).values(name='existing',role='owner'))
    migrate(db,a.meta)
    migrate(db,a.meta)
    with db.begin() as conn:
        assert conn.execute(select(a.users.c.name)).scalar()=='existing'
        conn.execute(text("UPDATE schema_migrations SET checksum='invalid' WHERE version='0002_offline_evaluations'"))
    with pytest.raises(RuntimeError,match='checksum'): migrate(db,a.meta)
    db.dispose()
