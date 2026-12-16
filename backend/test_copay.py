"""CoPay read-only contract and failure tests; no paid fetch or signing."""
import asyncio
import pytest

import copay_client as client


CATALOG = {'resources':[{'id':'spot-price','title':'Spot price','method':'GET',
                         'ttlSeconds':86400,'example':{'query':{'symbol':'BTCUSDT'}}}]}
QUOTE = {'resource':'spot-price','canonical':'GET price?symbol=BTCUSDT',
         'rails':[{'rail':'hedera-testnet','decision':'BUY_NOW','due':'11500'}]}


def run(coroutine):
    return asyncio.run(coroutine)


def test_catalog_quote_and_no_payment(monkeypatch):
    client._cache = None
    calls=[]
    async def fake(path,params=None,headers=None):
        calls.append((path,params,headers))
        return CATALOG if path=='/v1/catalog' else QUOTE
    monkeypatch.setattr(client,'_fetch',fake)
    first=run(client.catalog())
    assert first['resources'][0]['id']=='spot-price'
    assert run(client.catalog()) is first
    result=run(client.quote_resource('spot-price',{'symbol':'BTCUSDT'},15,0,'0.02'))
    assert result['payment_status']=='quote_only'
    assert calls[-1][0]=='/v1/quote/spot-price'
    assert calls[-1][2]['CoPay-Max-Price']=='0.02'
    assert all('/v1/r/' not in path for path,_,_ in calls)


@pytest.mark.parametrize('resource,params,age,rail',[
    ('../admin',{},0,None),('missing',{},0,None),
    ('spot-price',{'unknown':'x'},0,None),('spot-price',{'symbol':'x'},90000,None),
    ('spot-price',{'symbol':'x'},0,'wrong'),
])
def test_rejects_invalid_quote_inputs(monkeypatch,resource,params,age,rail):
    client._cache={'source':client.origin(),'resources':CATALOG['resources']};client._cache_until=float('inf')
    with pytest.raises(ValueError):
        run(client.quote_resource(resource,params,age,0,None,rail))


def test_catalog_failure_does_not_fabricate_data(monkeypatch):
    client._cache=None
    async def bad(*args,**kwargs): return {'unexpected':[]}
    monkeypatch.setattr(client,'_fetch',bad)
    with pytest.raises(client.CoPayUnavailable,match='schema'):
        run(client.catalog())


def test_rejects_untrusted_origin(monkeypatch):
    monkeypatch.setenv('COPAY_ORIGIN','http://127.0.0.1:9999')
    with pytest.raises(client.CoPayUnavailable,match='official gateway'):
        client.origin()


def test_catalog_cache_is_scoped_to_gateway(monkeypatch):
    client._cache=None
    calls=[]
    async def fake(*args,**kwargs):
        calls.append(client.origin())
        return CATALOG
    monkeypatch.setattr(client,'_fetch',fake)
    monkeypatch.setenv('COPAY_ORIGIN','https://copay-testnet.akuti.xyz')
    assert run(client.catalog())['source'].endswith('testnet.akuti.xyz')
    monkeypatch.setenv('COPAY_ORIGIN','https://copay-mainnet.akuti.xyz')
    assert run(client.catalog())['source'].endswith('mainnet.akuti.xyz')
    assert len(calls)==2
    client._cache=None


def test_public_account_and_stats_contract(monkeypatch):
    address='0x'+'0'*40
    async def fake(path,params=None,headers=None):
        if path.startswith('/v1/account/'):
            return {'agent':address,'creditsUsd':{'tachi':'0'},'history':[]}
        return {'rails':[],'purchases':0,'consumers':0}
    monkeypatch.setattr(client,'_fetch',fake)
    assert run(client.account(address))['account']['creditsUsd']['tachi']=='0'
    assert run(client.stats())['stats']['purchases']==0
    with pytest.raises(ValueError):run(client.account('bad-address'))


def test_public_api_quote_and_failure(tmp_path,monkeypatch):
    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine
    from database_migrations import migrate
    monkeypatch.setenv('DATABASE_URL','sqlite:///'+(tmp_path/'copay-import.db').as_posix())
    import api
    database=create_engine('sqlite:///'+(tmp_path/'copay.db').as_posix())
    migrate(database,api.meta)
    monkeypatch.setattr(api,'db',database)
    async def listing():
        return {'source':client.origin(),'observed_at':'2026-12-16T00:00:00Z',**CATALOG}
    async def quoted(*args):
        return {'source':client.origin(),'observed_at':'2026-12-16T00:00:00Z',
                'resource':CATALOG['resources'][0],'quote':QUOTE,'payment_status':'quote_only'}
    monkeypatch.setattr(api,'copay_catalog',listing)
    monkeypatch.setattr(api,'copay_quote_resource',quoted)
    with TestClient(api.app) as browser:
        assert browser.get('/api/v1/integrations/copay/catalog').json()['resources'][0]['id']=='spot-price'
        response=browser.post('/api/v1/integrations/copay/quote/spot-price',json={'params':{'symbol':'BTCUSDT'}})
        assert response.status_code==200 and response.json()['payment_status']=='quote_only'
        assert browser.post('/api/v1/integrations/copay/quote/spot-price',json={'max_wait_seconds':1000}).status_code==422
        async def failed(): raise client.CoPayUnavailable('CoPay unavailable')
        monkeypatch.setattr(api,'copay_catalog',failed)
        assert browser.get('/api/v1/integrations/copay/catalog').status_code==503
    database.dispose()


def test_research_plan_persists_and_isolates_without_payment(tmp_path,monkeypatch):
    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine,select
    from database_migrations import migrate
    import api
    database=create_engine('sqlite:///'+(tmp_path/'research.db').as_posix())
    migrate(database,api.meta)
    monkeypatch.setattr(api,'db',database)
    calls=[]
    async def listing():
        calls.append('catalog')
        return {'source':'https://copay-testnet.akuti.xyz','observed_at':'2026-12-16T00:00:00Z',
                'resources':CATALOG['resources']}
    async def quoted(resource_id,params,*args):
        calls.append(('quote',resource_id,params))
        return {'source':'https://copay-testnet.akuti.xyz','observed_at':'2026-12-16T00:00:01Z',
                'quote':QUOTE,'payment_status':'quote_only'}
    monkeypatch.setattr(api,'copay_catalog',listing)
    monkeypatch.setattr(api,'copay_quote_resource',quoted)
    with TestClient(api.app) as browser:
        route='/api/v1/integrations/copay/research'
        assert browser.post(route,json={'question':'BTC price'}).status_code==401
        first=browser.post('/api/v1/guest').json()['token']
        second=browser.post('/api/v1/guest').json()['token']
        headers={'Authorization':first}
        plan=browser.post(route,json={'question':'BTC spot price'},headers=headers)
        assert plan.status_code==200
        saved=plan.json()
        assert saved['payment_status']=='disabled'
        assert saved['recommendations'][0]['status']=='quoted_only'
        assert saved['recommendations'][0]['params']=={'symbol':'BTCUSDT'}
        assert browser.get(route,headers=headers).json()[0]['id']==saved['id']
        assert browser.get(route,headers={'Authorization':second}).json()==[]
        no_match=browser.post(route,json={'question':'unknown topic'},headers=headers).json()
        assert no_match['recommendations']==[] and 'id' not in no_match
        assert len(browser.get(route,headers=headers).json())==1
        assert calls==['catalog',('quote','spot-price',{'symbol':'BTCUSDT'}),'catalog']
        with database.connect() as conn:
            assert len(conn.execute(select(api.records).where(api.records.c.kind=='copay_research')).all())==1
    database.dispose()
