"""Opt-in public testnet and mainnet checks. This script cannot submit transactions."""
import argparse
import asyncio

from bittensor_chain import ChainUnavailable, balance, metagraph
from subnet_catalog import DiscoveryUnavailable, catalog, local_catalog, test_catalog


async def main(require_sdk):
    catalogs = (catalog, test_catalog, local_catalog)
    for item, result in zip(catalogs, await asyncio.gather(
            *(entry.get() for entry in catalogs), return_exceptions=True)):
        if isinstance(result, DiscoveryUnavailable) and item.network == "local":
            print("Local development node unavailable.")
            continue
        if isinstance(result, Exception):
            raise result
        assert result["network"] == item.network and result["block_number"] >= 0
        assert result["subnets"]
        print(f"{item.network}: finalized block {result['block_number']}, {len(result['subnets'])} subnets")

    try:
        graph = await metagraph("test", 1)
        assert graph is not None and graph["neurons"] and graph["netuid"] == 1
        account = graph["neurons"][0]["coldkey"]
        wallet = await balance("test", account)
        assert wallet["balance"]["unit"] == "RAO"
        print(f"SDK testnet: {len(graph['neurons'])} neurons; balance read at finalized block {wallet['block_number']}.")
    except ChainUnavailable as error:
        if require_sdk:
            raise
        print(f"SDK live checks unavailable: {error}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--require-sdk", action="store_true")
    asyncio.run(main(parser.parse_args().require_sdk))
