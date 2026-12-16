from types import SimpleNamespace

import pytest

import bittensor_chain


def test_sdk_reads_use_finalized_snapshot(monkeypatch):
    import asyncio

    calls = []
    neuron = SimpleNamespace(uid=4, hotkey="hot", coldkey="cold", validator_permit=True,
                             alpha_stake=SimpleNamespace(rao=23), tao_stake=SimpleNamespace(rao=0),
                             emission=SimpleNamespace(rao=8))

    async def metagraph(netuid):
        calls.append(("metagraph", netuid))
        return SimpleNamespace(netuid=netuid, block=123, name="Test subnet", tempo=99,
                               owner_hotkey="owner hot", owner_coldkey="owner cold", neurons=[neuron])

    async def balance(address):
        calls.append(("balance", address))
        return SimpleNamespace(rao=2**61)

    class Client:
        def __init__(self, endpoint):
            calls.append(("endpoint", endpoint))

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            pass

        async def finalized_block(self):
            return 123

        async def at(self, block):
            calls.append(("at", block))
            return SimpleNamespace(subnets=SimpleNamespace(metagraph=metagraph),
                                   balances=SimpleNamespace(get=balance))

    monkeypatch.setattr(bittensor_chain, "load_sdk", lambda: SimpleNamespace(Subtensor=Client))
    graph = asyncio.run(bittensor_chain.metagraph("test", 12))
    assert graph["network"] == "test" and graph["block_number"] == 123
    assert graph["neurons"][0]["emission"] == {"raw": "8", "unit": "alpha atomic units (SN 12)"}
    assert graph["neurons"][0]["consensus"] is None
    result = asyncio.run(bittensor_chain.balance("local", "address"))
    assert result["balance"] == {"raw": str(2**61), "unit": "RAO"}
    assert calls == [("endpoint", bittensor_chain.NETWORK_RPCS["test"]), ("at",123),
                     ("metagraph",12), ("endpoint", bittensor_chain.NETWORK_RPCS["local"]),
                     ("at",123), ("balance","address")]


def test_snapshot_reads_are_public_but_saves_are_scoped(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'snapshots.db').as_posix()}")
    import api

    async def graph(network, netuid):
        return {"source":"Bittensor SDK","network":network,"netuid":netuid,"block_number":123,
                "status":"finalized","neurons":[]}

    monkeypatch.setattr(api, "chain_metagraph", graph)
    with TestClient(api.app) as client:
        def session():
            token=client.post("/api/v1/guest").raise_for_status().json()["token"]
            return {"Authorization":"Bearer "+token}

        owner, other = session(), session()
        base = "/api/v1/chain/test/subnets/12"
        assert client.get(base+"/metagraph").json()["network"] == "test"
        assert client.post(base+"/snapshots").status_code == 401
        result = client.post(base+"/snapshots",headers=owner).raise_for_status().json()
        repeated = client.post(base+"/snapshots",headers=owner).raise_for_status().json()
        assert repeated["id"] == result["id"]
        history = client.get(base+"/snapshots",headers=owner).json()
        assert history == [{"id":result["id"],"block_number":123}]
        assert client.get(base+"/snapshots",headers=other).json() == []
        assert client.get("/api/v1/chain/finney/subnets/12/snapshots",headers=owner).json() == []
        item = f"/api/v1/chain/snapshots/{result['id']}"
        assert client.get(item,headers=other).status_code == 404
        assert client.get(item,headers=owner).json()["status"] == "historical snapshot"


def test_missing_sdk_is_reported(monkeypatch):
    from importlib.metadata import PackageNotFoundError

    def unavailable(_name):
        raise PackageNotFoundError("bittensor")

    monkeypatch.setattr(bittensor_chain, "version", unavailable)
    with pytest.raises(bittensor_chain.ChainUnavailable, match="unavailable"):
        bittensor_chain.load_sdk()
