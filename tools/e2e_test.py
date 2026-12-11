"""End-to-end test for Pahaani (54 checks). Runs the app in a sandboxed iframe like the Claude viewer.
Usage: pip install playwright pillow && playwright install chromium && python tools/e2e_test.py 390
"""
import sys,os,traceback
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG=os.path.join(ROOT,'tools','test-photo.jpg')
if not os.path.exists(IMG):
    from PIL import Image,ImageDraw
    im=Image.new('RGB',(1200,800),(120,170,200));ImageDraw.Draw(im).polygon([(0,800),(400,250),(700,600),(1000,300),(1200,800)],fill=(40,90,90));im.save(IMG)
from playwright.sync_api import sync_playwright
APP=open(os.path.join(ROOT,'index.html')).read()
W=int(sys.argv[1]) if len(sys.argv)>1 else 390;H=844 if W<700 else 900
FRAME=f'<!DOCTYPE html><html><body style="margin:0"><iframe id="f" sandbox="allow-scripts allow-popups" src="http://app.test/a.html#home" style="width:{W}px;height:{H}px;border:0"></iframe></body></html>'
results=[]
def ok(name,cond,info=''):
    results.append((name,bool(cond),info))
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome') if os.path.exists('/usr/bin/google-chrome') else p.chromium.launch();pg=b.new_page(viewport={'width':W,'height':H})
    errs=[];pg.on('console',lambda m:errs.append(m.text) if m.type=='error' and 'ERR_FAILED' not in m.text else None);pg.on('pageerror',lambda e:errs.append(str(e)))
    def h(route):
        u=route.request.url
        if u.startswith('http://host.test/'):route.fulfill(body=FRAME,content_type='text/html')
        elif u.startswith('http://app.test/'):route.fulfill(body=APP,content_type='text/html')
        else:route.abort()
    pg.route('**/*',h)
    pg.goto('http://host.test/');pg.wait_for_timeout(900)
    fr=lambda:[x for x in pg.frames if x!=pg.main_frame][0]
    f=pg.frame_locator('#f')
    go=lambda hsh:(fr().evaluate(f"location.hash='{hsh}'"),pg.wait_for_timeout(450))
    txt=lambda:fr().inner_text('#app')
    def overflow():return fr().evaluate('document.documentElement.scrollWidth>innerWidth+1')
    def step(name,fn):
        try:fn()
        except Exception as e: ok(name,False,str(e).split('\n')[0][:160])
    # 1 landing
    def s1():
        t=txt();ok('Landing: tagline shown','Pahaad ho ya paani' in t and 'bill pe no hairaani' in t);ok('Landing: no horizontal scroll',not overflow())
        ok('Landing: featured beach + mountain + hills',all(n in t for n in ['Saltwind Beach Huts','Cedar Hollow Homestay','Mistwood Bungalow']))
        ok('No real property names anywhere',not any(n in fr().content() for n in ['Wildwood Waichin',"Alexander",'Monk Hut','Negi','Vedas']))
    step('landing',s1)
    # 2 explore + filter
    def s2():
        go('explore');ok('Explore: 10 sample stays',txt().count('Sample listing')==10,txt().count('Sample listing'))
        f.locator('[data-act=dest][data-k=goa]').click();pg.wait_for_timeout(300);t=txt()
        ok('Explore: Goa filter shows 2',('Saltwind' in t and 'Coconut Lane' in t and 'Cedar Hollow' not in t))
        f.locator('[data-act=dest][data-k=""]').click();f.locator('#dq').fill('kodai');pg.wait_for_timeout(300);t=txt()
        ok('Explore: search "kodai"', 'Mistwood' in t and 'Pear Tree' in t and 'Saltwind' not in t)
        f.locator('#dq').fill('');pg.wait_for_timeout(200);ok('Explore: no horizontal scroll',not overflow())
    step('explore',s2)
    # 3 property page + booking
    def s3():
        go('p-cedar-hollow');t=txt()
        ok('Property: house info visible','Check-in time' in t and 'Getting there' in t)
        ok('Property: GPS + directions','Get directions' in t and '32.23960' in t)
        f.locator('[data-act="rq+"][data-id=vd]').click();f.locator('[data-act="rq+"][data-id=vd]').click()
        f.locator('#bName').fill('Mehra family');f.locator('#bPh').fill('9876501234');f.locator('#bkF button.ac').click();pg.wait_for_timeout(500)
        ok('Booking: request confirmation dialog','Booking requested' in fr().inner_text('#dlg'))
        f.locator('#dlg a.btn.pri').click();pg.wait_for_timeout(400)
        ok('Booking: guest sees "requested" + menu preview','Booking requested' in txt() and 'Menu at' in txt())
        t=txt();ok('Payment: breakdown shows 20% advance + balance','Advance (20%)' in t and '₹1,760' in t and '₹7,040' in t and 'fee' in t)
        f.locator('[data-act=paysim]').click();pg.wait_for_timeout(400)
        ok('Payment: advance sent, awaiting host','waiting for Cedar Hollow Homestay to verify' in txt())
        go('trips');ok('My trips lists the booking','Cedar Hollow' in txt())
    step('booking',s3)
    # 4 owner login + confirm
    def s4():
        go('owner');f.locator('#ogP').select_option('cedar-hollow');f.locator('#ogK').fill('0000');f.locator('#ogF button.pri').click();pg.wait_for_timeout(300)
        ok('Owner: wrong PIN refused',fr().evaluate('location.hash')=='#owner')
        f.locator('#ogK').fill('1234');f.locator('#ogF button.pri').click();pg.wait_for_timeout(500)
        ok('Owner: PIN 1234 opens desk',fr().evaluate('location.hash')=='#desk' and 'Property desk' in txt())
        go('bookings');ok('Owner: sees advance to verify','sent — verify on the bill' in txt())
        f.locator('a.btn.sm[href^="#bill-"]').first.click();pg.wait_for_timeout(400)
        f.locator('[data-act=payok]').first.click();pg.wait_for_timeout(400);fr().evaluate("document.querySelector('#dlg').open&&document.querySelector('#dlg').close()")
        ok('Owner: advance marked received','Verified by host' in txt() and 'marked received' in txt())
        go('bookings');f.locator('[data-act=confirm]').first.click();f.locator('#cfR').fill('201, 202');f.locator('[data-act=confirmok]').click();pg.wait_for_timeout(400)
        ok('Owner: booking confirmed with rooms','Rooms 201, 202' in txt() or 'Room 201, Room 202' in txt())
    step('owner confirm',s4)
    # 5 guest scan + order (registered phone matches)
    def s5():
        go('scan-cedar-hollow');t=txt();ok('Scan: welcome + choices',"I'm staying here" in t and 'Just at the café' in t)
        ok('Scan: recognises my booking',"Welcome back" in t)
        f.locator('.gcard.mine').first.click();pg.wait_for_timeout(400)
        f.locator('[data-act=inc][data-id=s-tea]').click();f.locator('[data-act=inc][data-id=s-tea]').click();f.locator('[data-act=inc][data-id=s-trout]').click()
        f.locator('[data-act=gtab][data-k=serv]').click();f.locator('[data-act=inc][data-id=wood]').click()
        f.locator('[data-act=review]').click();f.locator('#rRoom').select_option('202');f.locator('[data-act=place]').click();pg.wait_for_timeout(400)
        ok('Guest: order placed (Orders 1)','Orders (1)' in txt())
        ok('Guest: bill = 2 rooms x 2 nights + food + wood (₹9,900)','₹9,900' in txt())
        f.locator('[data-act=gtab][data-k=bill]').click();pg.wait_for_timeout(300);ok('Guest: verified advance counts as paid (balance ₹8,140)','₹8,140' in txt() and 'Verified by host' in txt())
    step('guest order',s5)
    # 6 owner processes order
    def s6():
        go('desk');ok('Owner: new order visible','Mehra family' in txt() and 'New orders' in txt())
        for _ in range(4):
            f.locator('[data-act=adv]').first.click();pg.wait_for_timeout(250)
        f.locator('[data-k=all]').click();pg.wait_for_timeout(200)
        ok('Owner: order delivered','Delivered' in txt())
    step('owner order',s6)
    # 7 walk-in QR room tab + cafe + clash
    def s7():
        fr().evaluate("localStorage.removeItem('gh-me')") if False else None
        go('scan-cedar-hollow');f.locator('[data-act=scanmode][data-k=room]').click();pg.wait_for_timeout(200)
        f.locator('#tN').fill('Riya');f.locator('#tR').fill('105');f.locator('#tP').fill('9811122233');f.locator('#tabF button.ac').click();pg.wait_for_timeout(400)
        ok('QR: room tab opened',fr().evaluate('location.hash').startswith('#guest-T'))
        f.locator('[data-act=inc][data-id=s-mag]').click();f.locator('[data-act=review]').click();f.locator('[data-act=place]').click();pg.wait_for_timeout(300)
        go('scan-cedar-hollow');f.locator('[data-act=scanmode][data-k=room]').click();f.locator('#tN').fill('Sam');f.locator('#tR').fill('105');f.locator('#tP').fill('9000000009');f.locator('#tabF button.ac').click();pg.wait_for_timeout(300)
        ok('QR: same room asks to join','already has a tab' in fr().inner_text('#dlg'));f.locator('#dlg [data-act=close]').click()
        f.locator('[data-act=scanmode][data-k=""]').click();pg.wait_for_timeout(200)
        f.locator('[data-act=scanmode][data-k=cafe]').click();f.locator('#tN').fill('Walk-in Kabir');f.locator('#tR').fill('3');f.locator('#tabF button.ac').click();pg.wait_for_timeout(400)
        ok('QR: café tab (Table 3)','Table 3' in txt())
    step('qr tabs',s7)
    # 8 owner bill, EOD, finalise
    def s8():
        go('bookings');t=txt();ok('Owner: open tabs section','Open tabs' in t and 'Riya' in t and 'Walk-in Kabir' in t)
        go('eod');t=txt();ok('EOD: lists guests with today totals','Mehra family' in t and 'Riya' in t)
        ok('EOD: WhatsApp link present',fr().locator('a[href^="https://wa.me/91"]').count()>=1)
        go('bookings');f.locator('a.btn.pri[href^="#bill-"]').first.click();pg.wait_for_timeout(300)
        f.locator('#xL').fill('Taxi to Solang');f.locator('#xA').fill('900');f.locator('#xF button.pri').click();pg.wait_for_timeout(300)
        f.locator('#pMode').select_option('UPI');f.locator('#payF button.pri').click();pg.wait_for_timeout(300);fr().evaluate("document.querySelector('#dlg').open&&document.querySelector('#dlg').close()")
        ok('Bill: charge + payment logged','Charge added: Taxi to Solang' in txt() and 'Payment recorded' in txt())
        f.locator('[data-act=final]').click();f.locator('[data-act=finalok]').click();pg.wait_for_timeout(300)
        ok('Bill: finalised','Bill finalised' in txt())
    step('bill',s8)
    # 9 guest review
    def s9():
        go('trips');f.locator('a.pcard').first.click();pg.wait_for_timeout(300);f.locator('[data-act=gtab][data-k=bill]').click();pg.wait_for_timeout(200)
        ok('Guest: sees same charges','Taxi to Solang' in txt() and 'Balance due' in txt())
        f.locator('[data-act=star][data-k="5"]').click();f.locator('#rvT').fill('Lovely stay, bill was crystal clear');f.locator('#rvF button.ac').click();pg.wait_for_timeout(300)
        go('p-cedar-hollow');ok('Review shows on property page','Verified stay' in txt())
    step('review',s9)
    # 10 Diya guest + owner
    def s10():
        go('p-saltwind-palolem');f.locator('#dyFab').click();pg.wait_for_timeout(200)
        f.locator('#dyIn').fill('is there wifi');f.locator('#dyIn').press('Enter');pg.wait_for_timeout(300)
        ok('Tara (guest): property Wi-Fi answer','Wi-Fi at the shack' in fr().inner_text('#dyMsgs'))
        f.locator('[data-act=dyclose]').click()
        go('desk');f.locator('#dyFab').click();pg.wait_for_timeout(200)
        f.locator('#dyIn').fill('how many orders today?');f.locator('#dyIn').press('Enter');pg.wait_for_timeout(300)
        f.locator('#dyIn').fill('what does atithi cost?');f.locator('#dyIn').press('Enter');pg.wait_for_timeout(300)
        f.locator('#dyIn').fill('how do I add a phone booking');f.locator('#dyIn').press('Enter');pg.wait_for_timeout(300)
        m=fr().inner_text('#dyMsgs')
        ok('Tara (owner): live stats','Today at Cedar Hollow' in m)
        ok('Tara (owner): pricing answer','no commission' in m)
        ok('Tara (owner): phone booking how-to','Add phone / walk-in booking' in m)
        f.locator('[data-act=dyclose]').click()
    step('diya',s10)
    # 11 register new property + photo + house info + menu
    def s11():
        go('register');f.locator('#rN').fill('Test Shack');f.locator('#rD').select_option('goa');f.locator('#rPh').fill('9999911111')
        f.locator('#rV').fill('Agonda, South Goa');f.locator('#rG').fill('https://www.google.com/maps/place/x/@15.0446,73.9862,17z')
        f.locator('#rR').fill('Beach hut, 2, 2000');f.locator('#rK').fill('4321');f.locator('#rgF button.ac').click();pg.wait_for_timeout(500)
        ok('Register: lands on Property tab',fr().evaluate('location.hash')=='#prop' and 'Test Shack' in txt())
        f.locator('#mT').select_option('view');f.locator('#mF').set_input_files(IMG);pg.wait_for_timeout(1500)
        ok('Upload: photo tile added',fr().locator('.mtile').count()==1)
        f.locator('#hi-checkin').fill('1:00 pm');f.locator('#hiF button.pri').click();pg.wait_for_timeout(300)
        go('menu');f.locator('#aN').fill('Prawn Curry');f.locator('#aC').fill('Seafood');f.locator('#aP').fill('420');f.locator('#aV').select_option('1');f.locator('#aF button.pri').click();pg.wait_for_timeout(300)
        ok('Menu: dish added','Prawn Curry' in txt())
        go('p-test-shack');t=txt();ok('New property page: beach, GPS exact, house info','Exact pin' in t and '1:00 pm' in t and 'Sample listing' not in t)
        go('explore');f.locator('[data-act=dest][data-k=goa]').click();pg.wait_for_timeout(300);ok('Explore: new property under Goa','Test Shack' in txt())
        go('prop');f.locator('#pyU').fill('bad upi');f.locator('#pyF button.pri').click();pg.wait_for_timeout(200)
        f.locator('#pyA').select_option('30');f.locator('#pyU').fill('testshack@okaxis');f.locator('#pyN').fill('Test Shack Stays');f.locator('#pyF button.pri').click();pg.wait_for_timeout(300)
        go('p-test-shack');f.locator('[data-act="rq+"]').first.click();pg.wait_for_timeout(300);t=txt();ok('UPI: property shows 30% advance (₹1,200 of ₹4,000)','Advance to confirm (30%)' in t and '₹1,200' in t and '₹2,800' in t)
        f.locator('#bName').fill('UPI Tester');f.locator('#bPh').fill('9123456780');f.locator('#bkF button.ac').click();pg.wait_for_timeout(500)
        f.locator('#dlg a.btn.pri').click();pg.wait_for_timeout(500);t=txt()
        ok('UPI: pay box with UPI ID + deep link','testshack@okaxis' in t and fr().locator('a[href^="upi://pay?pa=testshack%40okaxis"]').count()==1)
        f.locator('[data-act=paydone]').click();pg.wait_for_timeout(200);ok('UPI: UTR required',"waiting for" not in txt())
        f.locator('#utr').fill('412345678901');f.locator('[data-act=paydone]').click();pg.wait_for_timeout(400)
        ok('UPI: payment pending with ref','412345678901' in txt() and 'waiting for' in txt())
        go('bookings');f.locator('a.btn.sm[href^="#bill-"]').first.click();pg.wait_for_timeout(400)
        f.locator('[data-act=payok]').first.click();pg.wait_for_timeout(300);fr().evaluate("document.querySelector('#dlg').open&&document.querySelector('#dlg').close()");ok('UPI: owner verifies','Verified by host' in txt())
    step('register',s11)
    # 12 QR page renders card
    def s12():
        go('qr');ok('QR card rendered','Scan to order' in txt())
    step('qr',s12)
    # 13 no overflow on key pages
    def s13():
        bad=[]
        for hsh in ['home','explore','p-mistwood-kodai','scan-saltwind-palolem','trips','me','owner','desk','bookings','menu','prop','qr','eod']:
            go(hsh)
            if overflow():bad.append(hsh)
        ok('No sideways scrolling on 13 screens',not bad,bad)
    step('overflow',s13)
    ok('No JavaScript errors',not errs,errs[:3])
    
    for n,c,i in results: print(('PASS' if c else 'FAIL'),n,('' if c else i))
    print(f'{sum(c for _,c,_ in results)}/{len(results)} passed at {W}px')
