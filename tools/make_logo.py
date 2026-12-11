from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
import os
F='/usr/share/fonts/truetype/google-fonts/'
def text_path(txt,font,size,x,y,track=0):
    f=TTFont(font);gs=f.getGlyphSet();cmap=f.getBestCmap();upm=f['head'].unitsPerEm;sc=size/upm
    d=[];cx=x
    for ch in txt:
        g=cmap[ord(ch)];pen=SVGPathPen(gs);tp=TransformPen(pen,(sc,0,0,-sc,cx,y));gs[g].draw(tp);d.append(pen.getCommands())
        cx+=gs[g].width*sc+track
    return ' '.join(d),cx-x-track
bold=F+'Poppins-Bold.ttf';med=F+('Poppins-Medium.ttf' if os.path.exists(F+'Poppins-Medium.ttf') else 'Poppins-Regular.ttf')

def mark(uid,ring='#0b4a55'):
    return f'''<defs><clipPath id="c{uid}"><circle cx="60" cy="60" r="52"/></clipPath>
<linearGradient id="s{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d8f1f1"/><stop offset="1" stop-color="#fff3e6"/></linearGradient>
<linearGradient id="o{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1b8db0"/><stop offset="1" stop-color="#0d5c7a"/></linearGradient></defs>
<circle cx="60" cy="60" r="58" fill="{ring}"/>
<g clip-path="url(#c{uid})">
<rect x="0" y="0" width="120" height="120" fill="url(#s{uid})"/>
<circle cx="86" cy="36" r="10.5" fill="#f26b4f"/>
<path d="M2 82 L32 44 L56 82Z" fill="#6aa7a9"/>
<path d="M32 44 L39 53 L35.5 51.5 L32 55.5 L28.5 51.5 L25.5 53Z" fill="#fff"/>
<path d="M30 86 L61 25 L94 86Z" fill="#0d5c63"/>
<path d="M61 25 L71.5 45.5 L66 42.5 L61.5 48 L56.5 42.5 L50.6 45.5Z" fill="#fff"/>
<path d="M0 74 C12 69 22 69 33 74 S54 79 66 74 S88 69 99 74 S114 78 120 75 L120 120 L0 120Z" fill="url(#o{uid})"/>
<path d="M0 86 C12 81 22 81 33 86 S54 91 66 86 S88 81 99 86 S114 90 120 87 L120 120 L0 120Z" fill="#5cc8d6"/>
<path d="M0 98 C12 93 22 93 33 98 S54 103 66 98 S88 93 99 98 S114 102 120 99 L120 120 L0 120Z" fill="#2aa5c2"/>
<path d="M74 80 h14 M80 92 h10 M40 92 h8" stroke="#fff" stroke-width="2.2" stroke-linecap="round" opacity=".85"/>
</g>'''

def lockup(ink,tag,name,ring,uid):
    wp,ww=text_path('Pahaani',bold,64,136,78,track=-1)
    tp,tw=text_path('STAY  ·  EAT  ·  SETTLE UP',med,13.5,139,104,track=1.6)
    W=int(136+max(ww,tw)+12)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} 124" width="{W*3}" height="372"><title>{name}</title>
<g transform="translate(2 2)">{mark(uid,ring)}</g>
<path d="{wp}" fill="{ink}"/><path d="{tp}" fill="{tag}"/></svg>'''

def icon():
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120" width="512" height="512"><title>Pahaani icon</title>{mark('i')}</svg>'''
def appicon():
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120" width="1024" height="1024"><title>Pahaani app icon</title><rect width="120" height="120" rx="27" fill="#0b4a55"/><g transform="translate(9 9) scale(.85)">{mark('a','#0b4a55')}</g></svg>'''

open('Pahaani-logo.svg','w').write(lockup('#0f2a33','#1b8db0','Pahaani logo','#0b4a55','L'))
open('Pahaani-logo-white.svg','w').write(lockup('#ffffff','#9fe3ec','Pahaani logo (for dark backgrounds)','#ffffff26','W'))
open('Pahaani-icon.svg','w').write(icon())
open('Pahaani-app-icon.svg','w').write(appicon())
print('done')
