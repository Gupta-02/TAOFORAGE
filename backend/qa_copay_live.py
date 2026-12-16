"""Read-only CoPay testnet contract acceptance. Never fetches paid data."""
import asyncio

from copay_client import catalog, quote_resource, account, stats, mcp_tools


async def main():
    listing = await catalog()
    assert listing['source'] == 'https://copay-testnet.akuti.xyz'
    assert len(listing['resources']) > 0
    resource = next(row for row in listing['resources'] if row['id'] == 'spot-price')
    params = resource['example']['query']
    quoted = await quote_resource('spot-price', params, max_age_seconds=15,
                                  max_wait_seconds=0, max_price_usd='0.05')
    assert quoted['payment_status'] == 'quote_only'
    assert quoted['quote']['resource'] == 'spot-price'
    assert quoted['quote']['rails']
    books = await stats()
    credits = await account('0x'+'0'*40)
    discovered = await mcp_tools()
    assert isinstance(books['stats']['purchases'], int)
    assert credits['account']['agent']=='0x'+'0'*40
    assert {'copay_catalog','copay_quote','copay_fetch','copay_account','copay_stats'} <= {item['name'] for item in discovered['tools']}
    print(f"PASS CoPay testnet read-only: {len(listing['resources'])} catalog resources, "
          f"{len(quoted['quote']['rails'])} quote rails, {len(discovered['tools'])} MCP tools, "
          f"{books['stats']['purchases']} public purchases, no payment")


if __name__ == '__main__':
    asyncio.run(main())
