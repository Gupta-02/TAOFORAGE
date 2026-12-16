"""Read-only finalized extrinsic inclusion checks for the Bittensor test network."""
import asyncio
from hashlib import blake2b
import json
import re

from websockets.asyncio.client import connect
from subnet_catalog import NETWORK_RPCS


def find_extrinsic(extrinsics,expected):
    for index,encoded in enumerate(extrinsics):
        if not isinstance(encoded,str) or not encoded.startswith('0x'): continue
        raw=bytes.fromhex(encoded[2:])
        if '0x'+blake2b(raw,digest_size=32).hexdigest()==expected.lower(): return index
    return None


async def verify_inclusion(tx_hash,block_number):
    if not re.fullmatch(r'0x[0-9a-fA-F]{64}',tx_hash) or not 0<=block_number<=2**32-1:
        raise ValueError('Invalid transaction hash or block number')
    try:
        async with asyncio.timeout(20):
            async with connect(NETWORK_RPCS['test'],open_timeout=8,max_size=16*1024*1024) as socket:
                counter=0
                async def rpc(method,*params):
                    nonlocal counter
                    counter+=1
                    await socket.send(json.dumps({'jsonrpc':'2.0','id':counter,'method':method,'params':params}))
                    result=json.loads(await socket.recv())
                    if result.get('id')!=counter or 'result' not in result: raise ValueError('RPC rejected request')
                    return result['result']
                head=await rpc('chain_getFinalizedHead')
                finalized=int((await rpc('chain_getHeader',head))['number'],16)
                if block_number>finalized: raise ValueError('Block is not finalized')
                block_hash=await rpc('chain_getBlockHash',block_number)
                block=await rpc('chain_getBlock',block_hash)
                if not block: raise ValueError('Block unavailable')
                index=find_extrinsic(block['block']['extrinsics'],tx_hash)
                if index is None: raise ValueError('Transaction not found in this finalized block')
                return {'network':'test','transaction_hash':tx_hash.lower(),'block_number':block_number,
                        'block_hash':block_hash,'extrinsic_index':index,'status':'finalized inclusion',
                        'dispatch_status':'unverified','plan_match':'unverified'}
    except ValueError:
        raise
    except Exception as error:
        raise RuntimeError('Testnet RPC unavailable') from error
