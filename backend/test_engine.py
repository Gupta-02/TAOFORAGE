import os,tempfile
from hypothesis import given, strategies as st
from engine import Config,evaluate,fixtures
from fastapi.testclient import TestClient

def config(q=68,s='Cached response'):
    return Config(subnet='SN 01',version='Local simulation v1',scenario=s,quality=q)

@given(st.integers(1,100),st.sampled_from(list(fixtures)))
def test_metrics(q,s):
    c=config(q,s)
    out=evaluate(c)
    assert out==evaluate(c)
    assert evaluate(c,True)['delta']<=0
    for side in ['baseline','observed']:
        assert abs(sum(x['weight'] for x in out[side])-100)<.005
        assert sorted(x['rank'] for x in out[side])==list(range(1,9))

def test_private_runs(tmp_path,monkeypatch):
    monkeypatch.setenv('DATABASE_URL','sqlite:///'+str(tmp_path/'test.db'))
    from api import app
    client=TestClient(app)
    def guest():
        return {'Authorization':client.post('/api/guest').json()['token']}
    a,b=guest(),guest()
    async def catalog_snapshot():
        return {"network":"finney","observed_at":"2026-12-15T00:00:00Z",
                "subnets":[{"name":"Test subnet","netuid":12}]}
    from api import catalog
    monkeypatch.setattr(catalog,'get',catalog_snapshot)
    assert client.get('/api/subnets/discovery').status_code==200
    assert client.get('/api/subnets').status_code==401
    assert client.get('/api/subnets/discovery',headers=a).json()['subnets'][0]['netuid']==12
    assert client.post('/api/subnets',headers=a,json={'netuid':13}).status_code==404
    assert client.post('/api/subnets',headers=a,json={'netuid':'12'}).status_code==422
    assert client.post('/api/subnets',headers=a,json={'netuid':12}).status_code==201
    assert client.post('/api/subnets',headers=a,json={'netuid':12}).status_code==409
    assert client.get('/api/subnets',headers=a).json()[0]['network']=='finney'
    assert client.get('/api/subnets',headers=b).json()==[]
    from api import test_catalog
    async def test_snapshot():
        return {"network":"test","observed_at":"2026-12-15T00:00:00Z",
                "subnets":[{"name":"Test network subnet","netuid":12}]}
    monkeypatch.setattr(test_catalog,'get',test_snapshot)
    assert client.get('/api/subnets/discovery?network=test',headers=a).json()['network']=='test'
    assert client.post('/api/subnets',headers=a,json={'netuid':12,'network':'test'}).status_code==201
    assert client.post('/api/subnets',headers=a,json={'netuid':12,'network':'test'}).status_code==409
    assert {row['network'] for row in client.get('/api/subnets',headers=a).json()}=={'finney','test'}
    assert client.get('/api/subnets/discovery?network=unknown',headers=a).status_code==422
    async def unavailable_catalog():
        from subnet_catalog import DiscoveryUnavailable
        raise DiscoveryUnavailable("Finney is temporarily unavailable.")
    monkeypatch.setattr(catalog,'get',unavailable_catalog)
    assert client.get('/api/subnets/discovery',headers=a).status_code==503
    assert client.get('/api/subnets',headers=a).json()[0]['netuid']==12


    assert client.get('/api/state').status_code==401
    missing=config().model_copy(update={'subnet':'Unknown subnet'})
    for path in ('baseline','run'):
        assert client.post(f'/api/v1/{path}',headers=a,json=missing.model_dump()).status_code==400
    assert client.get('/api/v1/state',headers={'Authorization':'Bearer '+a['Authorization']}).status_code==200

    key=client.post('/api/run',headers=a,json=config().model_dump()).json()['id']
    assert client.post(f'/api/replay/{key}',headers=b).status_code==404
    assert client.post(f'/api/replay/{key}',headers=a).json()['match']
    fix=client.post(f'/api/fix/{key}',headers=a,json={'note':'Apply cap'}).json()
    assert fix['verified'] and fix['result']['actual']==68
    assert client.post('/api/run',headers=a,json={'quality':555}).status_code==422
    report_id=client.post(f'/api/reports/{key}',headers=a).json()['id']
    assert client.get(f'/api/reports/{report_id}',headers=b).status_code==404
    assert client.post(f'/api/reports/{key}',headers=b).status_code==404
    snapshot=client.get(f'/api/reports/{report_id}',headers=a).json()
    assert snapshot['fix']['verified'] and snapshot['replay']['match']
    assert snapshot['provenance']['dataset']=='synthetic-eight/v1'
    pdf=client.get(f'/api/reports/{report_id}?format=pdf',headers=a)
    assert pdf.headers['content-type']=='application/pdf'
    assert pdf.content.startswith(b'%PDF-')
    client.post(f'/api/fix/{key}',headers=a,json={'note':'Second verification'})
    assert client.get(f'/api/reports/{report_id}',headers=a).json()==snapshot
    client.post('/api/logout',headers=a)
    assert client.get('/api/state',headers=a).status_code==401

def test_durable_limit(tmp_path):
    import pytest
    from fastapi import HTTPException
    from sqlalchemy import MetaData, create_engine
    from request_limits import consume, define_buckets

    location='sqlite:///'+str(tmp_path/'limits.db')
    first=create_engine(location)
    schema=MetaData()
    buckets=define_buckets(schema)
    schema.create_all(first)
    consume(first,buckets,"login",2)
    consume(create_engine(location),buckets,"login",2)
    with pytest.raises(HTTPException) as response:
        consume(first,buckets,"login",2)
    assert response.value.status_code==429
    assert 1<=int(response.value.headers['Retry-After'])<=60
    consume(first,buckets,"register",2)

