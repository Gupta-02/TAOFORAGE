"""Base Sepolia report attestation preparation and read-only receipt verification."""
import hashlib
import json
import os
import re

import httpx

CHAIN_ID=84532
SELECTOR="0x23c3617f"
TOPIC="0xc2a1098cd108b2b90a21eda618b06f969ae8ec410f1f6a7597efbb8d57d5a489"
RPC="https://sepolia.base.org"


def contract_address():
    address=os.getenv("BASE_ATTESTATION_CONTRACT","").strip()
    return address.lower() if re.fullmatch(r"0x[0-9a-fA-F]{40}",address) and int(address,16) else None


def report_hash(snapshot):
    payload=json.dumps(snapshot,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
    return "0x"+hashlib.sha256(payload.encode("utf8")).hexdigest()


def prepare(snapshot):
    digest=report_hash(snapshot)
    return {"chain_id":CHAIN_ID,"contract":contract_address(),"report_hash":digest,
            "calldata":SELECTOR+digest[2:],"algorithm":"SHA-256 of canonical report JSON"}


async def verify_receipt(tx_hash,expected):
    contract=contract_address()
    if not contract: raise ValueError("Base Sepolia contract is not configured.")
    if not re.fullmatch(r"0x[0-9a-fA-F]{64}",tx_hash): raise ValueError("Invalid transaction hash.")
    try:
        async with httpx.AsyncClient(timeout=15,follow_redirects=False) as client:
            async def rpc(method,params):
                response=await client.post(RPC,json={"jsonrpc":"2.0","id":1,"method":method,"params":params})
                response.raise_for_status()
                return response.json().get("result")
            if int(await rpc("eth_chainId",[]),16)!=CHAIN_ID:
                raise ValueError("RPC network mismatch.")
            receipt=await rpc("eth_getTransactionReceipt",[tx_hash])
            if receipt:
                canonical=await rpc('eth_getBlockByNumber',[receipt['blockNumber'],False])
                finalized=await rpc('eth_getBlockByNumber',['finalized',False])
                if (not canonical or canonical.get('hash')!=receipt.get('blockHash')
                        or not finalized or not finalized.get('number')):
                    raise ValueError('Canonical or finalized block unavailable.')
    except (httpx.HTTPError,TypeError,ValueError) as error:
        raise ValueError("Could not verify the Base Sepolia receipt.") from error
    if not receipt: raise ValueError("Transaction is not mined yet.")
    if (receipt.get("status")!="0x1" or (receipt.get("to") or "").lower()!=contract
            or (receipt.get("transactionHash") or "").lower()!=tx_hash.lower()):
        raise ValueError("Transaction failed or targets a different contract.")
    for log in receipt.get("logs",[]):
        topics=[t.lower() for t in log.get("topics",[])]
        if (log.get("address","").lower()==contract and len(topics)==3
                and topics[0]==TOPIC and topics[1]==expected.lower()):
            return {"transaction_hash":tx_hash.lower(),"block":receipt["blockNumber"],
                    "attester":"0x"+topics[2][-40:],"chain_id":CHAIN_ID,
                    "status":"finalized" if int(finalized['number'],16)>=int(receipt['blockNumber'],16) else "mined"}
    raise ValueError("Matching report attestation event was not found.")
