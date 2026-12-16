"""Optional, read-only CoPay testnet catalog and quote adapter.

Payment and fetch routes are deliberately absent. A quote never signs or buys.
"""
import asyncio
from datetime import datetime, timezone
from decimal import Decimal
import json
import os
import re
import time
from urllib.parse import quote

import httpx


ALLOWED_ORIGINS = {
    'https://copay-testnet.akuti.xyz',
    'https://copay-mainnet.akuti.xyz',
}
MAX_RESPONSE = 1024 * 1024
_cache = None
_cache_until = 0.0
_lock = asyncio.Lock()


class CoPayUnavailable(Exception):
    def __init__(self, message, status=503):
        super().__init__(message)
        self.status = status


def origin():
    value = os.getenv('COPAY_ORIGIN', 'https://copay-testnet.akuti.xyz').rstrip('/')
    if value not in ALLOWED_ORIGINS:
        raise CoPayUnavailable('CoPay origin must be an official gateway.')
    return value


async def _fetch(path, params=None, headers=None):
    url = origin() + path
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(10, connect=4),
                                     follow_redirects=False) as client:
            async with client.stream('GET', url, params=params, headers=headers) as response:
                if response.status_code == 429:
                    raise CoPayUnavailable('CoPay rate limit reached. Try again later.', 429)
                if response.status_code >= 400 or response.status_code < 200 or response.status_code >= 300:
                    raise CoPayUnavailable(f'CoPay returned HTTP {response.status_code}.')
                parts = []
                size = 0
                async for chunk in response.aiter_bytes():
                    size += len(chunk)
                    if size > MAX_RESPONSE:
                        raise CoPayUnavailable('CoPay response exceeded the size limit.')
                    parts.append(chunk)
    except (httpx.TimeoutException, httpx.NetworkError, httpx.ProtocolError) as error:
        raise CoPayUnavailable('CoPay is temporarily unavailable.') from error
    try:
        return json.loads(b''.join(parts))
    except (ValueError, UnicodeError) as error:
        raise CoPayUnavailable('CoPay returned invalid JSON.') from error


def _validate_catalog(payload):
    if not isinstance(payload, dict) or not isinstance(payload.get('resources'), list):
        raise CoPayUnavailable('CoPay catalog schema is invalid.')
    rows = payload['resources']
    if len(rows) > 500 or any(not isinstance(row, dict) or not isinstance(row.get('id'), str)
                              or not isinstance(row.get('title'), str) for row in rows):
        raise CoPayUnavailable('CoPay catalog schema is invalid.')
    return rows


async def catalog():
    global _cache, _cache_until
    provider=origin()
    if _cache is not None and _cache.get('source')==provider and time.monotonic() < _cache_until:
        return _cache
    async with _lock:
        if _cache is not None and _cache.get('source')==provider and time.monotonic() < _cache_until:
            return _cache
        rows = _validate_catalog(await _fetch('/v1/catalog'))
        _cache = {'source': provider, 'observed_at': datetime.now(timezone.utc).isoformat(),
                  'resources': rows}
        _cache_until = time.monotonic() + 45
        return _cache


async def quote_resource(resource_id, params, max_age_seconds=None, max_wait_seconds=0,
                         max_price_usd=None, rail=None):
    if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}', resource_id):
        raise ValueError('Invalid CoPay resource ID.')
    rows = (await catalog())['resources']
    resource = next((row for row in rows if row['id'] == resource_id), None)
    if resource is None:
        raise ValueError('CoPay resource is not in the current catalog.')
    if resource.get('method') != 'GET':
        raise ValueError('This resource requires a body; read-only quoting is not available yet.')
    if not isinstance(params, dict) or len(params) > 12 or any(
        not re.fullmatch(r'[a-zA-Z0-9_-]{1,64}', key) or not isinstance(value, str)
        or len(value) > 256 for key, value in params.items()
    ):
        raise ValueError('Invalid CoPay query parameters.')
    example = (resource.get('example') or {}).get('query') or {}
    if not isinstance(example, dict) or any(key not in example for key in params):
        raise ValueError('Only catalog-documented query parameters are allowed.')
    if max_age_seconds is not None and not 0 <= max_age_seconds <= min(86400, resource.get('ttlSeconds', 0)):
        raise ValueError('Max age exceeds the resource reuse window.')
    if not 0 <= max_wait_seconds <= 60:
        raise ValueError('Max wait must be between 0 and 60 seconds.')
    if max_price_usd is not None and not Decimal('0') <= Decimal(str(max_price_usd)) <= Decimal('100'):
        raise ValueError('Invalid price cap.')
    if rail is not None and rail not in ('hedera-testnet', 'tachi', 'hedera-mainnet'):
        raise ValueError('Unsupported CoPay rail.')
    headers = {'CoPay-Max-Wait': str(max_wait_seconds)}
    if max_age_seconds is not None: headers['CoPay-Max-Age'] = str(max_age_seconds)
    if max_price_usd is not None: headers['CoPay-Max-Price'] = str(max_price_usd)
    if rail is not None: headers['CoPay-Rail'] = rail
    result = await _fetch('/v1/quote/' + quote(resource_id, safe=''), params=params, headers=headers)
    if not isinstance(result, dict) or result.get('resource') != resource_id or not isinstance(result.get('rails'), list):
        raise CoPayUnavailable('CoPay quote schema is invalid.')
    return {'source': origin(), 'observed_at': datetime.now(timezone.utc).isoformat(),
            'resource': resource, 'quote': result, 'payment_status': 'quote_only'}


async def account(address):
    if not re.fullmatch(r'0x[0-9a-fA-F]{40}', address):
        raise ValueError('Enter a valid public EVM address.')
    payload = await _fetch('/v1/account/' + address.lower())
    if not isinstance(payload, dict) or payload.get('agent') != address.lower() or not isinstance(payload.get('creditsUsd'), dict):
        raise CoPayUnavailable('CoPay account schema is invalid.')
    return {'source': origin(), 'observed_at': datetime.now(timezone.utc).isoformat(), 'account': payload}


async def stats():
    payload = await _fetch('/v1/stats')
    if not isinstance(payload, dict) or not isinstance(payload.get('rails'), list) or not isinstance(payload.get('purchases'), int):
        raise CoPayUnavailable('CoPay statistics schema is invalid.')
    return {'source': origin(), 'observed_at': datetime.now(timezone.utc).isoformat(), 'stats': payload}


async def mcp_tools():
    """Discover schemas only; never call copay_fetch or attach payment metadata."""
    payload = {'jsonrpc':'2.0','id':1,'method':'tools/list','params':{}}
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(10,connect=4),follow_redirects=False) as session:
            async with session.stream('POST',origin()+'/mcp',json=payload,headers={
                'Accept':'application/json, text/event-stream','MCP-Protocol-Version':'2025-06-18'}) as response:
                if response.status_code == 429:
                    raise CoPayUnavailable('CoPay MCP rate limit reached.',429)
                if response.status_code != 200:
                    raise CoPayUnavailable('CoPay MCP tool discovery failed.')
                parts=[];size=0
                async for chunk in response.aiter_bytes():
                    size+=len(chunk)
                    if size>MAX_RESPONSE:
                        raise CoPayUnavailable('CoPay MCP response exceeded the size limit.')
                    parts.append(chunk)
    except (httpx.TimeoutException,httpx.NetworkError,httpx.ProtocolError) as error:
        raise CoPayUnavailable('CoPay MCP is temporarily unavailable.') from error
    try: body=json.loads(b''.join(parts))
    except ValueError as error: raise CoPayUnavailable('CoPay MCP returned invalid JSON.') from error
    tools=(body.get('result') or {}).get('tools') if isinstance(body,dict) else None
    if not isinstance(tools,list) or len(tools)>100 or any(not isinstance(tool,dict) or not isinstance(tool.get('name'),str) for tool in tools):
        raise CoPayUnavailable('CoPay MCP tool schema is invalid.')
    return {'source':origin(),'observed_at':datetime.now(timezone.utc).isoformat(),
            'tools':[{'name':tool['name'],'description':str(tool.get('description',''))[:500],
                      'input_schema':tool.get('inputSchema')} for tool in tools]}
