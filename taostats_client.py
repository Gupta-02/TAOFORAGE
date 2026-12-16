"""Read-only, bounded TaoStats v1 client with process-local caching."""
import asyncio
import os
from collections import OrderedDict
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from time import monotonic

import httpx

BASE_URL = "https://api.taostats.io/v1"
CACHE_SECONDS = 60
MAX_CACHE_ENTRIES = 128


class TaostatsUnavailable(Exception):
    def __init__(self, message, retry_after=None):
        super().__init__(message)
        self.retry_after = retry_after


class TaoStatsClient:
    def __init__(self):
        self.cache = OrderedDict()
        self.lock = asyncio.Lock()
        self.backoff_until = 0

    async def read(self, path, params, fields, max_rows=None):
        key = api_key()
        if not key:
            raise TaostatsUnavailable("Set TAOSTATS_API_KEY on the API server and restart it.")
        requested = (path, tuple(params.items()))
        async with self.lock:
            now = monotonic()
            cached = self.cache.get(requested)
            if cached and now - cached[0] < CACHE_SECONDS:
                self.cache.move_to_end(requested)
                return cached[1]
            if now < self.backoff_until:
                raise TaostatsUnavailable("Taostats rate limit reached. Try again later.",
                                          max(1, int(self.backoff_until - now + 0.999)))
            try:
                async with httpx.AsyncClient(timeout=httpx.Timeout(8, connect=4), follow_redirects=False) as http:
                    response = await http.get(BASE_URL + path, params=params, headers={"Authorization": key})
                if response.status_code in (401,403):
                    raise TaostatsUnavailable("Taostats rejected the API key or denied this endpoint.")
                if response.status_code == 429:
                    delay = retry_delay(response.headers.get("Retry-After"))
                    self.backoff_until = monotonic() + delay
                    raise TaostatsUnavailable("Taostats rate limit reached. Try again later.", delay)
                if response.status_code != 200:
                    raise TaostatsUnavailable("Taostats could not serve this request.")
                body = response.json()
                if not isinstance(body, dict) or not isinstance(body.get("data"), list):
                    raise TaostatsUnavailable("Unexpected Taostats response.")
            except (httpx.HTTPError, ValueError) as error:
                raise TaostatsUnavailable("Could not reach or parse Taostats.") from error
            rows = [
                {field: row[field] for field in fields if field in row}
                for row in body["data"] if isinstance(row,dict)
                and ("netuid" not in params or row.get("netuid") == params["netuid"])
            ][:max_rows or params.get("limit", 1)]
            pagination=body.get('pagination') or {}
            snapshot = {"source":"Taostats API v1",
                        "observed_at":datetime.now(timezone.utc).isoformat(),"rows":rows,
                        "pagination":{k:pagination.get(k) for k in ('current_page','next_page','prev_page','total_pages')}
                        if isinstance(pagination,dict) else {}}
            self.cache[requested] = (monotonic(),snapshot)
            if len(self.cache) > MAX_CACHE_ENTRIES:
                self.cache.popitem(last=False)
            return snapshot


def retry_delay(value):
    try:
        seconds = int(value)
    except (TypeError, ValueError):
        try:
            seconds = int((parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds())
        except (TypeError, ValueError, OverflowError):
            seconds = 60
    return max(1, seconds)


def api_key():
    return os.getenv("TAOSTATS_API_KEY", "").strip()


def configured():
    return bool(api_key())


client = TaoStatsClient()


async def subnet_details(netuid):
    params = {"netuid":netuid,"limit":1}
    identity = await client.read("/subnets/identities", params,
                                 ("subnet_name","description","github_repo","subnet_url","timestamp"))
    pool = await client.read("/subnets/pools", params,
                             ("price","tao_in_pool","alpha_in_pool","alpha_staked","timestamp","block_number"))
    return {"source":pool["source"],"netuid":netuid,
            "observed_at":min(identity["observed_at"],pool["observed_at"]),
            "identity":next(iter(identity["rows"]),None),"pool":next(iter(pool["rows"]),None)}


async def subnet_metrics(netuid):
    return await client.read("/subnets/metrics",{"netuid":netuid,"limit":1},
                             ("emission","miner_share","validator_share","block_number","timestamp"))


async def subnet_neurons(netuid):
    return await client.read("/subnets/metagraph",{"netuid":netuid,"limit":20},
                             ("uid","active","validator_permit","incentive","emission","timestamp","block_number"))


async def network_stats():
    return await client.read("/network/stats",{"limit":1},
                             ("subnets","accounts","block_number","timestamp","issued","staked"))

async def subnet_history(netuid, page):
    snapshot = await client.read("/subnets/history",
        {"netuid":netuid,"page":page,"limit":20,"frequency":"by_day","order_by":"block_number","order_dir":"desc"},
        ("block_number","timestamp","emission","excess_tao","neuron_registration_cost"))
    return {**snapshot,"network":"finney","page":page,"status":"historical provider rows"}


async def account_history(address,page):
    return await client.read(f'/accounts/{address}/history',{'network':'finney','page':page,'limit':20},
        ('address','network','balance_free','balance_reserved','balance_staked','balance_total','block_number','timestamp'))


async def validator_history(hotkey,page):
    return await client.read(f'/validators/performance/{hotkey}/history',{'page':page,'limit':20},
        ('hotkey','coldkey','netuid','uid','vtrust','dividends','validator_return_per_day','block_number','timestamp'))


async def alpha_portfolio(address):
    return await client.read('/alpha/portfolio',{'coldkey':address},
        ('coldkey','hotkey','netuid','balance','balance_as_tao','current_market_price_tao','block_number','timestamp'),
        max_rows=200)


async def price_history(page):
    return await client.read('/price/history',{'asset':'TAO','page':page,'limit':20},
        ('symbol','price','volume_24h','timestamp','updated_at'))


async def subnet_trades(netuid,page):
    return await client.read('/subnets/trades',{'netuid':netuid,'page':page,'limit':20},
        ('id','netuid','block_number','timestamp','from_name','from_amount','to_name','to_amount','tao_value','usd_value'))
