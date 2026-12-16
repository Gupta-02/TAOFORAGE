"""Browser smoke test. Exercises bundled validator execution through the browser."""
import os

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser=p.chromium.launch(channel='chrome')
    page=browser.new_page(viewport={'width':1440,'height':900})
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.set_default_timeout(60000)
    origin = os.getenv('TAOFORGE_BROWSER_URL', 'http://127.0.0.1:3000')
    page.goto(origin + '/workspace/forgelab',wait_until='domcontentloaded',timeout=90000)
    page.get_by_text('Workspace ▾',exact=True).click()
    page.get_by_label('New workspace').fill('Browser workflow test')
    page.get_by_role('button',name='Create workspace').click()
    page.get_by_role('button',name='Subnet Explorer',exact=True).click()
    for version in ('Trusted scorer v2', 'Trusted scorer v1'):
        page.get_by_label('Subnet name').fill('Controlled validator')
        page.get_by_label('Scoring adapter').select_option(label=version)
        page.get_by_role('button',name='Register adapter',exact=True).click()
        page.wait_for_url('**/workspace/forgelab')
        if version.endswith('v2'):
            page.get_by_role('button',name='Subnet Explorer',exact=True).click()
    page.get_by_label('Subnet and scoring implementation').select_option(label='Controlled validator · Trusted scorer v1')
    page.get_by_label('Dataset').select_option('synthetic-balanced/v1')
    page.get_by_role('button',name='Run baseline').click()
    page.get_by_role('button',name='Run assessment').click()
    page.wait_for_url('**/workspace/impact')
    page.get_by_role('button',name='Vulnerabilities',exact=True).click()
    page.wait_for_url('**/workspace/findings')
    page.get_by_role('button',name='Inspect evidence').click()
    page.get_by_role('button',name='Replay Engine',exact=True).first.click()
    page.get_by_role('button',name='Replay inputs').click()
    page.get_by_text('All outputs match',exact=False).wait_for()
    page.get_by_role('button',name='Fix Verification',exact=True).first.click()
    page.get_by_role('button',name='Register mitigation').click()
    page.get_by_role('button',name='Verify candidate').click()
    page.get_by_text('Fixed under tested conditions',exact=False).first.wait_for()
    page.get_by_role('button',name='Reports',exact=True).first.click()
    page.get_by_role('button',name='Generate report snapshot').click()
    page.get_by_role('button',name='View PDF').click()
    page.get_by_label('Assessment PDF preview').wait_for()
    page.wait_for_function("""() => {const c=document.querySelector('.pdf-preview canvas');return c&&c.width>0&&c.height>0&&!document.querySelector('.pdf-preview [role=\"status\"]')}""")
    original_width=page.locator('.pdf-preview canvas').evaluate('(canvas) => canvas.width')
    page.get_by_role('button',name='Zoom in PDF').click()
    page.wait_for_function('(width) => document.querySelector(".pdf-preview canvas")?.width > width',arg=original_width)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    with page.expect_download() as download:
        page.get_by_role('button',name='Download PDF').click()
    assert download.value.path().read_bytes().startswith(b'%PDF-')
    page.reload()
    page.get_by_role('button',name='View PDF').wait_for()
    page.set_viewport_size({'width':390,'height':844})
    page.wait_for_function('innerWidth === 390 && document.documentElement.scrollWidth <= innerWidth',timeout=5000)
    if not page.evaluate('document.documentElement.scrollWidth <= innerWidth'):
        print(page.evaluate("""Array.from(document.querySelectorAll('*')).filter(e=>e.getBoundingClientRect().right>innerWidth+1).slice(0,15).map(e=>({tag:e.tagName,cls:e.className?.toString().slice(0,60),right:Math.round(e.getBoundingClientRect().right)}))"""))
        raise AssertionError('Mobile horizontal overflow')
    with page.expect_download() as download:
        page.get_by_role('button',name='Download PDF').click()
    assert download.value.path().read_bytes().startswith(b'%PDF-')
    page.get_by_role('button',name='View PDF').click()
    page.get_by_label('Assessment PDF preview').wait_for()
    page.wait_for_function("""() => {const c=document.querySelector('.pdf-preview canvas');return c&&c.width>0&&c.height>0&&!document.querySelector('.pdf-preview [role=\"status\"]')}""")
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert not errors,errors
    print(f"Trusted browser workflow passed with controlled scoring and persisted PDF.")
    browser.close()

