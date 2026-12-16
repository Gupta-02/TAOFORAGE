import asyncio
import httpx
import pytest

import taostats_client as tao


@pytest.fixture(autouse=True)
def reset_client(monkeypatch):
    monkeypatch.setattr(tao, "client", tao.TaoStatsClient())


def test_key_required(monkeypatch):
    monkeypatch.delenv("TAOSTATS_API_KEY", raising=False)
    assert not tao.configured()
    with pytest.raises(tao.TaostatsUnavailable, match="Set TAOSTATS_API_KEY"):
        asyncio.run(tao.subnet_details(12))


def test_details_and_auth_header(monkeypatch):
    monkeypatch.setenv("TAOSTATS_API_KEY", "test-secret")
    calls = []
    def handler(request):
        calls.append(request)
        assert request.headers["Authorization"] == "test-secret"
        assert request.url.params["netuid"] == "12"
        data = ({"netuid": 12, "subnet_name": "Test"} if "identities" in request.url.path
                else {"netuid": 12, "price": "0.25", "tao_in_pool": "1000000000"})
        return httpx.Response(200, json={"data": [data]})
    client = httpx.AsyncClient
    monkeypatch.setattr(tao.httpx, "AsyncClient",
                        lambda **kwargs: client(transport=httpx.MockTransport(handler), **kwargs))
    result = asyncio.run(tao.subnet_details(12))
    assert asyncio.run(tao.subnet_details(12)) == result
    assert len(calls) == 2
    assert result["identity"]["subnet_name"] == "Test"
    assert result["pool"]["tao_in_pool"] == "1000000000"
    assert "test-secret" not in str(result)


@pytest.mark.parametrize("status, message", [(401, "rejected"), (429, "rate limit"), (500, "could not serve")])
def test_provider_errors_are_sanitized(monkeypatch, status, message):
    monkeypatch.setenv("TAOSTATS_API_KEY", "test-secret")
    client = httpx.AsyncClient
    monkeypatch.setattr(tao.httpx, "AsyncClient", lambda **kwargs: client(
        transport=httpx.MockTransport(lambda request: httpx.Response(status, text="test-secret")), **kwargs))
    with pytest.raises(tao.TaostatsUnavailable, match=message) as error:
        asyncio.run(tao.subnet_details(12))
    assert "test-secret" not in str(error.value)

def test_rate_limit_respects_retry_after_without_recontacting_provider(monkeypatch):
    monkeypatch.setenv("TAOSTATS_API_KEY", "testing")
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(429, headers={"Retry-After": "27"})

    client = httpx.AsyncClient
    monkeypatch.setattr(tao.httpx, "AsyncClient",
        lambda **kwargs: client(transport=httpx.MockTransport(handler), **kwargs))
    for _ in range(2):
        with pytest.raises(tao.TaostatsUnavailable) as error:
            asyncio.run(tao.subnet_details(12))
        assert error.value.retry_after == 27
    assert len(requests) == 1


def test_documented_metrics_network_and_metagraph_paths(monkeypatch):
    monkeypatch.setenv("TAOSTATS_API_KEY", "testing")
    paths = []

    def handler(request):
        paths.append(request.url.path)
        if request.url.path.endswith("/history"):
            assert request.url.params["page"] == "2" and request.url.params["frequency"] == "by_day"
        return httpx.Response(200, json={"data": [{"netuid": 12, "uid": 3,
            "validator_permit": True, "emission": "0", "block_number": 100,
            "timestamp": "2026-12-15T00:00:00Z", "private_fixture": "omit"}]})

    client = httpx.AsyncClient
    monkeypatch.setattr(tao.httpx, "AsyncClient",
        lambda **kwargs: client(transport=httpx.MockTransport(handler), **kwargs))
    assert asyncio.run(tao.subnet_metrics(12))["rows"][0]["emission"] == "0"
    assert asyncio.run(tao.subnet_neurons(12))["rows"][0]["validator_permit"] is True
    network = asyncio.run(tao.network_stats())["rows"][0]
    assert network["block_number"] == 100 and "private_fixture" not in network
    history = asyncio.run(tao.subnet_history(12, 2))
    assert history["page"] == 2 and history["network"] == "finney"
    assert paths == ["/v1/subnets/metrics", "/v1/subnets/metagraph", "/v1/network/stats", "/v1/subnets/history"]


def test_research_paths_and_pagination(monkeypatch):
    monkeypatch.setenv('TAOSTATS_API_KEY','test-only')
    paths=[]
    def handler(request):
        paths.append(request.url.path)
        return httpx.Response(200,json={'data':[{'timestamp':'2026-12-15','balance_total':'42','netuid':12}],
            'pagination':{'current_page':2,'next_page':3,'prev_page':1}})
    client=httpx.AsyncClient
    monkeypatch.setattr(tao.httpx,'AsyncClient',lambda **kw:client(transport=httpx.MockTransport(handler),**kw))
    assert asyncio.run(tao.account_history('address',2))['pagination']['next_page']==3
    asyncio.run(tao.validator_history('hotkey',2))
    asyncio.run(tao.alpha_portfolio('address'))
    asyncio.run(tao.price_history(2))
    asyncio.run(tao.subnet_trades(12,2))
    assert paths==['/v1/accounts/address/history','/v1/validators/performance/hotkey/history',
                   '/v1/alpha/portfolio','/v1/price/history','/v1/subnets/trades']
