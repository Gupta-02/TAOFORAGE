import asyncio
from decimal import Decimal

import httpx
import pytest

import base_attestation as base
from testnet_registration import valid_hotkey, commands

HOTKEY="5GrwvaEF5zXb26Fz9rcQpDWS57CtERHpNehXCPcNoHGKutQY"
ADDRESS="0x"+"12"*20
TX="0x"+"34"*32


def test_hotkey_plan():
    assert valid_hotkey(HOTKEY)
    assert not valid_hotkey(HOTKEY[:-1]+"1")
    plan=commands(12,HOTKEY,Decimal("1.25"))
    assert "--network test" in plan["preview_command"]
    assert "--max-burn-tao 1.25" in plan["preview_command"]
    assert plan["preview_command"].endswith("--dry-run")
    with pytest.raises(ValueError):
        commands(0,HOTKEY,Decimal("1"))
    with pytest.raises(ValueError):
        commands(12,HOTKEY+";",Decimal("1"))


def test_base_receipt(monkeypatch):
    monkeypatch.setenv("BASE_ATTESTATION_CONTRACT",ADDRESS)
    digest=base.report_hash({"b":2,"a":1})
    assert digest==base.report_hash({"a":1,"b":2})
    assert base.prepare({"a":1,"b":2})["calldata"]=="0x23c3617f"+digest[2:]
    receipt={"status":"0x1","to":ADDRESS,"transactionHash":TX,"blockNumber":"0x10","blockHash":TX,
             "logs":[{"address":ADDRESS,"topics":[base.TOPIC,digest,"0x"+"00"*12+ADDRESS[2:]]}]}
    def handler(request):
        import json
        method=json.loads(request.content)["method"]
        result=hex(base.CHAIN_ID) if method=="eth_chainId" else (
            {'hash':TX,'number':'0x11'} if method=='eth_getBlockByNumber' else receipt)
        return httpx.Response(200,json={"result":result})
    client=httpx.AsyncClient
    monkeypatch.setattr(base.httpx,"AsyncClient",lambda **kwargs:client(
        transport=httpx.MockTransport(handler),**kwargs))
    assert asyncio.run(base.verify_receipt(TX,digest))["status"]=="finalized"
    with pytest.raises(ValueError,match="Matching"):
        asyncio.run(base.verify_receipt(TX,"0x"+"ff"*32))
    receipt["status"]="0x0"
    with pytest.raises(ValueError,match="failed"):
        asyncio.run(base.verify_receipt(TX,digest))
