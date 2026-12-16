import pytest

import scoring_artifacts as artifacts
from engine import Config
from trusted_scoring import Observation
from validator_sandbox import ApprovedImage, command


def test_archived_policy_integrity_and_behavior():
    saved=artifacts.artifact('Trusted scorer v1')
    digest=artifacts.digest(saved)
    policy=artifacts.restore(saved,digest)
    row=Observation(0,'current','old',68,100)
    assert artifacts.score(policy,row)==100
    assert artifacts.score(artifacts.artifact('Trusted scorer v2')['policy'],row)==0
    with pytest.raises(ValueError,match='integrity'):
        artifacts.restore({**saved,'version':'tampered'},digest)


def test_sandbox_has_no_host_mounts_or_network():
    image=ApprovedImage('sha256:'+'a'*64,'b'*64)
    args=command(image,'test-container')
    assert args[args.index('--network')+1]=='none'
    assert '--read-only' in args and '--cap-drop' in args and '--pids-limit' in args
    assert '--volume' not in args and '--privileged' not in args and '--env' not in args
    with pytest.raises(ValueError): ApprovedImage('example:latest','b'*64)


def test_extrinsic_inclusion_hash():
    from hashlib import blake2b
    from chain_receipts import find_extrinsic
    encoded='0x010203'
    expected='0x'+blake2b(bytes.fromhex(encoded[2:]),digest_size=32).hexdigest()
    assert find_extrinsic(['0x00',encoded],expected)==1
    assert find_extrinsic([encoded],'0x'+'00'*32) is None


def test_sqlite_backup_restore(tmp_path):
    import sqlite3
    from database_backup import copy_database
    source,backup,restored=(tmp_path/name for name in ('source.db','backup.db','restored.db'))
    with sqlite3.connect(source) as db:
        db.execute('CREATE TABLE evidence (value TEXT)')
        db.execute("INSERT INTO evidence VALUES ('persisted')")
    copy_database(source,backup)
    copy_database(backup,restored)
    with sqlite3.connect(restored) as db:
        assert db.execute('SELECT value FROM evidence').fetchone()==('persisted',)
    with pytest.raises(ValueError): copy_database(source,backup)


def test_supervised_scoring_and_deadline():
    from assessment_worker import run_bundled, ExecutionCancelled
    from engine import evaluate
    config=Config(subnet='Test',version='Trusted scorer v1',scenario='Cached response',quality=68)
    assert run_bundled(config,lambda:True)==evaluate(config)
    with pytest.raises(ExecutionCancelled): run_bundled(config,lambda:False)
    with pytest.raises(TimeoutError): run_bundled(config,lambda:True,timeout=0)


def test_replay_archive_and_queue_fencing(tmp_path,monkeypatch):
    from sqlalchemy import create_engine,delete,select,update
    from fastapi.testclient import TestClient
    import api
    import assessment_worker as worker
    db=create_engine('sqlite:///'+(tmp_path/'post.db').as_posix())
    api.meta.create_all(db)
    monkeypatch.setattr(api,'db',db)
    monkeypatch.setattr(worker,'db',db)
    with TestClient(api.app) as client:
        token=client.post('/api/v1/guest').json()['token']
        headers={'Authorization':'Bearer '+token}
        def post(path,body=None,code=200):
            r=client.post('/api/v1/'+path,headers=headers,json=body)
            assert r.status_code==code,r.text
            return r.json()
        adapter={'subnet':'Archived','version':'Trusted scorer v1'}
        post('adapter',adapter)
        config={**adapter,'scenario':'Cached response','quality':68}
        draft=post('assessments',config,201)['id']
        post(f'assessments/{draft}/queue',code=202)
        post(f'assessments/{draft}/run',code=409)
        assert worker.work_once(supervise=True)
        job=client.get(f'/api/v1/assessments/{draft}/job',headers=headers).json()
        assert job['status']=='Completed'
        assert post(f'assessments/{draft}/run')['id']==job['run_id']
        monkeypatch.setitem(artifacts.POLICIES,'Trusted scorer v1',
            {'contract':'bounded-score/v1','require_query_match':True,'cap_quality':True})
        assert post(f"replay/{job['run_id']}")['match']
        assert client.get(f'/api/v1/assessments/{draft}/logs',headers=headers).json()
        with db.begin() as conn:
            conn.execute(delete(api.scoring_artifacts))
        post(f"replay/{job['run_id']}",code=409)
        cancelled=post('assessments',config,201)['id']
        post(f'assessments/{cancelled}/queue',code=202)
        with db.begin() as conn:
            conn.execute(update(api.assessment_jobs).where(api.assessment_jobs.c.draft_id==cancelled)
                         .values(status='Running',claim='old',attempts=1))
        assert post(f'assessments/{cancelled}/cancel')['status']=='Cancelled'
        assert not worker.work_once(supervise=True)
        with db.begin() as conn:
            pin=conn.execute(select(api.records.c.id,api.records.c.data).where(api.records.c.kind=='trusted_pin')).first()
            conn.execute(update(api.records).where(api.records.c.id==pin.id)
                         .values(data={**pin.data,'digest':'0'*64}))
        post('baseline',config,code=409)
        assert post('adapters/repin',adapter)['digest']
        assert post('baseline',config)
