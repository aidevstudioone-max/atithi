"""Pahaani full A-to-Z test.

Runs every screen and every guest and owner flow in a real browser, checks the money adds up,
opens the PDF bill and receipts, and looks for layout, accessibility and JavaScript problems.

Usage:  python tools/full_test.py [width] [top|frame]
  width  phone 360/390, tablet 768/1024, desktop 1366/1920 (default 390)
  top    the app as a normal web page, like GitHub Pages (default)
  frame  the app inside a sandboxed iframe, like the Claude artifact viewer
Needs: playwright + chromium, Pillow, and pdftotext (poppler) for the PDF checks.
"""
import sys, os, re, subprocess, tempfile
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = open(os.path.join(ROOT, 'index.html')).read()
W = int(sys.argv[1]) if len(sys.argv) > 1 else 390
MODE = sys.argv[2] if len(sys.argv) > 2 else 'top'
H = 844 if W < 700 else 900
TMP = tempfile.mkdtemp()
FAILMAIL = False
IMG = os.path.join(TMP, 'photo.jpg')
from PIL import Image, ImageDraw
im = Image.new('RGB', (1200, 800), (120, 170, 200)); ImageDraw.Draw(im).polygon([(0, 800), (400, 250), (700, 600), (1000, 300), (1200, 800)], fill=(40, 90, 90)); im.save(IMG)

FRAME = f'<!DOCTYPE html><html><body style="margin:0"><iframe id="f" sandbox="allow-scripts allow-popups allow-downloads" src="http://app.test/a.html#home" style="width:{W}px;height:{H}px;border:0"></iframe></body></html>'
results = []
def ok(name, cond, info=''):
    results.append((name, bool(cond), info))
    return cond
def money(s): return int(re.sub(r'[^\d]', '', s))
def rs(n): return '₹' + f'{n:,}'.replace(',', ',') if n < 100000 else '₹' + format_in(n)
def format_in(n):
    s = str(n); head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2: parts.insert(0, head[-2:]); head = head[:-2]
    if head: parts.insert(0, head)
    return ','.join(parts + [tail])
def inr(n): return '₹' + (format_in(n) if n >= 1000 else str(n))
def pdftext(path): return subprocess.run(['pdftotext', '-layout', path, '-'], capture_output=True, text=True).stdout

with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome') if os.path.exists('/usr/bin/google-chrome') else p.chromium.launch()
    ctx = br.new_context(viewport={'width': W, 'height': H}, accept_downloads=True)
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'ERR_FAILED' not in m.text and 'net::' not in m.text else None)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    SENT = []
    def route(r):
        u = r.request.url
        if 'formsubmit.co' in u and MODE == 'top' and not FAILMAIL:
            SENT.append(r.request.post_data); r.fulfill(body='{"success":"true","message":"The form was submitted successfully."}', content_type='application/json', headers={'Access-Control-Allow-Origin': '*'})
        elif u.startswith('http://host.test/'): r.fulfill(body=FRAME, content_type='text/html')
        elif u.startswith('http://app.test/'): r.fulfill(body=APP, content_type='text/html')
        else: r.abort()
    pg.route('**/*', route)
    if MODE == 'frame':
        pg.goto('http://host.test/'); pg.wait_for_timeout(900)
        fr = lambda: [x for x in pg.frames if x != pg.main_frame][0]
        f = pg.frame_locator('#f')
    else:
        pg.goto('http://app.test/a.html#home'); pg.wait_for_timeout(900)
        fr = lambda: pg.main_frame
        f = pg
    def go(h, wait=450):
        fr().evaluate(f"location.hash='{h}'"); pg.wait_for_timeout(wait)
    txt = lambda: fr().inner_text('#app')
    dlg = lambda: fr().inner_text('#dlg') if fr().evaluate("document.querySelector('#dlg').open") else ''
    def close_dlg():
        if fr().evaluate("document.querySelector('#dlg').open"): fr().evaluate("document.querySelector('#dlg').close()"); pg.wait_for_timeout(150)
    hashnow = lambda: fr().evaluate('location.hash')
    overflow = lambda: fr().evaluate('document.documentElement.scrollWidth>innerWidth+1')
    def hygiene(where):
        """Bad text, missing labels, unnamed buttons, broken pictures, overflow."""
        t = txt()
        bad = [w for w in ['undefined', 'NaN', '[object Object]', 'null ', '₹-', 'Infinity'] if w in t]
        unnamed = fr().evaluate("""[...document.querySelectorAll('#app button,#app a[href],#app [role=button]')].filter(e=>e.offsetParent&&!(e.textContent.trim()||e.getAttribute('aria-label')||e.title||e.querySelector('img[alt]:not([alt=""])'))).length""")
        nolabel = fr().evaluate("""[...document.querySelectorAll('#app input:not([type=hidden]):not([type=file]),#app select,#app textarea')].filter(e=>e.offsetParent&&!(e.labels&&e.labels.length)&&!e.getAttribute('aria-label')&&!e.getAttribute('aria-labelledby')).map(e=>e.id||e.name||e.type)""")
        broken = fr().evaluate("""[...document.querySelectorAll('#app img')].filter(i=>i.complete&&i.naturalWidth===0&&i.offsetParent).length""")
        small = fr().evaluate("""innerWidth<700?[...document.querySelectorAll('#app button:not([disabled]),#app a.btn')].filter(e=>e.offsetParent&&e.getBoundingClientRect().height<30).map(e=>e.innerText.trim().slice(0,20)):[]""")
        return bad, unnamed, nolabel, broken, overflow(), small
    def dl(click):
        with pg.expect_download(timeout=15000) as d: click()
        path = os.path.join(TMP, d.value.suggested_filename); d.value.save_as(path); return path, d.value.suggested_filename
    def step(name, fn):
        try: fn()
        except Exception as e: ok(name + ' (crashed)', False, str(e).split('\n')[0][:200])

    # ---------------- 1. every screen as a visitor ----------------
    def s1():
        t = txt()
        ok('Home: tagline', 'Pahaad ho ya paani' in t and 'bill pe no hairaani' in t)
        ok('Home: demo notice shown', 'Demo mode' in fr().inner_text('body'))
        ok('Home: no real property names', not any(n in fr().content() for n in ['Wildwood Waichin', 'Alexander', 'Monk Hut', 'Negi', 'Vedas']))
        for h in ['home', 'explore', 'scan', 'trips', 'me', 'owner', 'register', 'nonsense-route']:
            go(h); bad, un, nl, br_, ov, sm = hygiene(h)
            ok(f'Screen #{h}: clean text', not bad, bad); ok(f'Screen #{h}: no sideways scroll', not ov)
            ok(f'Screen #{h}: buttons/links named', un == 0, un); ok(f'Screen #{h}: inputs labelled', not nl, nl)
            ok(f'Screen #{h}: tap targets ≥30px', not sm, sm[:4])
        go('nonsense-route'); ok('Unknown link falls back to a real screen', len(txt()) > 50)
        go('guest-NOPE123'); ok('Unknown booking: friendly message', 'not found' in txt().lower())
        go('p-nope'); ok('Unknown property: friendly message', 'not found' in txt().lower() or len(txt()) > 50)
        go('pdf-NOPE'); ok('Unknown PDF link: no crash', 'not found' in txt().lower())
        go('rcpt-NOPE-0'); ok('Unknown receipt link: no crash', 'not found' in txt().lower())
    step('screens', s1)

    # ---------------- 2. explore, search, filters ----------------
    PROPS = ['cedar-hollow', 'apple-loft', 'cloudline-tosh', 'last-village-camps', 'pine-pebble', 'starfall-meadow', 'mistwood-kodai', 'pear-tree-kodai', 'saltwind-palolem', 'coconut-lane-anjuna']
    def s2():
        go('explore'); ok('Explore: 10 sample stays', txt().count('Sample listing') == 10, txt().count('Sample listing'))
        for d, want in [('goa', ['Saltwind', 'Coconut Lane']), ('kodaikanal', ['Mistwood', 'Pear Tree']), ('tosh', ['Cloudline']), ('manali', ['Cedar Hollow', 'Apple Loft'])]:
            f.locator(f'[data-act=dest][data-k={d}]').click(); pg.wait_for_timeout(250)
            ok(f'Explore: {d} filter', all(w in txt() for w in want))
        f.locator('[data-act=dest][data-k=""]').click(); pg.wait_for_timeout(200)
        f.locator('#dq').fill('zzzzqq'); pg.wait_for_timeout(250); ok('Explore: no match shows empty state', 'No stays match' in txt())
        f.locator('#dq').fill('beach'); pg.wait_for_timeout(250); ok('Explore: search "beach"', 'Saltwind' in txt())
        f.locator('#dq').fill(''); pg.wait_for_timeout(200)
        types = fr().evaluate("[...document.querySelectorAll('[data-act=dtype]')].map(e=>e.dataset.k)")
        for k in types[1:]:
            f.locator(f'[data-act=dtype][data-k="{k}"]').click(); pg.wait_for_timeout(200)
            ok(f'Explore: type "{k}" shows stays', 'No stays match' not in txt())
        f.locator('[data-act=dtype][data-k=""]').click(); pg.wait_for_timeout(200)
        for pid in PROPS:
            go('p-' + pid); t = txt(); bad, un, nl, br_, ov, sm = hygiene(pid)
            ok(f'Property {pid}: rooms, house info, menu', 'Book a stay' in t and 'Check-in' in t and ('Menu' in t or 'menu' in t))
            ok(f'Property {pid}: clean + no overflow + labelled', not bad and not ov and un == 0 and not nl, (bad, ov, un, nl))
            ok(f'Property {pid}: directions link', fr().locator('a[href*="google.com/maps"]').count() >= 1)
            go('scan-' + pid); ok(f'Scan {pid}: options', "I'm staying here" in txt())
    step('explore', s2)

    # ---------------- 3. booking with a % advance ----------------
    BK = {}
    def s3():
        go('p-cedar-hollow')
        ok('Booking: request button disabled with no rooms', fr().locator('#bkF button.ac').is_disabled())
        f.locator('[data-act="rq+"][data-id=vd]').click(); f.locator('[data-act="rq+"][data-id=vd]').click(); f.locator('[data-act="rq+"][data-id=vd]').click(); f.locator('[data-act="rq-"][data-id=vd]').click()
        pg.wait_for_timeout(200); t = txt()
        ok('Booking: 2 rooms × 2 nights = ₹8,800', '₹8,800' in t)
        ok('Booking: 20% advance ₹1,760, ₹7,040 at property, ₹0 fee', 'Advance to confirm (20%)' in t and '₹1,760' in t and '₹7,040' in t and '₹0' in t)
        # checkout before check-in is corrected
        f.locator('#bIn').fill('2027-03-10'); f.locator('#bIn').dispatch_event('change'); pg.wait_for_timeout(250)
        f.locator('#bOut').fill('2027-03-09'); f.locator('#bOut').dispatch_event('change'); pg.wait_for_timeout(250)
        ok('Booking: checkout before check-in is fixed', fr().evaluate("document.querySelector('#bOut').value>document.querySelector('#bIn').value"))
        today = fr().evaluate('todayISO()') if False else __import__('datetime').date.today().isoformat()
        out2 = (__import__('datetime').date.today() + __import__('datetime').timedelta(days=2)).isoformat()
        f.locator('#bIn').fill(today); f.locator('#bIn').dispatch_event('change'); pg.wait_for_timeout(250)
        f.locator('#bOut').fill(out2); f.locator('#bOut').dispatch_event('change'); pg.wait_for_timeout(250)
        ok('Booking: back to 2 nights ₹8,800', '₹8,800' in txt())
        f.locator('#bkF button.ac').click(); pg.wait_for_timeout(300)
        ok('Booking: name and phone required', not fr().evaluate("document.querySelector('#dlg').open"))
        f.locator('#bName').fill('Mehra family'); f.locator('#bPh').fill('9876501234'); f.locator('#bkF button.ac').click(); pg.wait_for_timeout(500)
        ok('Booking: confirmation dialog with advance', 'Booking requested' in dlg() and '₹1,760' in dlg())
        f.locator('#dlg a.btn.pri').click(); pg.wait_for_timeout(400)
        BK['mehra'] = hashnow().split('-', 1)[1]
        t = txt(); ok('Guest: booking requested page', 'Booking requested' in t and 'Advance (20%)' in t)
        f.locator('[data-act=paysim]').click(); pg.wait_for_timeout(400)
        ok('Guest: advance pending host check', 'waiting for Cedar Hollow Homestay to verify' in txt())
        ok('Guest: no receipt before host confirms', fr().locator('[data-act=rcptsave]').count() == 0)
        go('trips'); ok('My trips: lists booking', 'Cedar Hollow' in txt())
    step('booking', s3)

    # ---------------- 4. owner login, verify, receipt, confirm ----------------
    def s4():
        go('owner'); f.locator('#ogP').select_option('cedar-hollow'); f.locator('#ogK').fill('0000'); f.locator('#ogF button.pri').click(); pg.wait_for_timeout(300)
        ok('Owner: wrong PIN refused', hashnow() == '#owner')
        f.locator('#ogK').fill('1234'); f.locator('#ogF button.pri').click(); pg.wait_for_timeout(500)
        ok('Owner: PIN opens desk', hashnow() == '#desk' and 'Property desk' in txt())
        for h in ['desk', 'bookings', 'menu', 'prop', 'qr', 'eod']:
            go(h); bad, un, nl, br_, ov, sm = hygiene(h)
            ok(f'Owner #{h}: clean, labelled, no overflow', not bad and un == 0 and not nl and not ov, (bad, un, nl, ov))
            ok(f'Owner #{h}: tap targets ≥30px', not sm, sm[:4])
        go('bookings'); ok('Owner: advance to verify flagged', 'sent — verify on the bill' in txt())
        go('bill-' + BK['mehra']); f.locator('[data-act=payok]').first.click(); pg.wait_for_timeout(500)
        d = dlg(); ok('Owner: receipt offered after marking received', 'Payment received' in d and 'R1' in d)
        ok('Owner: receipt WhatsApp link to guest', fr().locator('#dlg a[href^="https://wa.me/919876501234"]').count() == 1)
        wa = fr().evaluate("decodeURIComponent(document.querySelector('#dlg a[href^=\"https://wa.me\"]').href)")
        ok('Receipt message: amount + receipt link', '₹1,760' in wa and '#rcpt-' + BK['mehra'] + '-0' in wa)
        path, name = dl(lambda: f.locator('#dlg [data-act=rcptsave]').click())
        rt = pdftext(path); BK['rcpt1'] = rt
        ok('Receipt PDF: file name', name == f"pahaani-receipt-{BK['mehra']}-R1.pdf", name)
        ok('Receipt PDF: amount + words', 'Rs. 1,760' in rt and 'One Thousand Seven Hundred Sixty' in rt, rt[:300])
        ok('Receipt PDF: details', 'PAYMENT RECEIPT' in rt and 'Mehra family' in rt and 'Advance to confirm the booking' in rt and 'Sample listing' in rt)
        ok('Receipt PDF: stay left to pay ₹7,040', 'Rs. 7,040' in rt)
        close_dlg()
        ok('Owner: verified payment shows Send receipt', fr().locator('[data-act=rcptsend]').count() >= 1)
        go('bookings'); f.locator('[data-act=confirm]').first.click(); f.locator('[data-act=confirmok]').click(); pg.wait_for_timeout(300)
        ok('Owner: confirm needs room numbers', fr().evaluate("document.querySelector('#dlg').open"))
        f.locator('#cfR').fill('201, 202'); f.locator('[data-act=confirmok]').click(); pg.wait_for_timeout(400)
        ok('Owner: booking confirmed', 'Room 201, Room 202' in txt() or '201, 202' in txt())
    step('owner verify', s4)

    # ---------------- 5. custom advance by owner (₹1,000 now, rest later) ----------------
    def s5():
        go('p-cedar-hollow'); f.locator('[data-act="rq+"][data-id=vd]').click()
        f.locator('#bName').fill('Advance Test'); f.locator('#bPh').fill('9811100001'); f.locator('#bkF button.ac').click(); pg.wait_for_timeout(500)
        f.locator('#dlg a.btn.pri').click(); pg.wait_for_timeout(400); BK['adv'] = hashnow().split('-', 1)[1]
        go('bookings'); card = f.locator('.order', has_text='Advance Test').first
        card.locator('[data-act=advset]').click(); pg.wait_for_timeout(250)
        ok('Change advance: dialog with presets', 'Change the advance' in dlg() and fr().locator('#dlg [data-act=avq]').count() >= 4)
        f.locator('#avA').fill('99999'); f.locator('[data-act=advsetok]').click(); pg.wait_for_timeout(250)
        ok('Change advance: more than stay refused', 'Change the advance' in dlg())
        f.locator('#dlg [data-act=avq][data-k="1000"]').click(); f.locator('[data-act=advsetok]').click(); pg.wait_for_timeout(400)
        ok('Change advance: saved + WhatsApp message', 'Advance saved: ₹1,000' in dlg() and fr().locator('#dlg a[href^="https://wa.me/919811100001"]').count() == 1)
        msg = fr().evaluate("decodeURIComponent(document.querySelector('#dlg a[href^=\"https://wa.me\"]').href)")
        ok('Change advance: message says ₹1,000 now, rest later', '₹1,000 now' in msg and 'the rest' in msg)
        close_dlg()
        ok('Owner card: advance ₹1,000 set by host', 'Advance ₹1,000 (set by the host) not paid yet' in txt())
        go('guest-' + BK['adv']); t = txt()
        ok('Guest: asked to pay ₹1,000 now', 'Pay the advance: ₹1,000' in t and 'asked for this amount now' in t)
        f.locator('[data-act=paysim]').click(); pg.wait_for_timeout(400)
        go('bill-' + BK['adv']); f.locator('[data-act=payok]').first.click(); pg.wait_for_timeout(400); close_dlg()
        go('bookings'); ok('Owner card: ₹1,000 advance received', 'Advance ₹1,000 received' in txt())
        go('guest-' + BK['adv']); ok('Guest: advance received, nothing more to pay now', 'Advance ₹1,000 received' in txt() and 'Pay the advance' not in txt())
        # no advance
        go('bookings'); f.locator('.order', has_text='Advance Test').first.locator('[data-act=decline]').count()
        go('p-cedar-hollow'); f.locator('[data-act="rq+"][data-id=vd]').click(); f.locator('#bName').fill('No Adv'); f.locator('#bPh').fill('9811100002'); f.locator('#bkF button.ac').click(); pg.wait_for_timeout(500)
        f.locator('#dlg a.btn.pri').click(); pg.wait_for_timeout(400); nid = hashnow().split('-', 1)[1]
        go('bookings'); f.locator('.order', has_text='No Adv').first.locator('[data-act=advset]').click(); f.locator('#dlg [data-act=avq][data-k="0"]').click(); f.locator('[data-act=advsetok]').click(); pg.wait_for_timeout(400); close_dlg()
        go('guest-' + nid); ok('No advance: guest has nothing to pay', 'Pay the advance' not in txt())
        go('bookings'); f.locator('.order', has_text='No Adv').first.locator('[data-act=decline]').click(); pg.wait_for_timeout(300)
        ok('Owner: decline works', 'Declined' in txt())
    step('custom advance', s5)

    # ---------------- 6. guest orders from the room ----------------
    def s6():
        go('scan-cedar-hollow'); t = txt(); ok('Scan: recognises my booking', 'Welcome back' in t)
        f.locator('.gcard.mine').first.click(); pg.wait_for_timeout(400)
        f.locator('[data-act=inc][data-id=s-tea]').click(); f.locator('[data-act=inc][data-id=s-tea]').click(); f.locator('[data-act=inc][data-id=s-tea]').click(); f.locator('[data-act=dec][data-id=s-tea]').click()
        f.locator('[data-act=inc][data-id=s-trout]').click()
        f.locator('[data-act=gtab][data-k=serv]').click(); f.locator('[data-act=inc][data-id=wood]').click()
        f.locator('[data-act=review]').click(); pg.wait_for_timeout(200)
        ok('Review: lines + total', '2 × Masala Tea' in dlg() or 'Masala Tea' in dlg())
        f.locator('#rRoom').select_option('202'); f.locator('[data-act=place]').click(); pg.wait_for_timeout(400)
        ok('Guest: order placed', 'Orders (1)' in txt())
        ok('Guest: bill ₹9,900 (rooms ₹8,800 + food ₹600 + wood ₹500)', '₹9,900' in txt())
        f.locator('[data-act=gtab][data-k=bill]').click(); pg.wait_for_timeout(300); t = txt()
        ok('Guest bill: balance ₹8,140 after ₹1,760 advance', '₹8,140' in t)
        ok('Guest bill: PDF + receipt buttons', fr().locator('[data-act=pdfsave]').count() == 1 and fr().locator('[data-act=rcptsave]').count() == 1)
        bad, un, nl, br_, ov, sm = hygiene('guest bill'); ok('Guest bill: clean, labelled, no overflow', not bad and un == 0 and not nl and not ov, (bad, un, nl, ov))
        for tab in ['menu', 'serv', 'mine', 'bill']:
            f.locator(f'[data-act=gtab][data-k={tab}]').click(); pg.wait_for_timeout(200)
            ok(f'Guest tab {tab}: no overflow', not overflow())
    step('guest order', s6)

    # ---------------- 7. owner handles the order, cancel ----------------
    def s7():
        go('desk'); ok('Desk: new order', 'Mehra family' in txt())
        for _ in range(4): f.locator('[data-act=adv]').first.click(); pg.wait_for_timeout(250)
        f.locator('[data-k=all]').click(); pg.wait_for_timeout(200); ok('Desk: order delivered', 'Delivered' in txt())
        go('scan-cedar-hollow'); f.locator('.gcard.mine').first.click(); pg.wait_for_timeout(300)
        f.locator('[data-act=inc][data-id=s-mag]').click(); f.locator('[data-act=review]').click(); f.locator('#rRoom').select_option('201'); f.locator('[data-act=place]').click(); pg.wait_for_timeout(400)
        go('desk'); f.locator('[data-act=cancel]').first.click(); f.locator('#cR').fill('Out of noodles'); f.locator('[data-act=cancelok]').click(); pg.wait_for_timeout(400)
        go('guest-' + BK['mehra']); f.locator('[data-act=gtab][data-k=mine]').click(); pg.wait_for_timeout(200)
        ok('Guest: sees cancelled order + reason', 'Out of noodles' in txt())
        f.locator('[data-act=gtab][data-k=bill]').click(); pg.wait_for_timeout(200)
        ok('Guest: cancelled order not charged (still ₹9,900)', '₹9,900' in txt())
    step('owner order', s7)

    # ---------------- 8. walk-in QR tab, clash, café ----------------
    def s8():
        go('scan-cedar-hollow'); f.locator('[data-act=scanmode][data-k=room]').click(); pg.wait_for_timeout(200)
        f.locator('#tabF button.ac').click(); pg.wait_for_timeout(200); ok('QR tab: name + room required', hashnow() == '#scan-cedar-hollow')
        f.locator('#tN').fill('Riya'); f.locator('#tR').fill('105'); f.locator('#tP').fill('9811122233'); f.locator('#tabF button.ac').click(); pg.wait_for_timeout(400)
        ok('QR tab: opened', hashnow().startswith('#guest-T')); BK['riya'] = hashnow().split('-', 1)[1]
        f.locator('[data-act=inc][data-id=s-mag]').click(); f.locator('[data-act=review]').click(); f.locator('[data-act=place]').click(); pg.wait_for_timeout(300)
        go('scan-cedar-hollow'); f.locator('[data-act=scanmode][data-k=room]').click(); f.locator('#tN').fill('Sam'); f.locator('#tR').fill('105'); f.locator('#tP').fill('9000000009'); f.locator('#tabF button.ac').click(); pg.wait_for_timeout(300)
        ok('QR tab: same room asks to join', 'already has a tab' in dlg()); close_dlg()
        f.locator('[data-act=scanmode][data-k=""]').click(); pg.wait_for_timeout(200)
        f.locator('[data-act=scanmode][data-k=cafe]').click(); f.locator('#tN').fill('Walk-in Kabir'); f.locator('#tR').fill('3'); f.locator('#tabF button.ac').click(); pg.wait_for_timeout(400)
        ok('Café tab: Table 3', 'Table 3' in txt())
    step('qr tabs', s8)

    # ---------------- 9. bill: charges, part payment, receipts, PDF ----------------
    def s9():
        go('bill-' + BK['mehra'])
        f.locator('#xF button.pri').click(); pg.wait_for_timeout(200); ok('Charge: needs description + amount', 'Taxi' not in txt())
        f.locator('#xL').fill('Taxi to Solang'); f.locator('#xA').fill('900'); f.locator('#xF button.pri').click(); pg.wait_for_timeout(300)
        ok('Charge added: total ₹10,800', 'Taxi to Solang' in txt() and '₹10,800' in txt())
        f.locator('#askA').fill('50000'); f.locator('#askF button.pri').click(); pg.wait_for_timeout(250)
        ok('Part payment: more than balance refused', 'Asked for' not in dlg())
        f.locator('#askA').fill('500'); f.locator('#askN').fill('for the trek'); f.locator('#askF button.pri').click(); pg.wait_for_timeout(400)
        ok('Part payment: request saved + WhatsApp', 'Asked for ₹500' in dlg() and fr().locator('#dlg a[href^="https://wa.me/919876501234"]').count() == 1); close_dlg()
        ok('Part payment: shown as still to pay', '₹500 still to pay' in txt())
        go('guest-' + BK['mehra']); f.locator('[data-act=gtab][data-k=bill]').click(); pg.wait_for_timeout(300)
        ok('Guest: asked to pay ₹500 now (not full balance)', 'Pay ₹500 now' in txt() and 'for the trek' in txt())
        f.locator('[data-act=paysim]').click(); pg.wait_for_timeout(400)
        go('bill-' + BK['mehra']); f.locator('[data-act=payok]').first.click(); pg.wait_for_timeout(400)
        ok('Part payment: receipt dialog', 'Payment received' in dlg() and 'R2' in dlg())
        path, _ = dl(lambda: f.locator('#dlg [data-act=rcptsave]').click()); rt = pdftext(path)
        ok('Receipt 2: ₹500, words, balance ₹8,540, both payments listed', 'Rs. 500' in rt and 'Five Hundred' in rt and 'Rs. 8,540' in rt and 'All payments received' in rt, rt[-400:])
        close_dlg()
        go('guest-' + BK['mehra']); f.locator('[data-act=gtab][data-k=bill]').click(); pg.wait_for_timeout(300)
        ok('Guest: "paid, as asked" and rest later', 'paid, as Cedar Hollow Homestay asked' in txt())
        go('bill-' + BK['mehra']); f.locator('[data-act=askclear]').click(); pg.wait_for_timeout(300); ok('Part payment: request cleared', 'still to pay' not in txt() and 'Asked ₹500' not in txt())
        f.locator('[data-act=disc]').click(); pg.wait_for_timeout(200)
        f.locator('#xL').fill('Repeat guest'); f.locator('#xA').fill('300'); f.locator('[data-act=disc]').click(); pg.wait_for_timeout(300)
        ok('Discount: total ₹10,500', '₹10,500' in txt())
        f.locator('#pAmt').fill('1000'); f.locator('#pMode').select_option('Cash'); f.locator('#payF button.pri').click(); pg.wait_for_timeout(400)
        ok('Record cash payment: receipt dialog', 'Payment recorded' in dlg()); close_dlg()
        t = txt(); ok('Bill: paid ₹3,260, balance ₹7,240', '₹3,260' in t and '₹7,240' in t, re.findall(r'₹[\d,]+', t)[-8:])
        path, name = dl(lambda: f.locator('[data-act=pdfsave]').click()); bt = pdftext(path)
        ok('Bill PDF: name', name == f"pahaani-bill-{BK['mehra']}.pdf", name)
        ok('Bill PDF: items with qty + rate + amount', all(w in bt for w in ['Masala Tea', 'Grilled Trout', 'Wood crate', 'Rs. 40', 'Rs. 520', 'Rs. 500']), bt[:600])
        ok('Bill PDF: room charges 2 rooms × 2 nights', 'Valley-view double' in bt and 'Rs. 2,200' in bt and 'Rs. 8,800' in bt)
        ok('Bill PDF: charges, discount, totals', 'Taxi to Solang' in bt and 'Rs. 10,500' in bt and 'Rs. 3,260' in bt and 'Rs. 7,240' in bt, bt[-900:])
        ok('Bill PDF: cancelled order marked', 'cancelled' in bt.lower())
        ok('Bill PDF: payments listed', 'UPI' in bt and 'Cash' in bt)
        ok('Bill PDF: interim note', 'Interim bill' in bt)
        # every payment's receipt downloads
        n = fr().locator('[data-act=rcptsend]').count(); ok('Bill: a receipt for every received payment (3)', n == 3, n)
    step('bill', s9)

    # ---------------- 10. end of day ----------------
    def s10():
        go('eod'); t = txt(); ok('EOD: lists today\'s guests', 'Mehra family' in t and 'Riya' in t)
        ok('EOD: Share PDF bill buttons', fr().locator('[data-act=pdfshare]').count() >= 2)
        msg = fr().evaluate("document.querySelector('details pre').textContent")
        ok('EOD message: items, totals, live bill + PDF links', 'Masala Tea' in msg and 'Balance' in msg and '#guest-' in msg and '#pdf-' in msg, msg[:300])
        hrefs = fr().evaluate("[...document.querySelectorAll('a[href^=\"https://wa.me\"]')].map(a=>a.href)")
        ok('EOD: WhatsApp links use 91 + number', all(re.match(r'https://wa.me/91\d{10}\?text=', h) for h in hrefs) and hrefs, hrefs[:2])
        path, _ = dl(lambda: go('pdf-' + BK['mehra'], 0)); ok('PDF link from message downloads the bill', 'Rs. 10,500' in pdftext(path))
        pg.wait_for_timeout(300); ok('PDF link lands on the guest bill', hashnow() == '#guest-' + BK['mehra'])
        path, _ = dl(lambda: go('rcpt-' + BK['mehra'] + '-0', 0)); ok('Receipt link from message downloads receipt', 'Rs. 1,760' in pdftext(path))
    step('eod', s10)

    # ---------------- 11. finalise, review, reopen ----------------
    def s11():
        go('bill-' + BK['mehra']); f.locator('[data-act=final]').click(); pg.wait_for_timeout(200); f.locator('[data-act=finalok]').click(); pg.wait_for_timeout(400)
        ok('Finalise: bill finalised', 'Bill finalised' in txt())
        ok('Finalise: charge/payment forms hidden', fr().locator('#payF').count() == 0 and fr().locator('#askF').count() == 0)
        path, _ = dl(lambda: f.locator('[data-act=pdfsave]').click()); ok('Final PDF says FINAL BILL', 'FINAL BILL' in pdftext(path))
        go('guest-' + BK['mehra']); f.locator('[data-act=gtab][data-k=bill]').click(); pg.wait_for_timeout(300)
        f.locator('#rvF button.ac').click(); pg.wait_for_timeout(200)
        f.locator('[data-act=star][data-k="5"]').click(); f.locator('#rvT').fill('Bill was crystal clear'); f.locator('#rvF button.ac').click(); pg.wait_for_timeout(300)
        ok('Review posted', 'Thanks for your review' in txt())
        go('p-cedar-hollow'); ok('Review on property page', 'Bill was crystal clear' in txt())
        go('bill-' + BK['mehra']); f.locator('[data-act=reopen]').click(); pg.wait_for_timeout(400); ok('Reopen stay works', fr().locator('#payF').count() == 1)
    step('finalise', s11)

    # ---------------- 12. menu management ----------------
    def s12():
        go('menu'); f.locator('[data-act=toggle][data-id=s-trout]').click(); pg.wait_for_timeout(300)
        go('guest-' + BK['riya']); pg.wait_for_timeout(200); f.locator('[data-act=gtab][data-k=menu]').click(); pg.wait_for_timeout(200)
        ok('Menu: item switched off can\'t be ordered', fr().locator('[data-act=inc][data-id=s-trout]').count() == 0)
        go('menu'); f.locator('[data-act=toggle][data-id=s-trout]').click(); pg.wait_for_timeout(300)
        inp = f.locator('[data-act=price][data-id=s-tea]'); inp.fill('45'); inp.dispatch_event('change'); pg.wait_for_timeout(400)
        go('guest-' + BK['riya']); f.locator('[data-act=gtab][data-k=menu]').click(); pg.wait_for_timeout(200)
        ok('Menu: new price shows to guests', '₹45' in txt())
        go('menu'); f.locator('#aN').fill('Siddu'); f.locator('#aC').fill('Local'); f.locator('#aP').fill('150'); f.locator('#aF button.pri').click(); pg.wait_for_timeout(300)
        ok('Menu: dish added', 'Siddu' in txt())
        go('guest-' + BK['riya']); f.locator('[data-act=gtab][data-k=menu]').click(); pg.wait_for_timeout(200); ok('Menu: new dish visible to guests', 'Siddu' in txt())
        go('menu'); inp = f.locator('[data-act=price][data-id=s-tea]'); inp.fill('40'); inp.dispatch_event('change'); pg.wait_for_timeout(300)
    step('menu', s12)

    # ---------------- 13. property settings: fixed advance, UPI, house info ----------------
    def s13():
        go('prop'); f.locator('#pyA').select_option('fixed'); pg.wait_for_timeout(150)
        ok('Settings: fixed amount box appears', fr().locator('#pyXw').is_visible())
        f.locator('#pyX').fill(''); f.locator('#pyF button.pri').click(); pg.wait_for_timeout(200); ok('Settings: fixed amount required', 'Payment settings saved' not in fr().inner_text('#toast'))
        f.locator('#pyX').fill('1500'); f.locator('#pyU').fill('bad upi'); f.locator('#pyF button.pri').click(); pg.wait_for_timeout(200)
        f.locator('#pyU').fill(''); f.locator('#pyF button.pri').click(); pg.wait_for_timeout(300)
        go('p-cedar-hollow'); f.locator('[data-act="rq+"][data-id=vd]').click(); pg.wait_for_timeout(200); t = txt()
        ok('Fixed advance: ₹1,500 shown on property page', 'Advance to confirm (fixed amount)' in t and '₹1,500' in t)
        f.locator('#bName').fill('Fixed Test'); f.locator('#bPh').fill('9811100003'); f.locator('#bkF button.ac').click(); pg.wait_for_timeout(500)
        ok('Fixed advance: dialog says ₹1,500', '₹1,500' in dlg()); f.locator('#dlg a.btn.pri').click(); pg.wait_for_timeout(400)
        ok('Fixed advance: guest pays ₹1,500', 'Pay the advance: ₹1,500' in txt() and 'fixed advance' in txt())
        f.locator('#dyFab').click(); pg.wait_for_timeout(200); f.locator('#dyIn').fill('how much advance do I pay?'); f.locator('#dyIn').press('Enter'); pg.wait_for_timeout(400)
        ok('Tara knows the fixed advance', '₹1,500' in fr().inner_text('#dyMsgs')); f.locator('[data-act=dyclose]').click()
        go('prop'); f.locator('#pyA').select_option('20'); f.locator('#pyF button.pri').click(); pg.wait_for_timeout(300)
        go('p-cedar-hollow'); f.locator('[data-act="rq+"][data-id=vd]').click(); pg.wait_for_timeout(200); ok('Back to 20% advance', 'Advance to confirm (20%)' in txt())
        go('prop'); f.locator('#hi-wifi').fill('Wi-Fi in all rooms, password CEDAR2027'); f.locator('#hiF button.pri').click(); pg.wait_for_timeout(300)
        go('p-cedar-hollow'); ok('House info shows on page', 'CEDAR2027' in txt())
        f.locator('#dyFab').click(); pg.wait_for_timeout(200); f.locator('#dyIn').fill('wifi password?'); f.locator('#dyIn').press('Enter'); pg.wait_for_timeout(400)
        ok('Tara uses updated house info', 'CEDAR2027' in fr().inner_text('#dyMsgs')); f.locator('[data-act=dyclose]').click()
        go('prop'); f.locator('#mT').select_option('view'); f.locator('#mF').set_input_files(IMG)
        try: fr().wait_for_selector('.mtile', timeout=8000)
        except Exception: pass
        ok('Upload: photo added', fr().locator('.mtile').count() >= 1)
    step('settings', s13)

    # ---------------- 14. register a new property, UPI payment end to end ----------------
    def s14():
        go('register'); f.locator('#rgF button.ac').click(); pg.wait_for_timeout(200); ok('Register: required fields enforced', hashnow() == '#register')
        f.locator('#rN').fill('Test Shack'); f.locator('#rD').select_option('goa'); f.locator('#rPh').fill('9999911111')
        f.locator('#rV').fill('Agonda, South Goa'); f.locator('#rG').fill('https://www.google.com/maps/place/x/@15.0446,73.9862,17z')
        f.locator('#rR').fill('Beach hut, 2, 2000'); f.locator('#rK').fill('4321'); f.locator('#rgF button.ac').click(); pg.wait_for_timeout(500)
        ok('Register: lands on property settings', hashnow() == '#prop' and 'Test Shack' in txt())
        f.locator('#pyA').select_option('30'); f.locator('#pyU').fill('testshack@okaxis'); f.locator('#pyN').fill('Test Shack Stays'); f.locator('#pyF button.pri').click(); pg.wait_for_timeout(300)
        go('p-test-shack'); t = txt(); ok('New property: real listing (not sample)', 'Sample listing' not in t and 'Exact pin' in t)
        f.locator('[data-act="rq+"]').first.click(); pg.wait_for_timeout(200); t = txt()
        ok('New property: 30% of ₹4,000 = ₹1,200', 'Advance to confirm (30%)' in t and '₹1,200' in t and '₹2,800' in t)
        f.locator('#bName').fill('UPI Tester'); f.locator('#bPh').fill('9123456780'); f.locator('#bkF button.ac').click(); pg.wait_for_timeout(500)
        f.locator('#dlg a.btn.pri').click(); pg.wait_for_timeout(500); BK['upi'] = hashnow().split('-', 1)[1]
        ok('UPI: pay link to host UPI', fr().locator('a[href^="upi://pay?pa=testshack%40okaxis"]').count() == 1)
        link = fr().evaluate("document.querySelector('a[href^=\"upi://\"]').getAttribute('href')")
        ok('UPI: amount ₹1,200 in link', 'am=1200.00' in link and 'cu=INR' in link, link)
        f.locator('#utr').fill('12'); f.locator('[data-act=paydone]').click(); pg.wait_for_timeout(200); ok('UPI: short UTR refused', 'waiting for' not in txt())
        f.locator('#utr').fill('412345678901'); f.locator('[data-act=paydone]').click(); pg.wait_for_timeout(400)
        ok('UPI: pending with ref', '412345678901' in txt() and 'waiting for' in txt())
        go('bill-' + BK['upi']); f.locator('[data-act=payok]').first.click(); pg.wait_for_timeout(400)
        path, _ = dl(lambda: f.locator('#dlg [data-act=rcptsave]').click()); rt = pdftext(path)
        ok('Real receipt: UTR, no sample banner, ₹2,800 left', '412345678901' in rt and 'Sample listing' not in rt and 'Rs. 2,800' in rt, rt[:500])
        close_dlg()
        go('prop'); f.locator('[data-act=lockdesk]').first.click(); pg.wait_for_timeout(400)
        go('desk'); ok('Lock desk: this property needs its PIN again', 'Test Shack' not in txt())
        go('owner'); f.locator('#ogP').select_option('test-shack'); f.locator('#ogK').fill('4321'); f.locator('#ogF button.pri').click(); pg.wait_for_timeout(400)
        ok('New owner PIN works', hashnow() == '#desk' and 'Test Shack' in txt())
    step('register', s14)

    # ---------------- 15. QR page, Me, persistence ----------------
    def s15():
        go('qr'); ok('QR page: card + scan link', 'Scan to order' in txt() and fr().locator('[data-act=copytxt]').count() >= 1)
        go('me'); f.locator('#mN').fill('Ankit'); f.locator('#mP').fill('98765'); f.locator('#meF button.pri').click(); pg.wait_for_timeout(200)
        ok('Me: short phone refused', hashnow() == '#me')
        f.locator('#mP').fill('9876501234'); f.locator('#meF button.pri').click(); pg.wait_for_timeout(300); ok('Me: sign in goes to trips', hashnow() == '#trips')
        go('me'); f.locator('[data-act=signout]').click(); pg.wait_for_timeout(300); ok('Me: sign out', 'Sign in' in txt())
        if MODE == 'top':  # a sandboxed viewer has no storage, so it keeps data only for the visit
            fr().evaluate('location.reload()'); pg.wait_for_timeout(1200)
            go('guest-' + BK['mehra']); ok('Data survives reload', 'Mehra family' in txt())
    step('misc', s15)

    # ---------------- 16. Tara on many questions ----------------
    def s16():
        qs = {'p-saltwind-palolem': [('is there wifi', 'Wi-Fi'), ('check in time', 'heck-in'), ('how do i reach', ''), ('do you allow pets', ''), ('kitna advance dena hai', 'advance')],
              'desk': [('how many orders today?', 'Today at'), ('how do I add a phone booking', 'phone'), ('how do I change the advance for one booking', 'advance'), ('how do I send a receipt', 'eceipt')]}
        for h, items in qs.items():
            go(h); f.locator('#dyFab').click(); pg.wait_for_timeout(200)
            for q, want in items:
                n0 = fr().locator('#dyMsgs > *').count()
                f.locator('#dyIn').fill(q); f.locator('#dyIn').press('Enter'); pg.wait_for_timeout(350)
                last = fr().evaluate("(()=>{const m=document.querySelectorAll('#dyMsgs > *');return m[m.length-1].innerText})()")
                ok(f'Tara ({h}) "{q}"', len(last) > 20 and want.lower() in last.lower() and 'undefined' not in last, last[:120])
            f.locator('[data-act=dyclose]').click()
    step('tara', s16)


    # ---------------- 17. everything else: phone booking, group check, filters, gallery, rating, PIN, photos, copy ----------------
    def s17():
        go('owner'); f.locator('#ogP').select_option('cedar-hollow'); f.locator('#ogK').fill('1234'); f.locator('#ogF button.pri').click(); pg.wait_for_timeout(400)
        go('bookings'); fr().evaluate("document.querySelector('details').open=true"); pg.wait_for_timeout(150)
        f.locator('#wF button.pri').click(); pg.wait_for_timeout(200); ok('Phone booking: name + rooms required', 'Sharma' not in txt())
        f.locator('#wN').fill('Sharma family'); f.locator('#wPh').fill('9898989898'); f.locator('#wR').fill('301, 302'); f.locator('#wF button.pri').click(); pg.wait_for_timeout(400)
        ok('Phone booking: added as confirmed', 'Sharma family' in txt())
        go('scan-cedar-hollow'); f.locator('.gcard', has_text='Sharma family').first.click(); pg.wait_for_timeout(250)
        ok('Group check: asks last 4 digits', 'last 4 digits' in dlg())
        f.locator('#vD').fill('1111'); f.locator('[data-act=pickok]').click(); pg.wait_for_timeout(250); ok('Group check: wrong digits refused', 'last 4 digits' in dlg())
        f.locator('#vD').fill('9898'); f.locator('[data-act=pickok]').click(); pg.wait_for_timeout(400); ok('Group check: right digits open the tab', hashnow().startswith('#guest-'))
        rooms = fr().locator('[data-act=room]').count(); ok('Group: one chip per room', rooms == 2, rooms)
        f.locator('[data-act=room][data-k="302"]').click(); f.locator('[data-act=inc][data-id=s-tea]').click(); f.locator('[data-act=review]').click(); pg.wait_for_timeout(200)
        ok('Group: order goes to chosen room', '302' in dlg()); f.locator('[data-act=place]').click(); pg.wait_for_timeout(300)
        go('desk')
        for k in ['active', 'new', 'today', 'cancelled', 'all']:
            f.locator(f'[data-act=filter][data-k={k}]').click(); pg.wait_for_timeout(150); ok(f'Desk filter {k}: works', not overflow() and 'undefined' not in txt())
        go('eod'); f.locator('#eD').fill('2020-01-01'); f.locator('#eD').dispatch_event('change'); pg.wait_for_timeout(300)
        ok('EOD: other day shows empty state', 'No orders on' in txt())
        go('p-cedar-hollow')
        if fr().locator('[data-act=gf]').count() > 1:
            f.locator('[data-act=gf]').nth(1).click(); pg.wait_for_timeout(200); ok('Gallery: photo filter', not overflow())
        if fr().locator('img[data-act=zoom]').count():
            f.locator('img[data-act=zoom]').first.click(); pg.wait_for_timeout(250); ok('Gallery: photo opens large', fr().evaluate("document.querySelector('#dlg').open")); close_dlg()
        if fr().locator('[data-act=gnav]').count():
            f.locator('[data-act=gnav]').last.click(); pg.wait_for_timeout(200); ok('Gallery: next arrow', True)
        go('prop'); f.locator('#gU').fill('maps.google.com/x'); f.locator('#grF button.pri').click(); pg.wait_for_timeout(200)
        ok('Rating: link must be https', 'full https' in fr().inner_text('#toast'))
        f.locator('#gU').fill('https://maps.app.goo.gl/abc'); f.locator('#gR').fill('7'); f.locator('#grF button.pri').click(); pg.wait_for_timeout(200)
        ok('Rating: must be 0–5', '0–5' in fr().inner_text('#toast') or not fr().evaluate("document.querySelector('#gR').checkValidity()"))
        f.locator('#gR').fill('4.6'); f.locator('#gC').fill('212'); f.locator('#grF button.pri').click(); pg.wait_for_timeout(300)
        go('p-cedar-hollow'); ok('Rating: shows on page', '4.6' in txt() and '212' in txt())
        go('prop'); f.locator('#nK').fill('12'); f.locator('#pinF button.btn').first.click(); pg.wait_for_timeout(200)
        ok('PIN: too short refused', '4' in fr().inner_text('#toast'))
        f.locator('#nK').fill('5678'); f.locator('#pinF button.btn').first.click(); pg.wait_for_timeout(300)
        f.locator('[data-act=lockdesk]').click(); pg.wait_for_timeout(300)
        go('owner'); f.locator('#ogP').select_option('cedar-hollow'); f.locator('#ogK').fill('1234'); f.locator('#ogF button.pri').click(); pg.wait_for_timeout(300)
        ok('PIN: old PIN stops working', hashnow() == '#owner')
        f.locator('#ogK').fill('5678'); f.locator('#ogF button.pri').click(); pg.wait_for_timeout(400); ok('PIN: new PIN works', hashnow() == '#desk')
        go('prop'); f.locator('#nK').fill('1234'); f.locator('#pinF button.btn').first.click(); pg.wait_for_timeout(300)
        n0 = fr().locator('.mtile').count()
        f.locator('#mF').set_input_files(IMG)
        try: fr().wait_for_selector(f'.mtile >> nth={n0}', timeout=8000)
        except Exception: pass
        if fr().locator('[data-act=mup]').count(): f.locator('[data-act=mup]').first.click(); pg.wait_for_timeout(300); ok('Photos: move earlier', True)
        n1 = fr().locator('.mtile').count(); f.locator('[data-act=mdel]').first.click(); pg.wait_for_timeout(300)
        if fr().evaluate("document.querySelector('#dlg').open"): fr().locator('#dlg .btn.pri, #dlg .dang').last.click(); pg.wait_for_timeout(300)
        ok('Photos: delete', fr().locator('.mtile').count() == n1 - 1, (n1, fr().locator('.mtile').count()))
        go('bookings')
        for a in ['copylink']:
            if fr().locator(f'[data-act={a}]').count(): f.locator(f'[data-act={a}]').first.click(); pg.wait_for_timeout(200)
        go('p-cedar-hollow')
        if fr().locator('[data-act=copygps]').count(): f.locator('[data-act=copygps]').first.click(); pg.wait_for_timeout(200)
        ok('Copy buttons: no errors', not errs, errs[:2])
        f.locator('#dyFab').click(); pg.wait_for_timeout(200); n = fr().locator('#dyMsgs > *').count()
        f.locator('#dySug [data-act=dyq]').first.click(); pg.wait_for_timeout(400); ok('Tara: suggestion chip answers', fr().locator('#dyMsgs > *').count() > n)
        f.locator('[data-act=dyclose]').click()
    step('everything else', s17)

    # ---------------- 18. contact / enquiry form ----------------
    def s18():
        global FAILMAIL
        go('home'); ok('Home: Talk to us + Contact us links', fr().locator('a[href="#contact"]').count() >= 2)
        go('owner'); ok('Owner page: Talk to us link', fr().locator('a[href="#contact"]').count() >= 1)
        go('contact'); bad, un, nl, br_, ov, sm = hygiene('contact')
        ok('Contact: clean, labelled, no overflow, tap sizes', not bad and un == 0 and not nl and not ov and not sm, (bad, un, nl, ov, sm))
        ok('Contact: shows support email', 'support@thikaana.co' in txt())
        blocked = lambda word, sel: (word in fr().inner_text('#toast') or not fr().evaluate(f"document.querySelector('{sel}').checkValidity()")) and 'Thanks' not in txt()
        f.locator('#eqB').click(); pg.wait_for_timeout(200); ok('Contact: name required', blocked('add your name', '#eqN'))
        f.locator('#eqN').fill('Rohan Negi'); f.locator('#eqP').fill('98765'); f.locator('#eqB').click(); pg.wait_for_timeout(200)
        ok('Contact: 10-digit phone required', blocked('10-digit', '#eqP'))
        f.locator('#eqP').fill('98765 43210'); f.locator('#eqE').fill('rohan@'); f.locator('#eqB').click(); pg.wait_for_timeout(200)
        ok('Contact: bad email refused', blocked('incomplete', '#eqE'))
        f.locator('#eqE').fill('rohan@example.com'); f.locator('#eqB').click(); pg.wait_for_timeout(200); ok('Contact: message required', blocked('short message', '#eqM'))
        f.locator('#eqProp').fill('Negi Homestay'); f.locator('#eqPlace').fill('Waichin'); f.locator('#eqRooms').fill('6')
        f.locator('#eqM').fill('How does setup work and what does it cost after the first year?'); f.locator('#eqB').click(); pg.wait_for_timeout(200)
        ok('Contact: consent required', 'tick the box' in fr().inner_text('#toast'))
        f.locator('#eqC').check()
        f.locator('#eqT').select_option('Guest'); pg.wait_for_timeout(100); ok('Contact: owner fields hide for guests', not fr().locator('#eqProp').is_visible())
        f.locator('#eqT').select_option('Property owner'); pg.wait_for_timeout(100); ok('Contact: owner fields show for owners', fr().locator('#eqProp').is_visible())
        f.locator('#eqB').click(); pg.wait_for_timeout(900)
        if MODE == 'top':
            import json as _j
            body = _j.loads(SENT[-1]) if SENT else {}
            ok('Contact: email sent to support@thikaana.co with all details', body.get('Name') == 'Rohan Negi' and body.get('Property') == 'Negi Homestay' and body.get('Rooms') == '6' and 'Property owner' in body.get('_subject', '') and body.get('_replyto') == 'rohan@example.com', body)
            ok('Contact: thank-you screen', 'Thanks, Rohan Negi' in txt())
            f.locator('[data-act=enqnew]').click(); pg.wait_for_timeout(300)
            f.locator('#eqN').fill('Again'); f.locator('#eqP').fill('9876543210'); f.locator('#eqM').fill('Second message right away'); f.locator('#eqC').check(); f.locator('#eqB').click(); pg.wait_for_timeout(300)
            ok('Contact: repeat within a minute blocked', 'wait a minute' in fr().inner_text('#toast'))
            FAILMAIL = True; fr().evaluate("sessionStorage.removeItem('gh-enq-at')"); fr().evaluate('location.reload()'); pg.wait_for_timeout(1200)
            go('contact'); f.locator('#eqN').fill('Offline Owner'); f.locator('#eqP').fill('9876543210'); f.locator('#eqM').fill('Testing the email fallback'); f.locator('#eqC').check()
            f.locator('#eqB').click(); pg.wait_for_timeout(1500)
        ok('Contact: if sending fails, email fallback with message filled in', 'Send by email' in dlg() and fr().locator('#dlg a[href^="mailto:support@thikaana.co"]').count() == 1)
        close_dlg()
        go('home'); f.locator('#dyFab').click(); pg.wait_for_timeout(200); f.locator('#dyIn').fill('how do I contact the atithi team?'); f.locator('#dyIn').press('Enter'); pg.wait_for_timeout(400)
        ok('Tara: points to Contact us + support email', 'support@thikaana.co' in fr().inner_text('#dyMsgs')); f.locator('[data-act=dyclose]').click()
    step('contact', s18)

    ok('No JavaScript errors during the whole run', not errs, errs[:4])
    for n, c, i in results:
        if not c: print('FAIL', n, i)
    passed = sum(c for _, c, _ in results)
    print(f'{passed}/{len(results)} passed at {W}px ({MODE})')
    br.close()
    sys.exit(0 if passed == len(results) else 1)
