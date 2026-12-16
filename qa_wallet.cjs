const assert = require('node:assert/strict')
const { spawnSync } = require('node:child_process')
const { chromium } = require('playwright')
const { randomBytes } = require('node:crypto')
const path = require('node:path')

const secret = randomBytes(32).toString('hex')
const python = path.join(__dirname, '.venv', 'Scripts', 'python.exe')
const origin = process.env.TAOFORGE_BROWSER_URL || 'http://127.0.0.1:3000'

function walletAction(message) {
  const script = [
    'import json,sys',
    'from eth_account import Account',
    'from eth_account.messages import encode_defunct',
    'data=json.load(sys.stdin)',
    'account=Account.from_key(data["secret"])',
    'message=data["message"]',
    'print(account.address if message is None else "0x"+account.sign_message(encode_defunct(hexstr=message)).signature.hex())',
  ].join('\n')
  const result = spawnSync(python, ['-c', script], {
    input: JSON.stringify({ secret, message }), encoding: 'utf8',
  })
  assert.equal(result.status, 0, result.stderr)
  return result.stdout.trim()
}

async function main() {
  const browser = await chromium.launch({ channel: 'chrome' })
  try {
    const context = await browser.newContext()
    const page = await context.newPage()
    await page.goto(origin + '/subnets')
    assert.equal(await page.getByRole('heading', { name: 'Subnet Explorer', exact: true }).count(), 1)
    const discovery = page.waitForResponse(response => response.url().includes('/subnets/discovery?network=test'))
    await page.getByRole('button', { name: 'Discover testnet subnets' }).click()
    const snapshot = await discovery
    assert.equal(snapshot.status(), 200, await snapshot.text())
    assert.ok((await snapshot.json()).subnets.length)
    assert.equal(await page.evaluate(() => sessionStorage.getItem('taotoken')), null)

    const address = walletAction(null)
    await page.exposeFunction('signDemoWalletMessage', walletAction)
    await page.addInitScript(address => {
      window.addEventListener('eip6963:requestProvider', () => {
        for (const name of ['QA Wallet One', 'QA Wallet Two']) {
          const provider = {
            on(event, listener) { window.qaWalletListeners ??= {}; window.qaWalletListeners[event] = listener },
            removeListener(event) { delete window.qaWalletListeners?.[event] },
            async request({ method, params }) {
              if (method === 'eth_requestAccounts') return [address]
              if (method === 'eth_accounts') return [address]
              if (method === 'personal_sign') return window.signDemoWalletMessage(params[0])
              throw new Error('Unexpected wallet action: ' + method)
            },
          }
          window.dispatchEvent(new CustomEvent('eip6963:announceProvider', {
            detail: { info: { uuid: name, name }, provider },
          }))
        }
      })
    }, address)
    await page.goto(origin)
    assert.equal(await page.getByRole('button', { name: 'Sign in', exact: true }).count(), 0)
    const logo = page.locator('.brand img').first()
    assert.equal(await logo.getAttribute('src'), '/icon.svg')
    const icon = await context.request.get(origin + '/icon.svg')
    assert.match(await icon.text(), /#e91c36[\s\S]*#ff871d/)
    await page.getByRole('button', { name: 'Connect wallet', exact: true }).first().click()
    await page.getByRole('button', { name: 'QA Wallet One', exact: true }).waitFor()
    await page.getByRole('button', { name: 'QA Wallet Two', exact: true }).click()
    await page.waitForURL('**/workspace/overview')
    await page.getByRole('heading', { name: 'Overview', exact: true }).waitFor()
    assert.ok(await page.evaluate(() => sessionStorage.getItem('taotoken')))
    await page.waitForFunction(() => !!window.qaWalletListeners?.accountsChanged)
    await page.evaluate(() => window.qaWalletListeners.accountsChanged([]))
    await page.waitForURL('**/?workspace=wallet')
    assert.equal(await page.evaluate(() => sessionStorage.getItem('taotoken')), null)
    console.log('PASS: public testnet, two simulated wallet providers, signed login, account-change invalidation and brand icon.')
  } finally {
    await browser.close()
  }
}

main().catch(error => { console.error(error); process.exitCode = 1 })
