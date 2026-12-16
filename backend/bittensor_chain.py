"""Read-only adapter for the documented Bittensor v11 Subtensor interface."""
import asyncio
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
import logging
from dataclasses import asdict, is_dataclass
from decimal import Decimal

from subnet_catalog import NETWORK_RPCS

SDK_VERSION = "11.3.11"
CORE_VERSION = "0.1.19"
logger = logging.getLogger(__name__)
_slots = asyncio.Semaphore(3)


class ChainUnavailable(Exception):
    pass


def load_sdk():
    try:
        installed = version("bittensor")
        if installed != SDK_VERSION or version('bittensor-core') != CORE_VERSION:
            raise ChainUnavailable(f"Install Bittensor SDK {SDK_VERSION} for typed chain reads.")
        import bittensor
    except ChainUnavailable:
        raise
    except Exception as error:
        raise ChainUnavailable(f"Bittensor SDK {SDK_VERSION} is unavailable on this server.") from error
    return bittensor


def dependency_status():
    """Report installed versions without importing the SDK or contacting a chain."""
    packages = {}
    for name in ('bittensor', 'bittensor-core'):
        try:
            packages[name] = version(name)
        except PackageNotFoundError:
            packages[name] = None
    return {"required_version": SDK_VERSION, "packages": packages,
            "status": "installed" if packages == {'bittensor': SDK_VERSION, 'bittensor-core': CORE_VERSION} else "unavailable",
            "network_verified": False}


def _amount(balance, unit):
    return None if balance is None else {"raw": str(balance.rao), "unit": unit}


def _snapshot(network, block):
    return dict(source="Bittensor SDK", sdk_version=SDK_VERSION, network=network,
                block_number=block, status="finalized", observed_at=datetime.now(timezone.utc).isoformat())


async def _read(network, operation):
    sdk = load_sdk()
    try:
        async with asyncio.timeout(18):
            async with _slots:
                async with sdk.Subtensor(NETWORK_RPCS[network]) as client:
                    block = await client.finalized_block()
                    pinned = await client.at(block)
                    return await operation(pinned, _snapshot(network, block))
    except ChainUnavailable:
        raise
    except Exception as error:
        logger.warning("Bittensor SDK read failed on %s (%s)", network, type(error).__name__)
        raise ChainUnavailable("The selected chain could not serve the finalized SDK read.") from error


async def metagraph(network, netuid):
    async def query(pinned, meta):
        graph = await pinned.subnets.metagraph(netuid)
        if graph is None:
            return None
        if graph.netuid != netuid or graph.block != meta["block_number"]:
            raise ChainUnavailable("Metagraph provenance did not match the requested subnet and block.")
        rows = []
        subnet_unit = "RAO" if netuid == 0 else f"alpha atomic units (SN {netuid})"
        for neuron in graph.neurons:
            fields = {key: getattr(neuron,key,None) for key in (
                "uid","hotkey","coldkey","active","validator_permit","rank","trust",
                "consensus","incentive","dividends","last_update","axon","validator_trust",
                "pruning_score","registration_block")}
            fields.update(
                alpha_stake=_amount(neuron.alpha_stake,subnet_unit),
                tao_stake=_amount(neuron.tao_stake,"RAO"),
                emission=_amount(neuron.emission,subnet_unit),
            )
            rows.append(fields)
        return dict(meta, netuid=netuid, name=graph.name, tempo=graph.tempo,
                    owner_hotkey=graph.owner_hotkey, owner_coldkey=graph.owner_coldkey, neurons=rows)
    return await _read(network, query)


async def balance(network, address):
    async def query(pinned, meta):
        amount = await pinned.balances.get(address)
        return dict(meta,address=address,balance=_amount(amount,"RAO"))
    return await _read(network, query)


def encode_chain_value(value):
    if value is None or isinstance(value,(str,int,float,bool)): return value
    if isinstance(value,Decimal): return str(value)
    if hasattr(value,'rao'): return {'atomic':str(value.rao),'unit':str(getattr(value,'unit','unspecified'))}
    if hasattr(value,'model_dump'): return encode_chain_value(value.model_dump())
    if is_dataclass(value): return encode_chain_value(asdict(value))
    if isinstance(value,dict): return {str(k):encode_chain_value(v) for k,v in value.items()}
    if isinstance(value,(tuple,list)): return [encode_chain_value(v) for v in value]
    raise ChainUnavailable('The SDK returned an unsupported value type.')


async def subnet_intelligence(network,netuid,view,page=1,mechid=0):
    if view not in ('hyperparameters','weights','bonds'): raise ValueError('Unsupported view')
    async def query(pinned,meta):
        name='subnet_hyperparameters' if view=='hyperparameters' else view
        params={'netuid':netuid}
        if view!='hyperparameters': params['mechid']=mechid
        value=encode_chain_value(await pinned.read(name,**params))
        if value is None: return dict(meta,netuid=netuid,view=view,data=None)
        if view!='hyperparameters' and isinstance(value,dict):
            items=sorted(value.items(),key=lambda pair:int(pair[0]))
            start=(page-1)*25
            return dict(meta,netuid=netuid,view=view,mechid=mechid,page=page,total_rows=len(items),
                        data=dict(items[start:start+25]))
        return dict(meta,netuid=netuid,view=view,data=value)
    return await _read(network,query)


async def portfolio(network,address):
    async def query(pinned,meta):
        stakes=await pinned.read('stake_for_coldkey',coldkey_ss58=address)
        delegated=await pinned.read('delegated',coldkey_ss58=address)
        return dict(meta,address=address,stakes=encode_chain_value(stakes),delegations=encode_chain_value(delegated),
                    valuation_note='Amounts are subnet-denominated; no fiat valuation or realized returns.')
    return await _read(network,query)


async def identity_roles(network,address):
    async def query(pinned,meta):
        owner=await pinned.read('hotkey_owner',hotkey_ss58=address)
        owned=await pinned.read('owned_hotkeys',coldkey_ss58=address)
        registered=await pinned.read('netuids_for_hotkey',hotkey_ss58=address)
        return dict(meta,address=address,hotkey_owner=encode_chain_value(owner),
                    owned_hotkeys=encode_chain_value(owned),registered_netuid=encode_chain_value(registered),
                    note='On-chain relationships do not prove wallet control.')
    return await _read(network,query)
