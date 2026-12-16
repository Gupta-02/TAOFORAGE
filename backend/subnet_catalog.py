"""Read public Finney metadata at a finalized block."""
import asyncio
import logging
import json
from hashlib import blake2b

import xxhash
from websockets.asyncio.client import connect
from datetime import datetime, timezone
from time import monotonic

log = logging.getLogger(__name__)
NETWORK = "finney"
CACHE_SECONDS = 60


class DiscoveryUnavailable(Exception):
    pass


FINNEY_RPC = "wss://entrypoint-finney.opentensor.ai:443"
NETWORK_RPCS = {
    "local": "ws://127.0.0.1:9944",
    "finney": FINNEY_RPC,
    "test": "wss://test.finney.opentensor.ai:443",
}


def prefix(item):
    return "0x" + "".join(
        xxhash.xxh64(name, seed=seed).intdigest().to_bytes(8, "little").hex()
        for name in (b"SubtensorModule", item.encode())
        for seed in (0, 1)
    )


def identity_name(value, netuid):
    fallback = "Root" if netuid == 0 else f"Subnet {netuid}"
    if not value:
        return fallback
    raw = bytes.fromhex(value[2:])
    if not raw or raw[0] & 3 > 1:
        return fallback
    width = 1 if raw[0] & 3 == 0 else 2
    length = int.from_bytes(raw[:width], "little") >> 2
    return raw[width:width + length].decode("utf8", errors="replace").strip()[:128] or fallback


async def read_network(network):
    async with connect(NETWORK_RPCS[network], open_timeout=8, close_timeout=1) as socket:
        request_id = 0

        async def rpc(method, *params):
            nonlocal request_id
            request_id += 1
            await socket.send(json.dumps(dict(jsonrpc="2.0", id=request_id, method=method, params=params)))
            response = json.loads(await socket.recv())
            if response.get("id") != request_id or "result" not in response:
                raise DiscoveryUnavailable(f"Finney RPC rejected {method}.")
            return response["result"]

        block = await rpc("chain_getFinalizedHead")
        header = await rpc("chain_getHeader", block)
        block_number = int(header["number"], 16)
        network_prefix = prefix("NetworksAdded")
        keys = []
        cursor = None
        while True:
            page = await rpc("state_getKeysPaged", network_prefix, 256, cursor, block)
            keys.extend(page)
            if len(page) < 256:
                break
            cursor = page[-1]

        subnets = []
        for start in range(0, len(keys), 64):
            batch = [key for key in keys[start:start+64] if len(key) == len(network_prefix)+4]
            if not batch:
                continue
            requested = {}
            for key in batch:
                encoded = bytes.fromhex(key[len(network_prefix):])
                requested[key] = (
                    int.from_bytes(encoded, "little"),
                    prefix("SubnetIdentitiesV3") + blake2b(encoded, digest_size=16).hexdigest() + encoded.hex(),
                    prefix("Tempo") + encoded.hex(),
                    prefix("NetworkRegisteredAt") + encoded.hex(),
                )
            extra = [storage for row in requested.values() for storage in row[1:]]
            values = dict((await rpc("state_queryStorageAt", batch+extra, block))[0]["changes"])
            def number(key):
                value = values.get(key)
                return int.from_bytes(bytes.fromhex(value[2:]), "little") if value else None
            for key, (netuid, name, tempo, registered) in requested.items():
                if values.get(key) == "0x01":
                    subnets.append(dict(netuid=netuid,name=identity_name(values.get(name),netuid),
                        tempo=number(tempo),chain_registered_at=number(registered)))
    if not subnets:
        raise DiscoveryUnavailable("The network returned an empty subnet catalog.")
    return {
        "network": network,
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "block_hash": block,
        "block_number": block_number,
        "source": "Bittensor Subtensor RPC",
        "status": "finalized",
        "subnets": sorted(subnets, key=lambda subnet: subnet["netuid"]),
    }


class SubnetCatalog:
    def __init__(self, network):
        self.network = network
        self.snapshot = None
        self.expires_at = 0
        self.retry_at = 0
        self.lock = asyncio.Lock()

    async def get(self):
        async with self.lock:
            now = monotonic()
            if self.snapshot and now < self.expires_at:
                return self.snapshot
            if now < self.retry_at:
                raise DiscoveryUnavailable("The network is temporarily unavailable. Try again shortly.")
            try:
                snapshot = await asyncio.wait_for(read_network(self.network), timeout=18)
            except Exception as error:
                self.retry_at = monotonic() + 10
                log.warning("%s discovery failed (%s)", self.network, type(error).__name__)
                raise DiscoveryUnavailable("Could not reach the subnet catalog. Try again shortly.") from error
            self.snapshot = snapshot
            self.expires_at = monotonic() + CACHE_SECONDS
            return snapshot


catalog = SubnetCatalog("finney")
test_catalog = SubnetCatalog("test")

local_catalog = SubnetCatalog("local")
