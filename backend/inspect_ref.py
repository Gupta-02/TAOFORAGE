from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(channel="chrome")
 t=b.new_page()
 t.goto("https://dusk.bot/",wait_until="domcontentloaded")
 for w in [1360,390]:
  t.set_viewport_size(dict(width=w,height=900))
  t.wait_for_timeout(1400)
  print(t.evaluate("""()=>Array.from(document.querySelectorAll('h1,h2,a,button,p')).filter(e=>e.offsetWidth).slice(0,16).map(e=>[e.innerText.slice(0,18),getComputedStyle(e).font,getComputedStyle(e).letterSpacing,e.offsetHeight])"""))
  t.screenshot(path=f'ref{w}.png')
  for y in [0.3,0.65,1]:
   t.evaluate('scrollTo(0,document.body.scrollHeight*'+str(y)+')')
   t.wait_for_timeout(700)
   t.screenshot(path=f'ref{w}-{y}.png')
  t.evaluate('scrollTo(0,0)')
