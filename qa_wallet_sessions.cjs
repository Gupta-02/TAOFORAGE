const {chromium} = require('playwright')
const assert = require('node:assert/strict')

const origin = process.env.TAOFORGE_BROWSER_URL || 'http://127.0.0.1:13001'

async function main() {
  const browser = await chromium.launch({channel: 'chrome'})
  try {
    const sessions = await Promise.all(['first', 'second'].map(async name => {
      const context = await browser.newContext()
      await context.addInitScript(token => {
        if (!sessionStorage.getItem('qa-session-initialized')) {
          sessionStorage.setItem('qa-session-initialized', '1')
          sessionStorage.setItem('taotoken', token)
        }
      }, name)
      await context.route('**/api/v1/state', route => {
        const token = route.request().headers().authorization
        return route.fulfill({json: {name: token, account: token, role: 'owner', live_subnet_count: 0, items: []}})
      })
      await context.route('**/api/v1/logout', route => route.fulfill({json: {ok: true}}))
      const page = await context.newPage()
      await page.goto(origin + '/workspace/overview')
      await page.getByRole('heading', {name: 'Overview', exact: true}).waitFor()
      assert.equal(await page.evaluate(() => sessionStorage.taotoken), name)
      return {context, page}
    }))
    const [first, second] = sessions
    await first.page.goto(origin)
    assert.equal(await first.page.evaluate(() => sessionStorage.taotoken), 'first', 'landing page must not silently log out an active session')
    await first.page.goto(origin + '/workspace/overview')
    await first.page.getByRole('heading', {name: 'Overview', exact: true}).waitFor()
    await first.page.locator('details.profile summary').last().click()
    await first.page.getByRole('button', {name: 'Exit workspace'}).click()
    await first.page.waitForURL(origin + '/')
    assert.equal(await first.page.evaluate(() => sessionStorage.taotoken || ''), '')
    assert.equal(await second.page.evaluate(() => sessionStorage.taotoken), 'second', 'disconnect must not revoke another browser session')
    await second.page.getByRole('button', {name: 'ForgeLab', exact: true}).first().click()
    await second.page.getByRole('heading', {name: 'ForgeLab', exact: true}).waitFor()
    console.log('PASS independent sessions, navigation, and scoped disconnect')
    await Promise.all(sessions.map(({context}) => context.close()))
  } finally {
    await browser.close()
  }
}

main().catch(error => {console.error(error); process.exitCode = 1})
